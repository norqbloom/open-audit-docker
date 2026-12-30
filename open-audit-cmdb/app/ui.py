"""Small HTML pieces of the "CMDB Console" design system (status indicators and tags).

The same mapping is mirrored in static/js/cmdb.js for the DataTables-rendered device list.
"""

from __future__ import annotations

from markupsafe import Markup, escape

_ICONS = {
    "success": '<svg class="cmdb-status__icon" viewBox="0 0 16 16" aria-hidden="true"><circle cx="8" cy="8" r="7" fill="#24a148"/>'
               '<path d="M4.8 8.2 7 10.4l4.2-4.6" fill="none" stroke="#fff" stroke-width="1.6"/></svg>',
    "error": '<svg class="cmdb-status__icon" viewBox="0 0 16 16" aria-hidden="true"><circle cx="8" cy="8" r="7" fill="#da1e28"/>'
             '<path d="m5.5 5.5 5 5m0-5-5 5" stroke="#fff" stroke-width="1.6"/></svg>',
    "neutral": '<svg class="cmdb-status__icon" viewBox="0 0 16 16" aria-hidden="true"><circle cx="8" cy="8" r="6.3" fill="none" '
               'stroke="#525252" stroke-width="1.4"/><path d="M4.8 8h6.4" stroke="#525252" stroke-width="1.4"/></svg>',
    "warning": '<svg class="cmdb-status__icon" viewBox="0 0 16 16" aria-hidden="true"><path d="M8 1.5 15 14.5H1z" fill="#f1c21b"/>'
               '<path d="M8 6v4.2M8 11.6v1.2" stroke="#161616" stroke-width="1.4"/></svg>',
}

# Open-AudIT device status -> (indicator, Japanese label, tag colour for page headers)
STATUS = {
    "production": ("success", "稼働中", "green"),
    "maintenance": ("neutral", "保守中", "gray"),
    "retired": ("neutral", "廃止", "gray"),
    "unallocated": ("neutral", "未割当", "gray"),
    "deleted": ("error", "削除済み", "red"),
    "lost": ("error", "未検出", "red"),
}

# Open-AudIT environment value -> (tag colour, label). Only production is blue.
ENVIRONMENT = {
    "production": ("blue", "本番"),
    "pre-prod": ("gray", "本番前"),
    "test": ("gray", "テスト"),
    "dev": ("gray", "開発"),
    "uat": ("gray", "UAT"),
    "dr": ("gray", "DR"),
    "eval": ("gray", "評価"),
    "train": ("gray", "トレーニング"),
    "rnd": ("gray", "研究開発"),
}


def icon(kind: str) -> Markup:
    return Markup(_ICONS[kind])


def status_indicator(value) -> Markup:
    value = (value or "").strip()
    if not value:
        return Markup('<span class="cmdb-muted">—</span>')
    kind, label, _ = STATUS.get(value, ("neutral", value, "gray"))
    return Markup(f'<span class="cmdb-status">{_ICONS[kind]}{escape(label)}</span>')


def status_tag(value) -> Markup:
    value = (value or "").strip()
    if not value:
        return Markup("")
    _, label, color = STATUS.get(value, ("neutral", value, "gray"))
    return tag(color, label)


def environment_tag(value) -> Markup:
    value = (value or "").strip()
    if not value:
        return Markup("")
    color, label = ENVIRONMENT.get(value, ("gray", value))
    return tag(color, label)


def tag(color: str, text) -> Markup:
    """A Carbon tag (read-only): <cds-tag> from @carbon/web-components (design system "CMDB Console": Tag)."""
    if not text:
        return Markup("")
    return Markup(f'<cds-tag type="{escape(color)}">{escape(text)}</cds-tag>')
