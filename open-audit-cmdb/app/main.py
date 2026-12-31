import csv
import hashlib
import io
import logging
import os
import re
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlencode

from fastapi import FastAPI, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from markupsafe import Markup, escape
from starlette.middleware.sessions import SessionMiddleware

from app import auth, db, edits, ui, views
from app.oa_api import OpenAudITError

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"

# Public URL of Open-AudIT itself (for "open in Open-AudIT" links).
OA_BASE_URL = os.getenv("OA_BASE_URL", "").rstrip("/")
# Where Open-AudIT's device/section icons are served from. In the Docker stack the
# Apache CMDB VirtualHost aliases /oa/icons and /oa/device_images to Open-AudIT's public dir.
OA_ASSET_BASE = os.getenv("OA_ASSET_BASE", "/oa").rstrip("/")

app = FastAPI(title="Open-AudIT CMDB")
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

# Local development without Apache: point OA_PUBLIC_DIR at an Open-AudIT "public" directory.
_oa_public = os.getenv("OA_PUBLIC_DIR")
if _oa_public:
    for sub in ("icons", "device_images"):
        if (Path(_oa_public) / sub).is_dir():
            app.mount(f"/oa/{sub}", StaticFiles(directory=Path(_oa_public) / sub), name=f"oa_{sub}")

templates = Jinja2Templates(directory=BASE_DIR / "templates")
auth.init_db()


# Carbon icon names (app/static/icons/carbon, from @carbon/icons) for the names used in templates.
_ICON_ALIASES = {"external-link": "launch", "pencil": "edit", "x": "close"}


@lru_cache(maxsize=64)
def _icon_svg(name: str) -> str:
    path = STATIC_DIR / "icons" / "carbon" / f"{_ICON_ALIASES.get(name, name)}.svg"
    svg = path.read_text(encoding="utf-8")
    svg = re.sub(r"<!--.*?-->", "", svg, flags=re.S).strip()
    return re.sub(r"\s+", " ", svg)


@lru_cache(maxsize=128)
def static_url(path: str) -> str:
    """URL of a file under /static with a content hash, so browsers fetch updated JS/CSS
    right after a deploy instead of reusing a stale cached copy."""
    digest = hashlib.sha256((STATIC_DIR / path).read_bytes()).hexdigest()[:12]
    return f"/static/{path}?v={digest}"


@app.middleware("http")
async def static_cache_headers(request: Request, call_next):
    response = await call_next(request)
    if request.url.path.startswith("/static/"):
        # Versioned URLs (static_url) never change content; plain ones must be revalidated.
        if request.query_params.get("v"):
            response.headers["Cache-Control"] = "public, max-age=31536000, immutable"
        else:
            response.headers["Cache-Control"] = "no-cache"
    elif "text/html" in response.headers.get("content-type", ""):
        response.headers["Cache-Control"] = "no-store"
    return response


def icon(name: str, cls: str = "", size: int = 16, slot: str = "", label: str = "") -> Markup:
    """An inline Carbon icon. Decorative (aria-hidden) unless `label` is given; `slot="icon"` places it
    in a <cds-button>."""
    access = f'role="img" aria-label="{escape(label)}"' if label else 'aria-hidden="true"'
    slot_attr = f'slot="{escape(slot)}" ' if slot else ""
    svg = _icon_svg(name).replace(
        "<svg ", f'<svg focusable="false" {access} {slot_attr}width="{size}" height="{size}" fill="currentColor" '
                f'class="cmdb-icon {cls}" ', 1)
    return Markup(svg)


templates.env.globals.update(
    icon=icon, static_url=static_url, oa_asset=OA_ASSET_BASE,
    status_indicator=ui.status_indicator, status_tag=ui.status_tag, environment_tag=ui.environment_tag,
    cds_tag=ui.tag, cds_icon=ui.icon, oa_base_url=OA_BASE_URL, edit_enabled=edits.edit_enabled,
    csrf_token=auth.csrf_token, role_labels=auth.ROLES,
)


def _user(request: Request) -> "auth.User | None":
    return getattr(request.state, "user", None)


def _can_edit(request: Request) -> bool:
    """Editing needs both the Open-AudIT API account and an admin or editor CMDB account."""
    user = _user(request)
    return edits.edit_enabled() and bool(user and user.can_edit)


