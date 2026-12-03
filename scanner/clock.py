"""Horizon and last-closed US session for a timezone-aware instant."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from scanner.calendars import previous_session_on_or_before, xnys_sessions
from scanner.errors import ScannerError

HKT = ZoneInfo("Asia/Hong_Kong")
ET = ZoneInfo("America/New_York")


def parse_as_of(value: str) -> datetime:
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError as exc:
        raise ScannerError(f"as-of timestamp is not ISO-8601: {value}") from exc
    if parsed.tzinfo is None:
        raise ScannerError("as-of timestamp must include a timezone offset")
    return parsed.astimezone(timezone.utc)


def stamp(moment: datetime) -> str:
    return moment.astimezone(timezone.utc).replace(microsecond=0).strftime("%Y-%m-%dT%H:%M:%SZ")


def resolve_clock(moment: datetime) -> dict:
    """Lock the radar clock.

    ``horizon_start`` is the Hong Kong calendar date at ``moment`` (the
    scheduled 22:00 UTC run is 06:00 HKT the next calendar day).
    ``as_of_session`` is the last NYSE session that has closed. A regular
    session is treated as closed at 16:00 America/New_York.
    """
    if moment.tzinfo is None:
        raise ScannerError("clock instant must be timezone-aware")
    moment = moment.astimezone(timezone.utc)
    horizon_start = moment.astimezone(HKT).date()
    eastern = moment.astimezone(ET)
    candidate = eastern.date() if eastern.hour >= 16 else eastern.date() - timedelta(days=1)
    as_of = previous_session_on_or_before(xnys_sessions(), candidate)
    if as_of is None:
        raise ScannerError("no NYSE session on or before the as-of instant")
    return {
        "generated_at": moment,
        "generated_at_text": stamp(moment),
        "horizon_start": horizon_start,
        "horizon_end": horizon_start + timedelta(days=14),
        "as_of_session": as_of,
    }
