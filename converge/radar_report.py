"""Format RepoRadar refresh leads for markdown reports. Stdlib only; no network."""
from __future__ import annotations

import datetime
import re

CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
MAX_NOTE = 240
MAX_LIMIT = 320


class RadarLead:
    """One deduped candidate or evidence line in a refresh report."""

    __slots__ = ("source_id", "provider", "retrieved", "limitation", "note", "status")

    def __init__(
        self,
        source_id: str,
        provider: str,
        retrieved: str,
        limitation: str,
        note: str = "",
        status: str = "ok",
    ):
        self.source_id = source_id
        self.provider = provider
        self.retrieved = retrieved
        self.limitation = limitation
        self.note = note
        self.status = status


def today_iso() -> str:
    return datetime.date.today().isoformat()


def sanitize_text(text: str, limit: int) -> str:
    if not text or not isinstance(text, str):
        return ""
    t = CONTROL.sub(" ", text)
    t = re.sub(r"[`\r\n]+", " ", t).strip()
    if len(t) > limit:
        t = t[: limit - 1] + "\u2026"
    return t


def normalize_source_id(raw: str) -> str:
    """Stable id: lower owner/repo or normalized URL token."""
    if not raw:
        return ""
    s = str(raw).strip()
    if s.lower().startswith("http://") or s.lower().startswith("https://"):
        return sanitize_text(s, 200)
    return s.lower()


def lead_registry() -> dict[str, RadarLead]:
    return {}


def register_lead(registry: dict[str, RadarLead], lead: RadarLead) -> RadarLead | None:
    """Insert lead; return None if source_id already present (duplicate across providers)."""
    sid = normalize_source_id(lead.source_id)
    if not sid:
        return None
    lead.source_id = sid
    if sid in registry:
        dup = RadarLead(
            source_id=sid,
            provider=lead.provider,
            retrieved=lead.retrieved,
            limitation=lead.limitation,
            note=sanitize_text("duplicate of earlier provider entry: %s" % registry[sid].provider, MAX_NOTE),
            status="duplicate",
        )
        return dup
    lead.note = sanitize_text(lead.note, MAX_NOTE)
    lead.limitation = sanitize_text(lead.limitation, MAX_LIMIT)
    registry[sid] = lead
    return lead


def format_lead_line(lead: RadarLead) -> str:
    sid = sanitize_text(lead.source_id.replace("`", ""), 200)
    lim = lead.limitation or "metadata only; no clone or execute"
    head = "- `%s` | retrieved %s | source %s" % (sid, lead.retrieved, sanitize_text(lead.provider, 80))
    if lead.status == "unavailable":
        head += " | UNAVAILABLE"
    elif lead.status == "provider-error":
        head += " | PROVIDER_ERROR"
    elif lead.status == "duplicate":
        head += " | DUPLICATE"
    parts = [head, "  limitation: %s" % lim]
    if lead.note:
        parts.append("  note: %s" % lead.note)
    return "\n".join(parts)


def format_provider_error(provider: str, detail: str, retrieved: str | None = None) -> str:
    d = sanitize_text(detail, MAX_NOTE)
    return "- PROVIDER_ERROR | source %s | retrieved %s | limitation: evidence not fetched | note: %s" % (
        sanitize_text(provider, 80),
        retrieved or today_iso(),
        d or "request failed",
    )


def format_unavailable(source_id: str, provider: str, reason: str, retrieved: str | None = None) -> str:
    return format_lead_line(
        RadarLead(
            source_id=source_id,
            provider=provider,
            retrieved=retrieved or today_iso(),
            limitation=sanitize_text(reason, MAX_LIMIT),
            status="unavailable",
        )
    )


def section_lead_lines(registry: dict[str, RadarLead], only_new: bool = True) -> list[str]:
    rows = []
    for lead in registry.values():
        if only_new and lead.status == "duplicate":
            continue
        rows.append(format_lead_line(lead))
    return sorted(rows)