def _client_ip(request: Request) -> str:
    # uvicorn runs with --proxy-headers for 127.0.0.1, so this is the browser's address.
    return request.client.host if request.client else "-"


# ---------------------------------------------------------------------------
# Sign-in required everywhere except the sign-in pages, static files and /health
# ---------------------------------------------------------------------------

_PUBLIC_PATHS = ("/login", "/auth/google/", "/static/", "/health")


@app.middleware("http")
async def require_login(request: Request, call_next):
    path = request.url.path
    request.state.user = None
    if path.startswith(_PUBLIC_PATHS):
        if path.startswith("/login") or path.startswith("/auth/"):
            request.state.user = await run_in_threadpool(auth.session_user, request)
        return await call_next(request)
    user = await run_in_threadpool(auth.session_user, request)
    if user is None:
        if path.startswith("/api/"):
            return JSONResponse({"error": "ログインが必要です。ページを再読み込みしてください。"}, status_code=401)
        target = path + (f"?{request.url.query}" if request.url.query else "")
        return RedirectResponse(f"/login?{urlencode({'next': target})}", status_code=303)
    request.state.user = user
    if path.startswith("/admin") and not user.is_admin:
        return templates.TemplateResponse(request=request, name="error.html", status_code=403,
                                          context={"message": "この画面は管理者だけが使えます。"})
    return await call_next(request)
templates.env.filters["type_icon"] = views.type_icon


# ---------------------------------------------------------------------------
# Request parsing
# ---------------------------------------------------------------------------

def _filters_from_params(params) -> tuple[dict, dict]:
    exact: dict[str, str] = {}
    custom: dict[int, str] = {}
    for key, value in params.multi_items():
        value = value.strip()
        if not value:
            continue
        if key in db.EXACT_FILTERS:
            exact[key] = value
        elif key.startswith("cf_") and key[3:].isdigit():
            custom[int(key[3:])] = value
    return exact, custom


def _int(value, default: int) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _datatables_query(params) -> tuple[db.DeviceQuery, int]:
    """Translate DataTables server-side parameters into a DeviceQuery."""
    exact, custom = _filters_from_params(params)
    keys: dict[int, str] = {}
    column_search: dict[str, str] = {}
    i = 0
    while f"columns[{i}][data]" in params:
        key = params[f"columns[{i}][data]"]
        keys[i] = key
        value = params.get(f"columns[{i}][search][value]", "").strip()
        if value:
            column_search[key] = value
        i += 1

    order = []
    j = 0
    while f"order[{j}][column]" in params:
        key = keys.get(_int(params[f"order[{j}][column]"], -1))
        if key:
            order.append((key, params.get(f"order[{j}][dir]", "asc")))
        j += 1

    query = db.DeviceQuery(
        q=params.get("search[value]", "").strip(),
        exact=exact,
        custom=custom,
        column_search=column_search,
        order=order or None,
        start=_int(params.get("start"), 0),
        length=_int(params.get("length"), 25),
    )
    return query, _int(params.get("draw"), 0)


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/")
def root():
    return RedirectResponse("/devices", status_code=302)


