"""CMDB accounts: storage, passwords, roles, sessions, CSRF and Google sign-in.

Accounts live in a small SQLite file in the CMDB's own volume (CMDB_DATA_DIR, default /data),
separate from the Open-AudIT database, which the CMDB only reads.

Roles:
  admin  - manage accounts, edit devices
  editor - edit devices
  viewer - read only
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import logging
import os
import re
import secrets
import sqlite3
import threading
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode

import httpx

log = logging.getLogger("cmdb.auth")

ROLES = {"admin": "管理者", "editor": "編集者", "viewer": "閲覧者"}
EDIT_ROLES = {"admin", "editor"}
MIN_PASSWORD_LENGTH = 10
SESSION_MAX_AGE = 12 * 60 * 60  # seconds
_USERNAME_RE = re.compile(r"^[A-Za-z0-9._@-]{3,64}$")
_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def data_dir() -> Path:
    path = Path(os.getenv("CMDB_DATA_DIR", "/data"))
    path.mkdir(parents=True, exist_ok=True)
    return path


def db_path() -> Path:
    return data_dir() / "cmdb.sqlite3"


def secret_key() -> str:
    """Signing key for session cookies: CMDB_SECRET_KEY, else one generated once and kept."""
    key = os.getenv("CMDB_SECRET_KEY", "").strip()
    if key:
        return key
    path = data_dir() / "secret_key"
    if not path.exists():
        path.write_text(secrets.token_urlsafe(48))
        path.chmod(0o600)
    return path.read_text().strip()


def cookie_secure() -> bool:
    return os.getenv("CMDB_COOKIE_SECURE", "true").lower() not in ("0", "false", "no")


# ---------------------------------------------------------------------------
# Storage
# ---------------------------------------------------------------------------

_SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE COLLATE NOCASE,
    display_name TEXT NOT NULL DEFAULT '',
    email TEXT UNIQUE COLLATE NOCASE,
    password_hash TEXT,
    google_sub TEXT UNIQUE,
    role TEXT NOT NULL CHECK (role IN ('admin', 'editor', 'viewer')),
    active INTEGER NOT NULL DEFAULT 1,
    session_version INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    last_login_at TEXT,
    last_login_method TEXT
);
"""


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(db_path(), timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db() -> None:
    with _connect() as conn:
        conn.executescript(_SCHEMA)


def _now() -> str:
    return datetime.now(timezone.utc).astimezone().strftime("%Y-%m-%d %H:%M:%S")


@dataclass
class User:
    id: int
    username: str
    display_name: str
    email: str | None
    has_password: bool
    google_linked: bool
    role: str
    active: bool
    session_version: int
    created_at: str
    last_login_at: str | None
    last_login_method: str | None

    @property
    def label(self) -> str:
        return self.display_name or self.username

    @property
    def role_label(self) -> str:
        return ROLES.get(self.role, self.role)

    @property
    def is_admin(self) -> bool:
        return self.role == "admin"

    @property
    def can_edit(self) -> bool:
        return self.role in EDIT_ROLES


def _user(row) -> User | None:
    if row is None:
        return None
    return User(
        id=row["id"], username=row["username"], display_name=row["display_name"] or "",
        email=row["email"], has_password=bool(row["password_hash"]), google_linked=bool(row["google_sub"]),
        role=row["role"], active=bool(row["active"]), session_version=row["session_version"],
        created_at=row["created_at"], last_login_at=row["last_login_at"],
        last_login_method=row["last_login_method"],
    )


def get_user(user_id: int) -> User | None:
    with _connect() as conn:
        return _user(conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone())


def list_users() -> list[User]:
    with _connect() as conn:
        rows = conn.execute("SELECT * FROM users ORDER BY role != 'admin', username COLLATE NOCASE").fetchall()
    return [_user(r) for r in rows]


def count_users() -> int:
    with _connect() as conn:
        return conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]


def _active_admin_count(conn, excluding: int | None = None) -> int:
    sql = "SELECT COUNT(*) FROM users WHERE role = 'admin' AND active = 1"
    args: tuple = ()
    if excluding is not None:
        sql += " AND id != ?"
        args = (excluding,)
    return conn.execute(sql, args).fetchone()[0]


class AccountError(ValueError):
    """Invalid account change (shown to the user)."""


def _clean(value) -> str:
    return (value or "").strip()


