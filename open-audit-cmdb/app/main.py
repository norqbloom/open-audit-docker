import csv
import hashlib
import io
import logging
import os
import re
from functools import lru_cache
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from markupsafe import Markup

from app import db, edits, ui, views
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


@lru_cache(maxsize=64)
def _icon_svg(name: str) -> str:
    path = STATIC_DIR / "icons" / "lucide" / f"{name}.svg"
    svg = path.read_text(encoding="utf-8")
    svg = re.sub(r"<!--.*?-->", "", svg, flags=re.S).strip()
    return re.sub(r'\s+', " ", svg)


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


def icon(name: str, cls: str = "") -> Markup:
    svg = _icon_svg(name).replace(
        'class="lucide', f'aria-hidden="true" class="oa-svg-icon {cls} lucide', 1
    )
    return Markup(svg)


templates.env.globals.update(
    icon=icon, static_url=static_url, oa_asset=OA_ASSET_BASE,
    status_indicator=ui.status_indicator, status_tag=ui.status_tag, environment_tag=ui.environment_tag,
    cds_tag=ui.tag, cds_icon=ui.icon, oa_base_url=OA_BASE_URL, edit_enabled=edits.edit_enabled
)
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
    can_edit = edits.edit_enabled()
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
    can_edit = edits.edit_enabled()
    page = views.build_device_page(detail, editable=can_edit)
    page["can_edit"] = can_edit
    return templates.TemplateResponse(request=request, name="device_read.html", context=page)


# ---------------------------------------------------------------------------
# Edits (device attributes and custom fields) - written through the Open-AudIT API
# ---------------------------------------------------------------------------

def _actor(request: Request) -> str:
    """Who made the change, for the CMDB log (Basic auth user from Apache, else client IP)."""
    user = request.headers.get("x-remote-user", "").strip()
    forwarded = request.headers.get("x-forwarded-for", "").split(",")[0].strip()
    ip = forwarded or (request.client.host if request.client else "-")
    return f"{user}@{ip}" if user and user != "(null)" else ip


async def _edit_payload(request: Request) -> dict:
    """Reject anything that is not a same-origin JSON request from our own pages.

    Browsers cannot send a cross-site request with a custom header and a JSON body without
    a CORS preflight, which this app never allows, so this blocks CSRF.
    """
    if not edits.edit_enabled():
        raise HTTPException(status_code=403, detail="編集機能は無効です（OA_API_USER / OA_API_PASS が未設定）。")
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