@app.get("/devices", response_class=HTMLResponse)
def devices_list(request: Request):
    exact, custom = _filters_from_params(request.query_params)
    columns = db.list_columns()
    facet_data = db.facets()

    def opts(rows, key="value", label=None):
        return [{"value": str(r[key]), "label": f"{r[label or key]}（{r['n']}）"} for r in rows]

    # Filters offered as dropdowns above the table; any other exact filter (for example a
    # "devices with the same manufacturer" link from the detail page) is shown as a chip.
    dropdowns = [
        {"key": "os_family", "label": "OS Family", "options": opts(facet_data["os_families"])},
        {"key": "type", "label": "Type", "options": opts(facet_data["types"])},
        {"key": "status", "label": "Status", "options": [
            {"value": str(r["value"]), "label": f"{ui.STATUS.get(r['value'], (0, r['value']))[1]}（{r['n']}）"}
            for r in facet_data["statuses"]]},
        {"key": "environment", "label": "Environment", "options": [
            {"value": str(r["value"]), "label": f"{ui.ENVIRONMENT.get(r['value'], (0, r['value']))[1]}（{r['n']}）"}
            for r in facet_data["environments"]]},
        {"key": "org_id", "label": "Organisation", "options": opts(facet_data["orgs"], "id", "name")},
        {"key": "location_id", "label": "Location", "options": opts(facet_data["locations"], "id", "name")},
    ]
    dropdown_keys = {d["key"] for d in dropdowns}
    chip_labels = {"os_group": "OS Group", "manufacturer": "Manufacturer", "model": "Model"}
    active = [
        {"key": k, "label": chip_labels.get(k, k), "value": v}
        for k, v in exact.items() if k not in dropdown_keys
    ]
    can_edit = _can_edit(request)
    bulk_fields = [
        {**f.public(), "custom": f.is_custom} for f in edits.bulk_fields()
    ] if can_edit else []
    return templates.TemplateResponse(
        request=request,
        name="devices_list.html",
        context={
            "columns": columns,
            "columns_json": [
                {"key": c.key, "label": c.label, "visible": c.visible,
                 "orderable": c.orderable, "searchable": bool(c.search_sql)}
                for c in columns
            ],
            "custom_fields": db.custom_fields(),
            "dropdowns": dropdowns,
            "active_filters": active,
            "filters": {**exact, **{f"cf_{k}": v for k, v in custom.items()}},
            "q": request.query_params.get("q", ""),
            "can_edit": can_edit,
            "bulk_fields": bulk_fields,
        },
    )


@app.get("/api/devices")
def devices_api(request: Request):
    query, draw = _datatables_query(request.query_params)
    result = db.search_devices(query)
    return JSONResponse({
        "draw": draw,
        "recordsTotal": result["total"],
        "recordsFiltered": result["filtered"],
        "data": result["rows"],
    })


@app.get("/devices/export.csv")
def devices_export(request: Request):
    query, _ = _datatables_query(request.query_params)
    query.start, query.length = 0, -1
    result = db.search_devices(query)

    wanted = [k for k in request.query_params.get("visible", "").split(",") if k]
    columns = [c for c in result["columns"] if c.key != "icon"]
    if wanted:
        columns = [c for c in columns if c.key in wanted]

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow([c.label for c in columns])
    for row in result["rows"]:
        writer.writerow([row[c.key] for c in columns])
    # UTF-8 with BOM so Excel opens Japanese text correctly.
    return Response(
        content=("\ufeff" + buf.getvalue()).encode("utf-8"),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="devices.csv"'},
    )


@app.get("/devices/{device_id}", response_class=HTMLResponse)
def device_read(request: Request, device_id: int):
    detail = db.get_device_detail(device_id)
    if detail is None:
        raise HTTPException(status_code=404, detail="Device not found")
    can_edit = _can_edit(request)
    page = views.build_device_page(detail, editable=can_edit)
    page["can_edit"] = can_edit
    return templates.TemplateResponse(request=request, name="device_read.html", context=page)


# ---------------------------------------------------------------------------
# Edits (device attributes and custom fields) - written through the Open-AudIT API
# ---------------------------------------------------------------------------

def _actor(request: Request) -> str:
    """Who made the change, for the CMDB log: the signed-in CMDB user and their address."""
    user = _user(request)
    return f"{user.username if user else '-'}@{_client_ip(request)}"


async def _edit_payload(request: Request) -> dict:
    """Reject anything that is not a same-origin JSON request from our own pages.

    Browsers cannot send a cross-site request with a custom header and a JSON body without
    a CORS preflight, which this app never allows, so this blocks CSRF.
    """
    if not edits.edit_enabled():
        raise HTTPException(status_code=403, detail="編集機能は無効です（OA_API_USER / OA_API_PASS が未設定）。")
    if not _can_edit(request):
        raise HTTPException(status_code=403, detail="このアカウントは閲覧者のため編集できません。")
    if request.headers.get("x-requested-with") != "cmdb":
        raise HTTPException(status_code=403, detail="Invalid request.")
    origin = request.headers.get("origin")
    if origin:
        host = request.headers.get("x-forwarded-host") or request.headers.get("host", "")
        if origin.split("://", 1)[-1].rstrip("/") != host.split(",")[0].strip():
            raise HTTPException(status_code=403, detail="Invalid origin.")
    if not request.headers.get("content-type", "").startswith("application/json"):
        raise HTTPException(status_code=415, detail="JSON required.")
    try:
        payload = await request.json()
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid JSON.") from None
    if not isinstance(payload, dict):
        raise HTTPException(status_code=400, detail="Invalid JSON.")
    return payload


