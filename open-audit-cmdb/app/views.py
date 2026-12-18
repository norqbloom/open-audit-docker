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


def build_device_page(detail: dict, editable: bool = False) -> dict:
    device = detail["device"]
    panels = []
    menu: dict[str, list[dict]] = {g: [] for g, _ in sec.GROUPS}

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
            "icon": section.icon or section.key,
            "count": len(rows) if section.table else None,
        }

        if section.key == "fields":
            panel["form"] = _chunk(
                [
                    {"label": f["name"], "value": f["value"], "link": None,
                     "edit": _edit_info(edits.custom_field(f), f["value"]) if editable else None}
                    for f in detail["fields"]
                ],
                3,
            )
        elif section.kind == "form":
            panel["form"] = [
                [
                    {
                        "label": col.label,
                        "value": _form_value(col, section, detail),
                        "link": _link(col, device.get(col.key)) if col.source == "device" else None,
                        "edit": _page_edit(col, device) if editable else None,
                    }
                    for col in group
                ]
                for group in section.columns
            ]
        else:
            panel["headers"] = [c.label for c in section.columns]
            panel["rows"] = [[c.fmt(row.get(c.key)) for c in section.columns] for row in rows]

        panels.append(panel)
        menu[section.group].append(panel)

    return {
        "device": device,
        "device_icon": device.get("icon") or "unknown",
        "panels": panels,
        "menu": [(key, title, menu[key]) for key, title in sec.GROUPS if menu[key]],
    }


def _page_edit(col: sec.Col, device: dict) -> dict | None:
    column = col.edit_column
    if not column:
        return None
    edit_field = edits.page_field(column, col.label)
    return _edit_info(edit_field, device.get(column)) if edit_field else None


def _chunk(items: list, n: int) -> list[list]:
    """Distribute items over n columns, row by row (like Open-AudIT's Fields panel)."""
    columns: list[list] = [[] for _ in range(n)]
    for i, item in enumerate(items):
        columns[i % n].append(item)
    return columns
