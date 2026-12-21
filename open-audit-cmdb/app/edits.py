"""Device edits: validation and applying changes through the Open-AudIT API.

Two kinds of attribute can be edited, both through ``PATCH /devices/{id}``:

* custom fields (``fields`` / ``field`` tables), addressed as ``cf_<id>``;
* the standard ``devices`` columns that Open-AudIT's own device page lets a user
  edit (``sections.EDITABLE_COLUMNS``), addressed by column name.
"""

from __future__ import annotations

import ipaddress
import logging
import os
import re
from dataclasses import dataclass, field

from app import db
from app import sections as sec
from app.oa_api import OpenAudITError, get_client

log = logging.getLogger("cmdb.edits")

MAX_VALUE_LENGTH = 1000
MAX_TEXT_LENGTH = 10000  # mediumtext columns such as description
MAX_BULK_DEVICES = 500
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_CONTROL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
# Open-AudIT's "no date" value: the default of every date column in `devices`.
EMPTY_DATE = "2000-01-01"
# Saving these changes what the page header, key tiles or notification show.
_RELOAD_COLUMNS = {"name", "org_id", "location_id", "status", "environment", "class", "owner",
                   "maintenance_expires", "ip", "manufacturer", "model", "os_name"}


class EditError(ValueError):
    """Invalid edit request (shown to the user)."""


def edit_enabled() -> bool:
    return get_client().configured


def _api_user() -> str:
    return os.getenv("OA_API_USER", "").strip()


@dataclass
class EditField:
    key: str  # cf_<id> or devices column
    label: str
    kind: str  # text | date | int | ip | select
    attribute: str  # name sent to the Open-AudIT API
    options: list[tuple[str, str]] = field(default_factory=list)  # select: (value, label)
    max_len: int = MAX_VALUE_LENGTH
    bulk: bool = True
    required: bool = False
    custom_field_id: int | None = None

    @property
    def is_custom(self) -> bool:
        return self.custom_field_id is not None

    def public(self) -> dict:
        """What the browser needs to build an input for this field."""
        return {"key": self.key, "label": self.label, "kind": self.kind,
                "options": self.options, "max_len": self.max_len}


# ---------------------------------------------------------------------------
# Field lookup
# ---------------------------------------------------------------------------

def _labels() -> dict[str, str]:
    """devices column -> label, taken from the device page sections."""
    labels: dict[str, str] = {}
    for section in sec.SECTIONS:
        if section.kind != "form":
            continue
        for group in section.columns:
            for col in group:
                column = col.edit_column
                if column and column not in labels:
                    labels[column] = col.label
    return labels


def custom_field(field_def: dict) -> EditField:
    kind = {"list": "select", "date": "date"}.get(field_def["type"], "text")
    return EditField(
        key=field_def["key"], label=field_def["name"], kind=kind, attribute=field_def["name"],
        options=[(o, o) for o in field_def["options"]], custom_field_id=field_def["id"],
    )


def _device_field(column: str, label: str | None = None) -> EditField:
    spec = sec.EDITABLE_COLUMNS[column]
    info = db.device_column_types().get(column)
    if info is None:
        raise EditError(f"この Open-AudIT には {column} 列がありません。")
    max_len = info["max_len"] or MAX_VALUE_LENGTH
    if info["data_type"] in ("mediumtext", "longtext", "text"):
        max_len = MAX_TEXT_LENGTH
    options = db.edit_options(_api_user()).get(spec.options or "", []) if spec.kind == "select" else []
    return EditField(
        key=column, label=label or _labels().get(column, column), kind=spec.kind,
        attribute=column, options=list(options), max_len=min(max_len, MAX_TEXT_LENGTH),
        bulk=spec.bulk, required=spec.required,
    )


def get_field(key) -> EditField:
    if not isinstance(key, str) or not key:
        raise EditError("フィールドの指定が正しくありません。")
    if key.startswith("cf_") and key[3:].isdigit():
        field_def = db.get_custom_field(int(key[3:]))
        if field_def is None:
            raise EditError("指定されたフィールドが見つかりません。")
        return custom_field(field_def)
    if key in sec.EDITABLE_COLUMNS:
        return _device_field(key)
    raise EditError("このフィールドは編集できません。")


def bulk_fields() -> list[EditField]:
    """Everything the list page's bulk editor offers: standard fields, then custom fields."""
    result = []
    for column, label in _labels().items():
        if sec.EDITABLE_COLUMNS[column].bulk and column in db.device_column_types():
            result.append(_device_field(column, label))
    result += [custom_field(f) for f in db.custom_fields()]
    return result


def page_field(column: str, label: str) -> EditField | None:
    """Field definition for the device page (None if this Open-AudIT lacks the column)."""
    if column not in db.device_column_types():
        return None
    return _device_field(column, label)


# ---------------------------------------------------------------------------
# Values
# ---------------------------------------------------------------------------

def display_value(edit_field: EditField, raw) -> str:
    """The value as the input shows it (dates without Open-AudIT's placeholder, plain IPs)."""
    if edit_field.kind == "ip":
        return sec.ip(raw)
    value = sec.text(raw)
    if edit_field.kind == "int" and edit_field.key != "switch_device_id" and value == "0":
        return ""
    return value


