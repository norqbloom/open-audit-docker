"""Read-only access to the Open-AudIT MariaDB database."""

from __future__ import annotations

import json
import os
import threading
import time
from dataclasses import dataclass
from typing import Any, Callable

import pymysql
from pymysql.cursors import DictCursor

from app import sections as sec


def get_connection():
    return pymysql.connect(
        host=os.getenv("DB_HOST", "db"),
        port=int(os.getenv("DB_PORT", "3306")),
        user=os.getenv("DB_USER", "cmdb_read"),
        password=os.getenv("DB_PASS", ""),
        database=os.getenv("DB_NAME", "openaudit"),
        charset="utf8mb4",
        cursorclass=DictCursor,
        read_timeout=30,
    )


# ---------------------------------------------------------------------------
# Small TTL cache for metadata that rarely changes (tables, custom fields)
# ---------------------------------------------------------------------------

_cache: dict[str, tuple[float, Any]] = {}
_cache_lock = threading.Lock()
_CACHE_TTL = 60.0


def _cached(key: str, loader: Callable[[], Any]) -> Any:
    now = time.monotonic()
    with _cache_lock:
        hit = _cache.get(key)
        if hit and now - hit[0] < _CACHE_TTL:
            return hit[1]
    value = loader()
    with _cache_lock:
        _cache[key] = (now, value)
    return value


def existing_tables() -> frozenset[str]:
    def load():
        with get_connection() as conn, conn.cursor() as cur:
            cur.execute(
                "SELECT table_name AS t FROM information_schema.tables WHERE table_schema = DATABASE()"
            )
            return frozenset(row["t"] for row in cur.fetchall())

    return _cached("tables", load)


def custom_fields() -> list[dict]:
    """Custom fields (``fields`` table) except the FirstWave/NMIS ones."""

    def load():
        with get_connection() as conn, conn.cursor() as cur:
            cur.execute("SELECT id, name, type, `values` FROM fields ORDER BY id")
            result = []
            for row in cur.fetchall():
                if row["name"] in sec.FIRSTWAVE_FIELDS:
                    continue
                result.append({
                    "id": int(row["id"]),
                    "key": f"cf_{int(row['id'])}",
                    "name": row["name"],
                    "type": row["type"],
                    "options": [v.strip() for v in (row["values"] or "").split(",") if v.strip()],
                })
            return result

    return _cached("custom_fields", load)


# ---------------------------------------------------------------------------
# Device list
# ---------------------------------------------------------------------------

_IP_SEARCH = "COALESCE(INET_NTOA(INET_ATON(d.ip)), d.ip)"


@dataclass(frozen=True)
class ListColumn:
    key: str
    label: str
    sql: str  # SELECT / ORDER BY expression
    search_sql: str | None = None  # expression used for LIKE search (None = not searchable)
    visible: bool = True
    fmt: Callable[[Any], str] = sec.text
    orderable: bool = True


# Default columns, their order and the default sort (Name, ascending) match what the
# Open-AudIT 6.0.4 device list shows out of the box: Id, Icon, Type, Name, IP, DNS FQDN,
# Description, OS Family, Manufacturer, Status, Identification. Everything else, custom
# fields included, can be switched on in the column chooser.
BASE_COLUMNS: tuple[ListColumn, ...] = (
    ListColumn("id", "ID", "d.id", None),
    ListColumn("icon", "Icon", "d.icon", None, orderable=False),
    ListColumn("type", "Type", "d.type", "d.type"),
    ListColumn("name", "Name", "d.name", "d.name"),
    ListColumn("ip", "IP", "d.ip", _IP_SEARCH, fmt=sec.ip),
    ListColumn("dns_fqdn", "DNS FQDN", "d.dns_fqdn", "d.dns_fqdn"),
    ListColumn("description", "Description", "d.description", "d.description"),
    ListColumn("os_family", "OS Family", "d.os_family", "d.os_family"),
    ListColumn("manufacturer", "Manufacturer", "d.manufacturer", "d.manufacturer"),
    ListColumn("status", "Status", "d.status", "d.status"),
    ListColumn("identification", "Identification", "d.identification", "d.identification"),
    # Not shown by default (chosen in "表の設定"):
    ListColumn("model", "Model", "d.model", "d.model", visible=False),
    ListColumn("serial", "Serial", "d.serial", "d.serial", visible=False),
    ListColumn("os_name", "OS Name", "d.os_name", "d.os_name", visible=False),
    ListColumn("environment", "Environment", "d.environment", "d.environment", visible=False),
    ListColumn("org_name", "Organisation", "o.name", "o.name", visible=False),
    ListColumn("location_name", "Location", "l.name", "l.name", visible=False),
    ListColumn("last_seen", "Last Seen", "d.last_seen", "d.last_seen", visible=False),
)