def _error(status: int, message: str) -> JSONResponse:
    return JSONResponse({"error": message}, status_code=status)


def _field_key(payload: dict):
    """``field`` is cf_<id> or a devices column; ``field_id`` (custom field id) is still accepted."""
    if "field" in payload:
        return payload["field"]
    field_id = payload.get("field_id")
    return f"cf_{field_id}" if isinstance(field_id, int) else field_id


@app.post("/api/devices/{device_id:int}/fields")
async def update_device_field(request: Request, device_id: int):
    payload = await _edit_payload(request)
    try:
        value = await run_in_threadpool(
            edits.update_one, device_id, _field_key(payload), payload.get("value"), _actor(request)
        )
    except edits.EditError as exc:
        return _error(400, str(exc))
    except OpenAudITError as exc:
        return _error(502, str(exc))
    return value


@app.post("/api/devices/bulk/fields")
async def bulk_update_fields(request: Request):
    payload = await _edit_payload(request)
    try:
        result = await run_in_threadpool(
            edits.update_bulk, payload.get("device_ids") or [], _field_key(payload),
            payload.get("value"), _actor(request),
        )
    except edits.EditError as exc:
        return _error(400, str(exc))
    return {
        "updated": len(result.updated),
        "unchanged": len(result.unchanged),
        "failed": [{"id": k, "error": v} for k, v in result.failed.items()],
    }


# ---------------------------------------------------------------------------
# Sign-in, sign-out and the user's own account
# ---------------------------------------------------------------------------

def _safe_next(target: str | None) -> str:
    """Only local paths are allowed as a post-login destination (no open redirect)."""
    target = (target or "").strip()
    if not target.startswith("/") or target.startswith("//") or "\\" in target:
        return "/devices"
    return target


def _login_page(request: Request, error: str = "", username: str = "", status: int = 200, next_url: str = ""):
    return templates.TemplateResponse(
        request=request, name="login.html", status_code=status,
        context={"error": error, "username": username, "google_enabled": auth.google_enabled(),
                 "next": _safe_next(next_url or request.query_params.get("next"))},
    )


@app.get("/login", response_class=HTMLResponse)
def login_form(request: Request):
    if _user(request):
        return RedirectResponse(_safe_next(request.query_params.get("next")), status_code=303)
    return _login_page(request, error=request.session.pop("login_error", ""))


@app.post("/login")
async def login_submit(request: Request):
    form = await request.form()
    next_url = _safe_next(form.get("next"))
    if not auth.check_csrf(request, form.get("csrf")):
        return _login_page(request, "画面の有効期限が切れました。もう一度ログインしてください。", status=400,
                           next_url=next_url)
    username = str(form.get("username") or "")
    try:
        user = await run_in_threadpool(auth.authenticate, username, str(form.get("password") or ""),
                                       _client_ip(request))
    except auth.LoginError as exc:
        return _login_page(request, str(exc), username, status=401, next_url=next_url)
    auth.start_session(request, user)
    return RedirectResponse(next_url, status_code=303)


@app.get("/auth/google/login")
def google_login(request: Request):
    if not auth.google_enabled():
        raise HTTPException(status_code=404)
    request.session["login_next"] = _safe_next(request.query_params.get("next"))
    return RedirectResponse(auth.google_authorize_url(request), status_code=303)


@app.get("/auth/google/callback")
async def google_callback(request: Request):
    if not auth.google_enabled():
        raise HTTPException(status_code=404)
    next_url = _safe_next(request.session.pop("login_next", None))
    if request.query_params.get("error"):
        request.session["login_error"] = "Google ログインがキャンセルされました。"
        return RedirectResponse("/login", status_code=303)
    try:
        user = await run_in_threadpool(
            auth.google_finish, request, request.query_params.get("code", ""),
            request.query_params.get("state", ""), _client_ip(request),
        )
    except auth.LoginError as exc:
        request.session["login_error"] = str(exc)
        return RedirectResponse("/login", status_code=303)
    auth.start_session(request, user)
    return RedirectResponse(next_url, status_code=303)


