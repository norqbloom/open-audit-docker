"""Custom field edits: validation and applying changes through the Open-AudIT API."""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field

from app import db
from app.oa_api import OpenAudITError, get_client

log = logging.getLogger("cmdb.edits")

MAX_VALUE_LENGTH = 1000
MAX_BULK_DEVICES = 500
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_CONTROL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


class EditError(ValueError):
    """Invalid edit request (shown to the user)."""


def edit_enabled() -> bool:
    return get_client().configured


def validate_value(field_def: dict, value) -> str:
    if value is None:
        value = ""
    if not isinstance(value, str):
        raise EditError("値は文字列で指定してください。")
    value = _CONTROL_RE.sub("", value).strip()
    if len(value) > MAX_VALUE_LENGTH:
        raise EditError(f"値が長すぎます（最大 {MAX_VALUE_LENGTH} 文字）。")
    if value == "":
        return value
    if field_def["type"] == "list" and value not in field_def["options"]:
        raise EditError(f"「{field_def['name']}」に選べる値ではありません: {value}")
    if field_def["type"] == "date" and not _DATE_RE.match(value):
        raise EditError("日付は YYYY-MM-DD 形式で指定してください。")
    return value


def _field(field_id) -> dict:
    try:
        field_id = int(field_id)
    except (TypeError, ValueError):
        raise EditError("フィールドの指定が正しくありません。") from None
    field_def = db.get_custom_field(field_id)
    if field_def is None:
        raise EditError("指定されたフィールドが見つかりません。")
    return field_def


def update_one(device_id: int, field_id, value, actor: str) -> str:
    field_def = _field(field_id)
    value = validate_value(field_def, value)
    if not db.existing_device_ids([device_id]):
        raise EditError("デバイスが見つかりません。")
    get_client().update_device(device_id, {field_def["name"]: value})
    saved = db.get_field_values([device_id], field_def["id"]).get(device_id, "")
    log.info("field update by %s: device=%s field=%s value=%r", actor, device_id,
             field_def["name"], saved)
    return saved


@dataclass
class BulkResult:
    updated: list[int] = field(default_factory=list)
    unchanged: list[int] = field(default_factory=list)
    failed: dict[int, str] = field(default_factory=dict)


def update_bulk(device_ids, field_id, value, actor: str) -> BulkResult:
    field_def = _field(field_id)
    value = validate_value(field_def, value)
    try:
        ids = sorted({int(i) for i in device_ids})
    except (TypeError, ValueError):
        raise EditError("デバイスの指定が正しくありません。") from None
    if not ids:
        raise EditError("デバイスが選択されていません。")
    if len(ids) > MAX_BULK_DEVICES:
        raise EditError(f"一度に更新できるのは {MAX_BULK_DEVICES} 台までです。")

    existing = db.existing_device_ids(ids)
    current = db.get_field_values(ids, field_def["id"])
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
            client.update_device(device_id, {field_def["name"]: value})
            result.updated.append(device_id)
        except OpenAudITError as exc:
            result.failed[device_id] = str(exc)
            if not result.updated and len(result.failed) == 1 and "ログイン" in str(exc):
                # Credentials are wrong: every other device would fail the same way.
                for rest in ids[ids.index(device_id) + 1:]:
                    result.failed[rest] = str(exc)
                break
    log.info("bulk field update by %s: field=%s value=%r updated=%d unchanged=%d failed=%d",
             actor, field_def["name"], value, len(result.updated), len(result.unchanged),
             len(result.failed))
    return result