# Exact-match filters accepted from the query string (links, facets).
EXACT_FILTERS = {
    "type": "d.type",
    "os_family": "d.os_family",
    "os_group": "d.os_group",
    "manufacturer": "d.manufacturer",
    "model": "d.model",
    "status": "d.status",
    "environment": "d.environment",
    "org_id": "d.org_id",
    "location_id": "d.location_id",
}

_FROM = (
    "FROM devices d "
    "LEFT JOIN orgs o ON o.id = d.org_id "
    "LEFT JOIN locations l ON l.id = d.location_id"
)


def _field_value_sql(field_id: int) -> str:
    # Latest stored value of a custom field for the current device row.
    return (
        "(SELECT fv.value FROM field fv "
        f"WHERE fv.device_id = d.id AND fv.field_id = {int(field_id)} "
        "ORDER BY fv.id DESC LIMIT 1)"
    )


def list_columns() -> list[ListColumn]:
    cols = list(BASE_COLUMNS)
    for f in custom_fields():
        expr = _field_value_sql(f["id"])
        cols.append(ListColumn(f["key"], f["name"], expr, expr, visible=False))
    return cols


@dataclass
class DeviceQuery:
    """Everything that narrows down the device list."""

    q: str = ""
    exact: dict[str, str] | None = None
    custom: dict[int, str] | None = None
    column_search: dict[str, str] | None = None
    order: list[tuple[str, str]] | None = None
    start: int = 0
    length: int = 25  # -1 = all


def _where(query: DeviceQuery, columns: list[ListColumn]) -> tuple[str, list]:
    clauses: list[str] = []
    params: list = []

    for key, value in (query.exact or {}).items():
        expr = EXACT_FILTERS.get(key)
        if expr and value != "":
            clauses.append(f"{expr} = %s")
            params.append(value)

    fields_by_id = {f["id"]: f for f in custom_fields()}
    for field_id, value in (query.custom or {}).items():
        field = fields_by_id.get(field_id)
        if not field or value == "":
            continue
        expr = _field_value_sql(field_id)
        if field["type"] == "list":
            clauses.append(f"{expr} = %s")
            params.append(value)
        else:
            clauses.append(f"{expr} LIKE %s")
            params.append(f"%{_escape_like(value)}%")

    by_key = {c.key: c for c in columns}
    for key, value in (query.column_search or {}).items():
        col = by_key.get(key)
        if col and col.search_sql and value:
            clauses.append(f"{col.search_sql} LIKE %s")
            params.append(f"%{_escape_like(value)}%")

    if query.q:
        like = f"%{_escape_like(query.q)}%"
        exprs = [c.search_sql for c in BASE_COLUMNS if c.search_sql]
        ors = [f"{e} LIKE %s" for e in exprs]
        ors.append(
            "EXISTS (SELECT 1 FROM field fq WHERE fq.device_id = d.id AND fq.value LIKE %s)"
        )
        clauses.append("(" + " OR ".join(ors) + ")")
        params.extend([like] * (len(exprs) + 1))

    return ("WHERE " + " AND ".join(clauses)) if clauses else "", params