@app.post("/logout")
async def logout(request: Request):
    form = await request.form()
    if auth.check_csrf(request, form.get("csrf")):
        user = _user(request)
        logging.getLogger("cmdb.auth").info("sign-out: user=%s", user.username if user else "-")
        auth.end_session(request)
    return RedirectResponse("/login", status_code=303)


def _account_page(request: Request, message: str = "", error: str = "", status: int = 200):
    return templates.TemplateResponse(
        request=request, name="account.html", status_code=status,
        context={"message": message, "error": error, "google_enabled": auth.google_enabled(),
                 "min_password": auth.MIN_PASSWORD_LENGTH},
    )


@app.get("/account", response_class=HTMLResponse)
def account(request: Request):
    return _account_page(request, message=request.session.pop("flash", ""))


@app.post("/account/password")
async def account_password(request: Request):
    form = await request.form()
    user = _user(request)
    if not auth.check_csrf(request, form.get("csrf")):
        return _account_page(request, error="画面の有効期限が切れました。もう一度お試しください。", status=400)
    current, new, confirm = (str(form.get(k) or "") for k in ("current", "new", "confirm"))
    if user.has_password:
        try:
            await run_in_threadpool(auth.authenticate, user.username, current, _client_ip(request))
        except auth.LoginError:
            return _account_page(request, error="今のパスワードが正しくありません。", status=400)
    if new != confirm:
        return _account_page(request, error="新しいパスワードと確認用が一致しません。", status=400)
    try:
        await run_in_threadpool(auth.set_password, user.id, new)
    except auth.AccountError as exc:
        return _account_page(request, error=str(exc), status=400)
    logging.getLogger("cmdb.auth").info("password changed by self: user=%s", user.username)
    auth.start_session(request, auth.get_user(user.id))  # other sessions are signed out
    request.session["flash"] = "パスワードを変更しました。ほかの端末のログインは解除されました。"
    return RedirectResponse("/account", status_code=303)


# ---------------------------------------------------------------------------
# Account administration (admins only; the middleware checks the role for /admin)
# ---------------------------------------------------------------------------

_admin_log = logging.getLogger("cmdb.auth")


def _users_page(request: Request, error: str = "", status: int = 200):
    return templates.TemplateResponse(
        request=request, name="admin_users.html", status_code=status,
        context={"users": auth.list_users(), "message": request.session.pop("flash", ""), "error": error,
                 "google_enabled": auth.google_enabled()},
    )


def _user_form(request: Request, target: "auth.User | None", values: dict | None = None, error: str = "",
               status: int = 200):
    return templates.TemplateResponse(
        request=request, name="admin_user_form.html", status_code=status,
        context={"target": target, "values": values or {}, "error": error, "google_enabled": auth.google_enabled(),
                 "min_password": auth.MIN_PASSWORD_LENGTH, "message": request.session.pop("flash", "")},
    )


@app.get("/admin/users", response_class=HTMLResponse)
def admin_users(request: Request):
    return _users_page(request)


@app.get("/admin/users/new", response_class=HTMLResponse)
def admin_user_new(request: Request):
    return _user_form(request, None, {"role": "viewer"})


@app.post("/admin/users/new")
async def admin_user_create(request: Request):
    form = await request.form()
    values = {k: str(form.get(k) or "") for k in ("username", "display_name", "email", "role")}
    if not auth.check_csrf(request, form.get("csrf")):
        return _user_form(request, None, values, "画面の有効期限が切れました。もう一度お試しください。", 400)
    password, confirm = str(form.get("password") or ""), str(form.get("confirm") or "")
    if password != confirm:
        return _user_form(request, None, values, "パスワードと確認用が一致しません。", 400)
    try:
        created = await run_in_threadpool(auth.create_user, values["username"], values["role"],
                                          values["display_name"], values["email"], password or None)
    except auth.AccountError as exc:
        return _user_form(request, None, values, str(exc), 400)
    _admin_log.info("account created by %s: user=%s role=%s", _actor(request), created.username, created.role)
    request.session["flash"] = f"アカウント「{created.username}」を作成しました。"
    return RedirectResponse("/admin/users", status_code=303)