def _validate(username: str, email: str | None, role: str, display_name: str) -> None:
    if not _USERNAME_RE.match(username):
        raise AccountError("ユーザー名は 3〜64 文字の英数字と . _ @ - で指定してください。")
    if email and not _EMAIL_RE.match(email):
        raise AccountError("メールアドレスの形式が正しくありません。")
    if role not in ROLES:
        raise AccountError("権限の指定が正しくありません。")
    if len(display_name) > 100:
        raise AccountError("表示名は 100 文字までです。")


def check_password_policy(password: str) -> None:
    if len(password) < MIN_PASSWORD_LENGTH:
        raise AccountError(f"パスワードは {MIN_PASSWORD_LENGTH} 文字以上にしてください。")
    if len(password) > 256:
        raise AccountError("パスワードが長すぎます。")


def create_user(username, role, display_name="", email=None, password=None) -> User:
    username, display_name, email = _clean(username), _clean(display_name), _clean(email).lower() or None
    _validate(username, email, role, display_name)
    if not password and not email:
        raise AccountError("パスワードか、Google ログイン用のメールアドレスのどちらかが必要です。")
    if password:
        check_password_policy(password)
    now = _now()
    try:
        with _connect() as conn:
            cur = conn.execute(
                "INSERT INTO users (username, display_name, email, password_hash, role, active, created_at, updated_at)"
                " VALUES (?, ?, ?, ?, ?, 1, ?, ?)",
                (username, display_name, email, hash_password(password) if password else None, role, now, now),
            )
            user_id = cur.lastrowid
    except sqlite3.IntegrityError:
        raise AccountError("同じユーザー名かメールアドレスのアカウントがすでにあります。") from None
    return get_user(user_id)


def update_user(user_id: int, *, display_name, email, role, active: bool, acting_user_id: int) -> User:
    display_name, email = _clean(display_name), _clean(email).lower() or None
    with _connect() as conn:
        row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        if row is None:
            raise AccountError("アカウントが見つかりません。")
        _validate(row["username"], email, role, display_name)
        if not email and not row["password_hash"]:
            raise AccountError("パスワードが未設定のアカウントは、メールアドレスを空にできません。")
        losing_admin = row["role"] == "admin" and row["active"] and (role != "admin" or not active)
        if losing_admin and _active_admin_count(conn, excluding=user_id) == 0:
            raise AccountError("有効な管理者が 1 人もいなくなるため、変更できません。")
        if user_id == acting_user_id and not active:
            raise AccountError("自分のアカウントは無効にできません。")
        # Changing the e-mail unlinks the Google account bound to the old address.
        google_sub = row["google_sub"] if (email or "") == (row["email"] or "") else None
        # Sessions end when access is reduced (role change, deactivation, new e-mail).
        bump = role != row["role"] or (not active and row["active"]) or google_sub != row["google_sub"]
        try:
            conn.execute(
                "UPDATE users SET display_name = ?, email = ?, google_sub = ?, role = ?, active = ?,"
                " session_version = session_version + ?, updated_at = ? WHERE id = ?",
                (display_name, email, google_sub, role, int(active), int(bump), _now(), user_id),
            )
        except sqlite3.IntegrityError:
            raise AccountError("同じメールアドレスのアカウントがすでにあります。") from None
    return get_user(user_id)


def set_password(user_id: int, password: str | None) -> None:
    """Set a new password (None removes it). Signs the account out everywhere."""
    with _connect() as conn:
        row = conn.execute("SELECT email FROM users WHERE id = ?", (user_id,)).fetchone()
        if row is None:
            raise AccountError("アカウントが見つかりません。")
        if password:
            check_password_policy(password)
        elif not row["email"]:
            raise AccountError("メールアドレスのないアカウントからパスワードを外すと、ログインできなくなります。")
        conn.execute(
            "UPDATE users SET password_hash = ?, session_version = session_version + 1, updated_at = ? WHERE id = ?",
            (hash_password(password) if password else None, _now(), user_id),
        )


def delete_user(user_id: int, acting_user_id: int) -> None:
    if user_id == acting_user_id:
        raise AccountError("自分のアカウントは削除できません。")
    with _connect() as conn:
        row = conn.execute("SELECT role, active FROM users WHERE id = ?", (user_id,)).fetchone()
        if row is None:
            raise AccountError("アカウントが見つかりません。")
        if row["role"] == "admin" and row["active"] and _active_admin_count(conn, excluding=user_id) == 0:
            raise AccountError("有効な管理者が 1 人もいなくなるため、削除できません。")
        conn.execute("DELETE FROM users WHERE id = ?", (user_id,))