def _escape_like(value: str) -> str:
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def search_devices(query: DeviceQuery) -> dict:
    columns = list_columns()
    by_key = {c.key: c for c in columns}
    where, params = _where(query, columns)

    order_parts = []
    for key, direction in query.order or [("name", "asc")]:
        col = by_key.get(key)
        if col and col.orderable:
            order_parts.append(f"{col.sql} {'DESC' if direction == 'desc' else 'ASC'}")
    order_parts.append("d.id ASC")

    select = ", ".join(f"{c.sql} AS `{c.key}`" for c in columns)
    sql = f"SELECT {select} {_FROM} {where} ORDER BY {', '.join(order_parts)}"
    page_params = list(params)
    if query.length != -1:
        sql += " LIMIT %s OFFSET %s"
        page_params += [max(1, min(query.length, 1000)), max(0, query.start)]

    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) AS n FROM devices")
        total = cur.fetchone()["n"]
        if where:
            cur.execute(f"SELECT COUNT(*) AS n {_FROM} {where}", params)
            filtered = cur.fetchone()["n"]
        else:
            filtered = total
        cur.execute(sql, page_params)
        rows = cur.fetchall()

    data = [{c.key: c.fmt(row[c.key]) for c in columns} for row in rows]
    return {"total": total, "filtered": filtered, "rows": data, "columns": columns}


def facets() -> dict:
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            "SELECT os_family AS value, MIN(icon) AS icon, COUNT(*) AS n FROM devices "
            "WHERE os_family IS NOT NULL AND os_family != '' GROUP BY os_family ORDER BY os_family"
        )
        os_families = cur.fetchall()
        cur.execute(
            "SELECT type AS value, COUNT(*) AS n FROM devices "
            "WHERE type IS NOT NULL AND type != '' GROUP BY type ORDER BY type"
        )
        types = cur.fetchall()
        cur.execute(
            "SELECT o.id, o.name, COUNT(d.id) AS n FROM orgs o "
            "LEFT JOIN devices d ON d.org_id = o.id GROUP BY o.id, o.name ORDER BY o.name"
        )
        orgs = cur.fetchall()
        result = {"os_families": os_families, "types": types, "orgs": orgs}
        for key, column in (("statuses", "status"), ("environments", "environment")):
            cur.execute(
                f"SELECT {column} AS value, COUNT(*) AS n FROM devices "
                f"WHERE {column} IS NOT NULL AND {column} != '' GROUP BY {column} ORDER BY {column}"
            )
            result[key] = cur.fetchall()
        cur.execute(
            "SELECT l.id, l.name, COUNT(d.id) AS n FROM locations l "
            "LEFT JOIN devices d ON d.location_id = l.id GROUP BY l.id, l.name ORDER BY l.name"
        )
        result["locations"] = cur.fetchall()
    return result


# ---------------------------------------------------------------------------
# Device detail
# ---------------------------------------------------------------------------

_SPECIAL_SQL = {
    "application": (
        "SELECT application.*, applications.name AS `applications.name`, "
        "applications.description AS `applications.description` FROM application "
        "LEFT JOIN applications ON applications.id = application.application_id "
        "WHERE application.device_id = %s"
    ),
    "cluster": (
        "SELECT cluster.*, clusters.name AS `clusters.name`, clusters.purpose AS `clusters.purpose` "
        "FROM cluster LEFT JOIN clusters ON clusters.id = cluster.cluster_id "
        "WHERE cluster.device_id = %s"
    ),
    "discovery_log": (
        "SELECT discovery_log.*, discoveries.name AS `discoveries.name` FROM discovery_log "
        "LEFT JOIN discoveries ON discoveries.id = discovery_log.discovery_id "
        "WHERE discovery_log.device_id = %s ORDER BY discovery_log.timestamp DESC LIMIT %s"
    ),
    # Never read the (encrypted) credential payload, only its description.
    "credential": "SELECT id, name, type, description FROM credential WHERE device_id = %s",
    "attachment": (
        "SELECT id, name, filename, edited_by, edited_date FROM attachment WHERE device_id = %s"
    ),
    "image": "SELECT id, name, filename, edited_by, edited_date FROM image WHERE device_id = %s",
}