def _target(user_id: int) -> "auth.User":
    target = auth.get_user(user_id)
    if target is None:
        raise HTTPException(status_code=404, detail="アカウントが見つかりません。")
    return target


@app.get("/admin/users/{user_id:int}", response_class=HTMLResponse)
def admin_user_edit(request: Request, user_id: int):
    target = _target(user_id)
    return _user_form(request, target, {"display_name": target.display_name, "email": target.email or "",
                                        "role": target.role, "active": target.active})


@app.post("/admin/users/{user_id:int}")
async def admin_user_update(request: Request, user_id: int):
    target = _target(user_id)
    form = await request.form()
    values = {k: str(form.get(k) or "") for k in ("display_name", "email", "role")}
    values["active"] = form.get("active") == "1"
    if not auth.check_csrf(request, form.get("csrf")):
        return _user_form(request, target, values, "画面の有効期限が切れました。もう一度お試しください。", 400)
    try:
        updated = await run_in_threadpool(
            lambda: auth.update_user(user_id, display_name=values["display_name"], email=values["email"],
                                     role=values["role"], active=values["active"], acting_user_id=_user(request).id))
    except auth.AccountError as exc:
        return _user_form(request, target, values, str(exc), 400)
    _admin_log.info("account updated by %s: user=%s role=%s active=%s", _actor(request), updated.username,
                    updated.role, updated.active)
    request.session["flash"] = f"アカウント「{updated.username}」を更新しました。"
    return RedirectResponse("/admin/users", status_code=303)


@app.post("/admin/users/{user_id:int}/password")
async def admin_user_password(request: Request, user_id: int):
    target = _target(user_id)
    form = await request.form()
    values = {"display_name": target.display_name, "email": target.email or "", "role": target.role,
              "active": target.active}
    if not auth.check_csrf(request, form.get("csrf")):
        return _user_form(request, target, values, "画面の有効期限が切れました。もう一度お試しください。", 400)
    remove = form.get("remove") == "1"
    password, confirm = str(form.get("password") or ""), str(form.get("confirm") or "")
    if not remove and password != confirm:
        return _user_form(request, target, values, "パスワードと確認用が一致しません。", 400)
    try:
        await run_in_threadpool(auth.set_password, user_id, None if remove else password)
    except auth.AccountError as exc:
        return _user_form(request, target, values, str(exc), 400)
    _admin_log.info("password %s by %s: user=%s", "removed" if remove else "reset", _actor(request), target.username)
    if user_id == _user(request).id:
        auth.start_session(request, auth.get_user(user_id))
    request.session["flash"] = (f"「{target.username}」のパスワードを外しました。" if remove
                                else f"「{target.username}」のパスワードを設定しました。")
    return RedirectResponse(f"/admin/users/{user_id}", status_code=303)


@app.post("/admin/users/{user_id:int}/delete")
async def admin_user_delete(request: Request, user_id: int):
    target = _target(user_id)
    form = await request.form()
    if not auth.check_csrf(request, form.get("csrf")):
        return _users_page(request, "画面の有効期限が切れました。もう一度お試しください。", 400)
    if form.get("confirm_username") != target.username:
        return _user_form(request, target, {"display_name": target.display_name, "email": target.email or "",
                                            "role": target.role, "active": target.active},
                          "削除するには、確認欄にユーザー名を正しく入力してください。", 400)
    try:
        await run_in_threadpool(auth.delete_user, user_id, _user(request).id)
    except auth.AccountError as exc:
        return _users_page(request, str(exc), 400)
    _admin_log.info("account deleted by %s: user=%s", _actor(request), target.username)
    request.session["flash"] = f"アカウント「{target.username}」を削除しました。"
    return RedirectResponse("/admin/users", status_code=303)


# Added last so it runs first: every middleware above can use request.session.
app.add_middleware(
    SessionMiddleware,
    secret_key=auth.secret_key(),
    session_cookie="cmdb_session",
    max_age=auth.SESSION_MAX_AGE,
    same_site="lax",
    https_only=auth.cookie_secure(),
)
