"""Turn database rows into what the templates render."""

from __future__ import annotations

from urllib.parse import urlencode

from app import edits
from app import sections as sec

# Sections of the "Summary" group that Open-AudIT only lists when they have content.
_CONDITIONAL_SUMMARY = {
    "cloud": lambda d: bool(d["device"].get("instance_type")),
    "ip": lambda d: bool(d["components"].get("ip")),
    "snmp": lambda d: bool(d["device"].get("snmp_oid")),
    "windows": lambda d: bool(d["components"].get("windows")),
}

# Where each section goes on the detail page ("CMDB Console" layout).
OVERVIEW_MAIN = ["summary", "details", "ip", "location", "purchase", "windows", "snmp", "cloud",
                 "cell_details", "firstwave"]
OVERVIEW_SIDE = ["fields", "applications", "cluster", "credentials", "attachments", "images"]
HISTORY = ["edit_log", "change_log", "audit_log", "discovery_log"]
TABS = [
    ("overview", "概要"),
    ("hardware", "ハードウェア"),
    ("software", "ソフトウェア"),
    ("settings", "設定"),
    ("history", "変更履歴"),
]

# Values shown in the monospace face (addresses, host names, serial numbers).
MONO_LABELS = {
    "IP", "Mac", "MAC", "Netmask", "Hostname", "DNS Hostname", "FQDN", "DNS FQDN", "Serial", "UUID", "OS CPE",
    "Service Tag", "Serial IMEI", "Serial SIM", "Gateway", "Destination", "Next Hop", "Mask", "Key",
    "Submitted From", "MAC Address", "IP Address", "SNMP OID",
}
# Ledger values the design system wants flagged as "未設定" (red) when empty.
UNSET_KEYS = {"owner", "maintenance_expires"}


def type_icon(device_type: str | None) -> str:
    return (device_type or "unknown").strip().lower().replace(" ", "_") or "unknown"


def _form_value(col: sec.Col, section: sec.Section, detail: dict) -> str:
    if col.source == "first":
        rows = detail["components"].get(section.table or "") or [{}]
        return col.fmt(rows[0].get(col.key))
    if col.source == "extra":
        return col.fmt(detail["extra"].get(col.key))
    return col.fmt(detail["device"].get(col.key))


def _link(col: sec.Col, raw_value) -> str | None:
    if not col.link or raw_value in (None, ""):
        return None
    return "/devices?" + urlencode({col.link: raw_value})


def _edit_info(edit_field: "edits.EditField", raw) -> dict:
    return {**edit_field.public(), "value": edits.display_value(edit_field, raw)}


def _item(label: str, value: str, key: str | None = None, link=None, edit=None) -> dict:
    return {
        "label": label,
        "value": value,
        "link": link,
        "edit": edit,
        "mono": label in MONO_LABELS,
        "status": key == "status",
        "unset_label": "未設定" if key in UNSET_KEYS else "",
    }


def build_device_page(detail: dict, editable: bool = False) -> dict:
    device = detail["device"]
    panels: dict[str, dict] = {}
    groups: dict[str, list[dict]] = {g: [] for g, _ in sec.GROUPS}

    for section in sec.SECTIONS:
        rows = detail["components"].get(section.table or "", [])

        if section.group == "summary":
            check = _CONDITIONAL_SUMMARY.get(section.key)
            if check and not check(detail):
                continue
        elif not rows:
            continue

        panel = {
            "key": section.key,
            "title": section.title,
            "kind": section.kind,
            "count": len(rows) if section.table else None,
        }

        if section.key == "fields":
            panel["kind"] = "form"
            panel["items"] = [
                _item(f["name"], f["value"],
                      edit=_edit_info(edits.custom_field(f), f["value"]) if editable else None)
                for f in detail["fields"]
            ]
        elif section.kind == "form":
            panel["items"] = [
                _item(
                    col.label,
                    _form_value(col, section, detail),
                    key=col.edit_column or col.key,
                    link=_link(col, device.get(col.key)) if col.source == "device" else None,
                    edit=_page_edit(col, device) if editable else None,
                )
                for group in section.columns
                for col in group
            ]
        else:
            panel["headers"] = [c.label for c in section.columns]
            panel["mono"] = [c.label in MONO_LABELS for c in section.columns]
            panel["rows"] = [[c.fmt(row.get(c.key)) for c in section.columns] for row in rows]

        panels[section.key] = panel
        groups[section.group].append(panel)

    def pick(keys):
        return [panels[k] for k in keys if k in panels]

    tabs = []
    for key, label in TABS:
        if key == "overview":
            tab = {"main": pick(OVERVIEW_MAIN), "side": pick(OVERVIEW_SIDE), "count": None}
        elif key == "history":
            items = pick(HISTORY)
            tab = {"main": items, "side": [], "count": sum(p["count"] or 0 for p in items)}
        else:
            tab = {"main": groups[key], "side": [], "count": len(groups[key])}
        tab.update(key=key, label=label)
        tabs.append(tab)

    return {
        "device": device,
        "device_icon": device.get("icon") or "unknown",
        "tabs": tabs,
        "section_tabs": {p["key"]: t["key"] for t in tabs for p in t["main"] + t["side"]},
        "key_tiles": _key_tiles(detail),
        "missing": _missing(device),
        "recent_changes": _recent_changes(detail),
    }


def _key_tiles(detail: dict) -> list[dict]:
    d = detail["device"]
    extra = detail["extra"]
    t = sec.text
    return [
        {"label": "IP アドレス", "lines": [t(sec.ip(d.get("ip")))], "mono": True},
        {"label": "OS", "lines": [t(d.get("os_name")) or t(d.get("os_family"))]},
        {"label": "メーカー / モデル", "lines": [t(d.get("manufacturer")), t(d.get("model"))]},
        {"label": "CPU / メモリ", "lines": [
            f"{t(d.get('processor_count')) or '—'} 個 / {sec.device_memory(d.get('memory_count')) or '—'}"]},
        {"label": "組織 / 場所", "lines": [t(d.get("org_name")), t(extra.get("location_name"))]},
        {"label": "最終監査", "lines": [t(d.get("last_seen")), t(d.get("last_seen_by"))], "second_muted": True},
    ]


def _missing(device: dict) -> list[str]:
    names = {"owner": "Owner（担当者）", "maintenance_expires": "Maintenance Expires（保守期限）"}
    return [label for key, label in names.items() if not sec.text(device.get(key))]


def _recent_changes(detail: dict, limit: int = 5) -> list[dict]:
    rows = detail["components"].get("edit_log", [])[:limit]

    def short(value) -> str:
        value = sec.text(value)
        return value if len(value) <= 40 else value[:39] + "…"

    return [
        {"column": sec.text(r.get("db_column")), "previous": short(r.get("previous_value")),
         "value": short(r.get("value")), "when": sec.text(r.get("timestamp")), "by": sec.text(r.get("source"))}
        for r in rows
    ]


def _page_edit(col: sec.Col, device: dict) -> dict | None:
    column = col.edit_column
    if not column:
        return None
    edit_field = edits.page_field(column, col.label)
    return _edit_info(edit_field, device.get(column)) if edit_field else None