# History tables can grow large; cap what the detail page loads.
LOG_ROW_LIMIT = 1000


def get_device_detail(device_id: int) -> dict | None:
    tables = existing_tables()
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            "SELECT d.*, o.name AS org_name, l.name AS location_name, "
            "l.address AS location_address, l.city AS location_city, "
            "l.state AS location_state, l.country AS location_country "
            f"{_FROM} WHERE d.id = %s",
            (device_id,),
        )
        device = cur.fetchone()
        if not device:
            return None

        components: dict[str, list[dict]] = {}
        for section in sec.SECTIONS:
            table = section.table
            if not table or table not in tables or table in components:
                continue
            if table in _SPECIAL_SQL:
                sql = _SPECIAL_SQL[table]
                args: tuple = (device_id, LOG_ROW_LIMIT) if "LIMIT %s" in sql else (device_id,)
            elif table in sec.CURRENT_TABLES:
                sql = f"SELECT * FROM `{table}` WHERE device_id = %s AND current = 'y'"
                args = (device_id,)
            else:
                order = ", ".join(section.order) or "id"
                sql = f"SELECT * FROM `{table}` WHERE device_id = %s ORDER BY {order} LIMIT %s"
                args = (device_id, LOG_ROW_LIMIT)
            cur.execute(sql, args)
            components[table] = cur.fetchall()

        extra = {
            "location_name": device.get("location_name"),
            "location_address": device.get("location_address"),
            "location_city": device.get("location_city"),
            "location_state": device.get("location_state"),
            "location_country": device.get("location_country"),
            "rack_name": "Not in a rack",
            "rack_position": "",
            "rack_location": "",
        }
        if {"rack_devices", "racks"} <= tables:
            cur.execute(
                "SELECT racks.name AS rack_name, rack_devices.position AS rack_position, "
                "locations.name AS rack_location FROM rack_devices "
                "LEFT JOIN racks ON racks.id = rack_devices.rack_id "
                "LEFT JOIN locations ON locations.id = racks.location_id "
                "WHERE rack_devices.device_id = %s LIMIT 1",
                (device_id,),
            )
            rack = cur.fetchone()
            if rack:
                extra.update(rack)

        cur.execute(
            "SELECT fv.field_id, fv.value FROM field fv "
            "INNER JOIN (SELECT field_id, MAX(id) AS max_id FROM field "
            "            WHERE device_id = %s GROUP BY field_id) latest ON latest.max_id = fv.id",
            (device_id,),
        )
        values = {int(r["field_id"]): r["value"] for r in cur.fetchall()}

    fields = [dict(f, value=sec.text(values.get(f["id"]))) for f in custom_fields()]
    return {"device": device, "components": components, "extra": extra, "fields": fields}


# ---------------------------------------------------------------------------
# Helpers for edits (writes themselves go through the Open-AudIT API)
# ---------------------------------------------------------------------------

def get_custom_field(field_id: int) -> dict | None:
    return next((f for f in custom_fields() if f["id"] == field_id), None)


def existing_device_ids(device_ids: list[int]) -> set[int]:
    if not device_ids:
        return set()
    placeholders = ",".join(["%s"] * len(device_ids))
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT id FROM devices WHERE id IN ({placeholders})", device_ids)
        return {int(r["id"]) for r in cur.fetchall()}


def get_field_values(device_ids: list[int], field_id: int) -> dict[int, str]:
    """Latest value of one custom field for the given devices."""
    if not device_ids:
        return {}
    placeholders = ",".join(["%s"] * len(device_ids))
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            "SELECT fv.device_id, fv.value FROM field fv "
            "INNER JOIN (SELECT device_id, MAX(id) AS max_id FROM field "
            f"            WHERE field_id = %s AND device_id IN ({placeholders}) GROUP BY device_id) latest "
            "ON latest.max_id = fv.id",
            [field_id, *device_ids],
        )
        return {int(r["device_id"]): sec.text(r["value"]) for r in cur.fetchall()}