def _record_login(conn, user_id: int, method: str) -> None:
    conn.execute("UPDATE users SET last_login_at = ?, last_login_method = ? WHERE id = ?",
                 (_now(), method, user_id))


# ---------------------------------------------------------------------------
# Passwords (scrypt from the standard library)
# ---------------------------------------------------------------------------

_SCRYPT = {"n": 2**14, "r": 8, "p": 1}


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, dklen=32, **_SCRYPT)
    b64 = lambda b: base64.b64encode(b).decode()  # noqa: E731
    return f"scrypt${_SCRYPT['n']}${_SCRYPT['r']}${_SCRYPT['p']}${b64(salt)}${b64(digest)}"


def verify_password(password: str, stored: str | None) -> bool:
    if not stored:
        return False
    try:
        algo, n, r, p, salt, digest = stored.split("$")
        if algo != "scrypt":
            return False
        expected = base64.b64decode(digest)
        actual = hashlib.scrypt(password.encode(), salt=base64.b64decode(salt), dklen=len(expected),
                                n=int(n), r=int(r), p=int(p))
    except (ValueError, TypeError):
        return False
    return hmac.compare_digest(actual, expected)


# A hash to compare against when the username does not exist, so the response time
# does not reveal which usernames are valid.
_DUMMY_HASH = hash_password(secrets.token_urlsafe(16))


# ---------------------------------------------------------------------------
# Password sign-in with a simple brute-force limit
# ---------------------------------------------------------------------------

MAX_FAILURES = 5
FAILURE_WINDOW = 15 * 60
_failures: dict[str, list[float]] = {}
_failures_lock = threading.Lock()


def _recent_failures(key: str) -> int:
    cutoff = time.monotonic() - FAILURE_WINDOW
    with _failures_lock:
        times = [t for t in _failures.get(key, []) if t > cutoff]
        _failures[key] = times
        return len(times)


def _add_failure(*keys: str) -> None:
    now = time.monotonic()
    with _failures_lock:
        for key in keys:
            _failures.setdefault(key, []).append(now)


def _clear_failures(*keys: str) -> None:
    with _failures_lock:
        for key in keys:
            _failures.pop(key, None)


class LoginError(Exception):
    """Sign-in refused (shown to the user)."""


def authenticate(username: str, password: str, client_ip: str) -> User:
    username = _clean(username)
    keys = (f"ip:{client_ip}", f"user:{username.lower()}")
    if any(_recent_failures(k) >= MAX_FAILURES for k in keys):
        raise LoginError("ログインの失敗が続いたため、15 分ほど待ってからもう一度お試しください。")
    with _connect() as conn:
        row = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
        ok = verify_password(password, row["password_hash"] if row else _DUMMY_HASH) and row is not None
        if not ok or not row["active"]:
            _add_failure(*keys)
            log.warning("password sign-in failed: user=%r ip=%s", username, client_ip)
            raise LoginError("ユーザー名またはパスワードが正しくありません。")
        _record_login(conn, row["id"], "password")
    _clear_failures(*keys)
    log.info("password sign-in: user=%s ip=%s", row["username"], client_ip)
    return _user(row)


# ---------------------------------------------------------------------------
# Sessions and CSRF (Starlette's signed cookie session holds uid, version and a CSRF token)
# ---------------------------------------------------------------------------

def start_session(request, user: User) -> None:
    request.session.clear()
    request.session.update({"uid": user.id, "sv": user.session_version, "csrf": secrets.token_urlsafe(24),
                            "at": int(time.time())})


def end_session(request) -> None:
    request.session.clear()


def session_user(request) -> User | None:
    uid = request.session.get("uid")
    if not uid:
        return None
    if int(time.time()) - int(request.session.get("at", 0)) > SESSION_MAX_AGE:
        request.session.clear()
        return None
    user = get_user(int(uid))
    if user is None or not user.active or user.session_version != request.session.get("sv"):
        request.session.clear()
        return None
    return user


def csrf_token(request) -> str:
    token = request.session.get("csrf")
    if not token:
        token = secrets.token_urlsafe(24)
        request.session["csrf"] = token
    return token


def check_csrf(request, submitted) -> bool:
    expected = request.session.get("csrf")
    return bool(expected and submitted and hmac.compare_digest(str(expected), str(submitted)))