def validate_value(edit_field: EditField, value) -> str:
    """Check a value from the browser; returns what is sent to Open-AudIT."""
    if value is None:
        value = ""
    if not isinstance(value, str):
        raise EditError("値は文字列で指定してください。")
    value = _CONTROL_RE.sub("", value).strip()
    if len(value) > edit_field.max_len:
        raise EditError(f"値が長すぎます（最大 {edit_field.max_len} 文字）。")
    if value == "":
        if edit_field.required:
            raise EditError(f"「{edit_field.label}」は空にできません。")
        if edit_field.kind == "date" and not edit_field.is_custom:
            return EMPTY_DATE
        if edit_field.kind == "int" and edit_field.key != "switch_device_id":
            return "0"
        if edit_field.kind == "select" and not edit_field.is_custom:
            if not any(v == "" for v, _ in edit_field.options):
                raise EditError(f"「{edit_field.label}」を選択してください。")
        return value

    kind = edit_field.kind
    if kind == "select" and value not in {v for v, _ in edit_field.options}:
        raise EditError(f"「{edit_field.label}」に選べる値ではありません: {value}")
    if kind == "date" and not _DATE_RE.match(value):
        raise EditError("日付は YYYY-MM-DD 形式で指定してください。")
    if kind == "int":
        if not value.isdigit() or int(value) > 4294967295:
            raise EditError(f"「{edit_field.label}」は 0 以上の整数で指定してください。")
        value = str(int(value))
    if kind == "ip":
        try:
            value = str(ipaddress.ip_address(value))
        except ValueError:
            raise EditError("IP アドレスの形式が正しくありません。") from None
    return value


def _current_values(edit_field: EditField, device_ids: list[int]) -> dict[int, str]:
    """Current values, in the same form validate_value returns."""
    if edit_field.is_custom:
        return db.get_field_values(device_ids, edit_field.custom_field_id)
    raw = db.get_device_values(device_ids, edit_field.key)
    result = {}
    for device_id, value in raw.items():
        if edit_field.kind == "ip":
            result[device_id] = sec.ip(value)
        elif edit_field.kind == "date":
            result[device_id] = sec.text(value) or EMPTY_DATE
        elif value is None:
            result[device_id] = ""
        else:
            result[device_id] = sec.text(value)
    return result


# ---------------------------------------------------------------------------
# Updates
# ---------------------------------------------------------------------------

def update_one(device_id: int, key, value, actor: str) -> dict:
    edit_field = get_field(key)
    value = validate_value(edit_field, value)
    if not db.existing_device_ids([device_id]):
        raise EditError("デバイスが見つかりません。")
    get_client().update_device(device_id, {edit_field.attribute: value})
    if edit_field.is_custom:
        saved = db.get_field_values([device_id], edit_field.custom_field_id).get(device_id, "")
    else:
        saved = db.get_device_values([device_id], edit_field.key).get(device_id)
    shown = display_value(edit_field, saved)
    log.info("field update by %s: device=%s field=%s value=%r", actor, device_id,
             edit_field.attribute, shown)
    return {"value": shown, "reload": edit_field.key in _RELOAD_COLUMNS}


@dataclass
class BulkResult:
    updated: list[int] = field(default_factory=list)
    unchanged: list[int] = field(default_factory=list)
    failed: dict[int, str] = field(default_factory=dict)


def update_bulk(device_ids, key, value, actor: str) -> BulkResult:
    edit_field = get_field(key)
    if not edit_field.bulk:
        raise EditError(f"「{edit_field.label}」は一括編集できません。")
    value = validate_value(edit_field, value)
    try:
        ids = sorted({int(i) for i in device_ids})
    except (TypeError, ValueError):
        raise EditError("デバイスの指定が正しくありません。") from None
    if not ids:
        raise EditError("デバイスが選択されていません。")
    if len(ids) > MAX_BULK_DEVICES:
        raise EditError(f"一度に更新できるのは {MAX_BULK_DEVICES} 台までです。")

    existing = db.existing_device_ids(ids)
    current = _current_values(edit_field, ids)
    client = get_client()
    result = BulkResult()
    for device_id in ids:
        if device_id not in existing:
            result.failed[device_id] = "デバイスが見つかりません"
            continue
        if current.get(device_id, "") == value:
            result.unchanged.append(device_id)  # avoid noise in the Edit Log
            continue
        try:
            client.update_device(device_id, {edit_field.attribute: value})
            result.updated.append(device_id)
        except OpenAudITError as exc:
            result.failed[device_id] = str(exc)
            if not result.updated and len(result.failed) == 1 and "ログイン" in str(exc):
                # Credentials are wrong: every other device would fail the same way.
                for rest in ids[ids.index(device_id) + 1:]:
                    result.failed[rest] = str(exc)
                break
    log.info("bulk field update by %s: field=%s value=%r updated=%d unchanged=%d failed=%d",
             actor, edit_field.attribute, value, len(result.updated), len(result.unchanged),
             len(result.failed))
    return result