def device_column_types() -> dict[str, dict]:
    """Type information for the ``devices`` columns (max length, nullability)."""

    def load():
        with get_connection() as conn, conn.cursor() as cur:
            cur.execute(
                "SELECT column_name AS name, data_type, character_maximum_length AS max_len "
                "FROM information_schema.columns "
                "WHERE table_schema = DATABASE() AND table_name = 'devices'"
            )
            return {r["name"]: r for r in cur.fetchall()}

    return _cached("device_columns", load)


def get_device_values(device_ids: list[int], column: str) -> dict[int, Any]:
    """Current value of one ``devices`` column (column must be whitelisted by the caller)."""
    if not device_ids:
        return {}
    if column not in sec.EDITABLE_COLUMNS:
        raise ValueError(f"column not editable: {column}")
    placeholders = ",".join(["%s"] * len(device_ids))
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            f"SELECT id, `{column}` AS v FROM devices WHERE id IN ({placeholders})", device_ids
        )
        return {int(r["id"]): r["v"] for r in cur.fetchall()}


def _api_user_org_ids(cur, username: str) -> set[int]:
    """Orgs the Open-AudIT API account can act on: its own orgs and their descendants."""
    cur.execute("SELECT orgs FROM users WHERE name = %s", (username,))
    row = cur.fetchone()
    if not row:
        return set()
    try:
        own = {int(o) for o in json.loads(row["orgs"] or "[]")}
    except (TypeError, ValueError):
        return set()
    cur.execute("SELECT id, parent_id FROM orgs")
    children: dict[int, list[int]] = {}
    for r in cur.fetchall():
        if r["parent_id"] is not None and int(r["parent_id"]) != int(r["id"]):
            children.setdefault(int(r["parent_id"]), []).append(int(r["id"]))
    result, stack = set(), list(own)
    while stack:
        org = stack.pop()
        if org in result:
            continue
        result.add(org)
        stack.extend(children.get(org, []))
    return result


def edit_options(api_user: str) -> dict[str, list[tuple[str, str]]]:
    """Choices for the select-type device attributes, as (value, label) pairs.

    Organisations and locations are limited to what the API account may use, like
    Open-AudIT's own device page does for the logged-in user. (Open-AudIT accepts
    any org_id through the API, so moving a device to an org outside the account's
    reach would lock the CMDB out of it.)
    """

    def load():
        with get_connection() as conn, conn.cursor() as cur:
            cur.execute(
                "SELECT type, name, value FROM attributes WHERE resource = 'devices' "
                "AND type IN ('class', 'environment', 'status', 'type') ORDER BY type, name"
            )
            options: dict[str, list[tuple[str, str]]] = {}
            for r in cur.fetchall():
                key = f"attr:{r['type']}"
                value = sec.text(r["value"])
                if any(v == value for v, _ in options.get(key, [])):
                    continue
                options.setdefault(key, []).append((value, sec.text(r["name"]) or "(none)"))
            org_ids = _api_user_org_ids(cur, api_user) if api_user else set()
            cur.execute("SELECT id, name FROM orgs ORDER BY name")
            options["orgs"] = [
                (str(r["id"]), r["name"]) for r in cur.fetchall() if int(r["id"]) in org_ids
            ]
            # Open-AudIT always offers the locations of the default org (id 1) too.
            location_orgs = org_ids | {1} if org_ids else set()
            cur.execute("SELECT id, name, org_id FROM locations ORDER BY name")
            options["locations"] = [
                (str(r["id"]), r["name"]) for r in cur.fetchall()
                if int(r["org_id"]) in location_orgs
            ]
        options["yn"] = [("n", "No"), ("y", "Yes")]
        return options

    return _cached(f"edit_options:{api_user}", load)