# ---------------------------------------------------------------------------
# Google sign-in (OpenID Connect authorization code flow)
# ---------------------------------------------------------------------------
# The code is exchanged for tokens directly with Google over TLS using the client secret,
# and the identity is read from Google's userinfo endpoint with that token, so the ID token
# signature does not need to be checked here.

GOOGLE_AUTH_URL = os.getenv("GOOGLE_AUTH_URL", "https://accounts.google.com/o/oauth2/v2/auth")
GOOGLE_TOKEN_URL = os.getenv("GOOGLE_TOKEN_URL", "https://oauth2.googleapis.com/token")
GOOGLE_USERINFO_URL = os.getenv("GOOGLE_USERINFO_URL", "https://openidconnect.googleapis.com/v1/userinfo")


def google_enabled() -> bool:
    return bool(os.getenv("GOOGLE_CLIENT_ID", "").strip() and os.getenv("GOOGLE_CLIENT_SECRET", "").strip())


def _allowed_domains() -> set[str]:
    return {d.strip().lower() for d in os.getenv("GOOGLE_ALLOWED_DOMAINS", "").split(",") if d.strip()}


def google_redirect_uri(request) -> str:
    base = os.getenv("CMDB_PUBLIC_URL", "").rstrip("/")
    if not base:
        base = f"{request.url.scheme}://{request.url.netloc}"
    return f"{base}/auth/google/callback"


def google_authorize_url(request) -> str:
    state = secrets.token_urlsafe(24)
    request.session["google_state"] = state
    params = {
        "client_id": os.getenv("GOOGLE_CLIENT_ID", "").strip(),
        "response_type": "code",
        "scope": "openid email profile",
        "redirect_uri": google_redirect_uri(request),
        "state": state,
        "prompt": "select_account",
    }
    domains = _allowed_domains()
    if len(domains) == 1:
        params["hd"] = next(iter(domains))  # only a hint for Google's account chooser
    return f"{GOOGLE_AUTH_URL}?{urlencode(params)}"


def google_finish(request, code: str, state: str, client_ip: str) -> User:
    expected = request.session.pop("google_state", None)
    if not expected or not state or not hmac.compare_digest(expected, state):
        raise LoginError("Google ログインの確認に失敗しました。もう一度お試しください。")
    try:
        with httpx.Client(timeout=15) as client:
            token = client.post(GOOGLE_TOKEN_URL, data={
                "code": code,
                "client_id": os.getenv("GOOGLE_CLIENT_ID", "").strip(),
                "client_secret": os.getenv("GOOGLE_CLIENT_SECRET", "").strip(),
                "redirect_uri": google_redirect_uri(request),
                "grant_type": "authorization_code",
            })
            token.raise_for_status()
            access_token = token.json().get("access_token")
            if not access_token:
                raise LoginError("Google からトークンを受け取れませんでした。")
            info = client.get(GOOGLE_USERINFO_URL, headers={"Authorization": f"Bearer {access_token}"})
            info.raise_for_status()
            claims = info.json()
    except httpx.HTTPError as exc:
        log.warning("google sign-in: request to Google failed: %s", exc)
        raise LoginError("Google との通信に失敗しました。時間をおいてもう一度お試しください。") from None

    sub = str(claims.get("sub") or "")
    email = str(claims.get("email") or "").lower()
    if not sub or not email or claims.get("email_verified") is not True:
        raise LoginError("Google アカウントのメールアドレスが確認できませんでした。")
    domains = _allowed_domains()
    if domains and email.split("@")[-1] not in domains and str(claims.get("hd") or "").lower() not in domains:
        log.warning("google sign-in refused (domain): email=%s ip=%s", email, client_ip)
        raise LoginError("この Google アカウントのドメインでは CMDB にログインできません。")

    with _connect() as conn:
        row = conn.execute("SELECT * FROM users WHERE google_sub = ?", (sub,)).fetchone()
        if row is None:
            row = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
            if row is not None and row["google_sub"] and row["google_sub"] != sub:
                row = None  # the address now belongs to a different Google account
        if row is None or not row["active"]:
            log.warning("google sign-in refused (not registered): email=%s ip=%s", email, client_ip)
            raise LoginError("この Google アカウントは CMDB に登録されていません。管理者に登録を依頼してください。")
        if not row["google_sub"]:
            conn.execute("UPDATE users SET google_sub = ? WHERE id = ?", (sub, row["id"]))
        _record_login(conn, row["id"], "google")
    log.info("google sign-in: user=%s email=%s ip=%s", row["username"], email, client_ip)
    return get_user(row["id"])
