import os
import pymysql
from pymysql.cursors import DictCursor


def get_connection():
    return pymysql.connect(
        host=os.getenv("DB_HOST", "db"),
        port=int(os.getenv("DB_PORT", "3306")),
        user=os.getenv("DB_USER", "cmdb_read"),
        password=os.getenv("DB_PASS", ""),
        database=os.getenv("DB_NAME", "openaudit"),
        charset="utf8mb4",
        cursorclass=DictCursor,
        read_timeout=10,
    )


def get_filter_options():
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT id, name FROM orgs ORDER BY name")
            orgs = cur.fetchall()

            cur.execute(
                "SELECT DISTINCT os_family FROM devices "
                "WHERE os_family IS NOT NULL AND os_family != '' "
                "ORDER BY os_family"
            )
            os_families = [row["os_family"] for row in cur.fetchall()]

            cur.execute(
                "SELECT id, name, type, `values` "
                "FROM fields "
                "WHERE name NOT LIKE 'nmis\\_%' "
                "ORDER BY id"
            )
            custom_fields = []
            for row in cur.fetchall():
                options = [
                    v.strip()
                    for v in (row["values"] or "").split(",")
                    if v.strip()
                ]
                custom_fields.append(
                    {
                        "id": row["id"],
                        "name": row["name"],
                        "type": row["type"],
                        "options": options,
                    }
                )

    return {
        "orgs": orgs,
        "os_families": os_families,
        "custom_fields": custom_fields,
    }


def search_devices(
    q: str = "",
    org_id: str = "",
    os_family: str = "",
    custom_filters: dict[int, str] | None = None,
    custom_fields_meta: list[dict] | None = None,
):
    custom_filters = custom_filters or {}
    meta_by_id = {f["id"]: f for f in (custom_fields_meta or [])}

    where_clauses = ["1=1"]
    params: list = []

    if q:
        like_q = f"%{q}%"
        where_clauses.append(
            "("
            "d.name LIKE %s OR d.ip LIKE %s OR d.os_name LIKE %s "
            "OR EXISTS ("
            "  SELECT 1 FROM field fv "
            "  INNER JOIN ("
            "    SELECT device_id, field_id, MAX(id) AS max_id "
            "    FROM field GROUP BY device_id, field_id"
            "  ) fl ON fv.id = fl.max_id "
            "  WHERE fv.device_id = d.id AND fv.value LIKE %s"
            ")"
            ")"
        )
        params.extend([like_q, like_q, like_q, like_q])

    if org_id:
        where_clauses.append("d.org_id = %s")
        params.append(int(org_id))

    if os_family:
        where_clauses.append("d.os_family = %s")
        params.append(os_family)

    for fid, val in custom_filters.items():
        if not val:
            continue
        ftype = meta_by_id.get(fid, {}).get("type", "varchar")
        if ftype == "list":
            cond = "fv.value = %s"
            param_val = val
        else:
            cond = "fv.value LIKE %s"
            param_val = f"%{val}%"

        where_clauses.append(
            "EXISTS ("
            "  SELECT 1 FROM field fv "
            "  INNER JOIN ("
            "    SELECT device_id, field_id, MAX(id) AS max_id "
            "    FROM field GROUP BY device_id, field_id"
            "  ) fl ON fv.id = fl.max_id "
            f"  WHERE fv.device_id = d.id AND fv.field_id = %s AND {cond}"
            ")"
        )
        params.extend([fid, param_val])

    sql = f"""
        SELECT
            d.id,
            d.name,
            d.ip,
            d.os_family,
            d.os_name,
            d.status,
            d.last_seen,
            o.name AS org_name,
            l.name AS location_name
        FROM devices d
        LEFT JOIN orgs o ON d.org_id = o.id
        LEFT JOIN locations l ON d.location_id = l.id
        WHERE {' AND '.join(where_clauses)}
        ORDER BY d.name ASC
        LIMIT 500
    """

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            devices = cur.fetchall()

            if not devices:
                return []

            device_ids = [d["id"] for d in devices]
            placeholders = ",".join(["%s"] * len(device_ids))
            cur.execute(
                f"""
                SELECT fv.device_id, fv.field_id, fv.value
                FROM field fv
                INNER JOIN (
                    SELECT device_id, field_id, MAX(id) AS max_id
                    FROM field
                    WHERE device_id IN ({placeholders})
                    GROUP BY device_id, field_id
                ) fl ON fv.id = fl.max_id
                """,
                device_ids,
            )
            field_map: dict[int, dict[int, str]] = {}
            for row in cur.fetchall():
                field_map.setdefault(row["device_id"], {})[row["field_id"]] = row["value"]

    for d in devices:
        d["custom"] = field_map.get(d["id"], {})

    return devices
