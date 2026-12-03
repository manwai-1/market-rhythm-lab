"""Load ``config/events.json``. New studies are data, not code."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from scanner.constants import RESERVED_EVENT_IDS
from scanner.errors import ScannerError


@dataclass(frozen=True)
class Occurrence:
    anchor_date: date
    window_start: date
    window_end: date
    holiday_dates: tuple[date, ...]
    half_day_eve: date | None
    source_url: str | None
    kind: str | None
    note: str | None


@dataclass(frozen=True)
class EventSeries:
    event_id: str
    label_zh: str
    label_en: str
    anchor_alignment: str
    coverage_note: str
    source_url: str | None
    source_urls: tuple[str, ...]
    occurrences: tuple[Occurrence, ...]


def _parse_date(value: object, *, context: str) -> date:
    if not isinstance(value, str):
        raise ScannerError(f"{context} must be a YYYY-MM-DD string")
    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise ScannerError(f"{context} is not a calendar date: {value}") from exc


def _occurrence(raw: object, *, context: str) -> Occurrence:
    if isinstance(raw, str):
        anchor = _parse_date(raw, context=context)
        return Occurrence(
            anchor_date=anchor,
            window_start=anchor,
            window_end=anchor,
            holiday_dates=(anchor,),
            half_day_eve=None,
            source_url=None,
            kind=None,
            note=None,
        )
    if not isinstance(raw, dict):
        raise ScannerError(f"{context} must be a date string or an object")
    anchor = _parse_date(raw.get("anchor_date"), context=f"{context}.anchor_date")
    window_start = _parse_date(
        raw.get("window_start", anchor.isoformat()),
        context=f"{context}.window_start",
    )
    window_end = _parse_date(
        raw.get("window_end", anchor.isoformat()),
        context=f"{context}.window_end",
    )
    if window_end < window_start:
        raise ScannerError(f"{context} window_end is before window_start")
    if not (window_start <= anchor <= window_end):
        raise ScannerError(f"{context} anchor_date falls outside its window")
    holidays_raw = raw.get("holiday_dates", [anchor.isoformat()])
    if not isinstance(holidays_raw, list) or not holidays_raw:
        raise ScannerError(f"{context}.holiday_dates must be a non-empty list")
    holidays = tuple(
        _parse_date(item, context=f"{context}.holiday_dates") for item in holidays_raw
    )
    eve_raw = raw.get("half_day_eve")
    eve = None if eve_raw in (None, "") else _parse_date(eve_raw, context=f"{context}.half_day_eve")
    source_url = raw.get("source_url")
    if source_url is not None and not isinstance(source_url, str):
        raise ScannerError(f"{context}.source_url must be a string")
    kind = raw.get("kind")
    note = raw.get("note")
    if kind is not None and not isinstance(kind, str):
        raise ScannerError(f"{context}.kind must be a string")
    if note is not None and not isinstance(note, str):
        raise ScannerError(f"{context}.note must be a string")
    return Occurrence(
        anchor_date=anchor,
        window_start=window_start,
        window_end=window_end,
        holiday_dates=holidays,
        half_day_eve=eve,
        source_url=source_url,
        kind=kind,
        note=note,
    )


def load_events(path: Path) -> list[EventSeries]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ScannerError(f"events file not found: {path}") from exc
    except json.JSONDecodeError as exc:
        raise ScannerError(f"events file is not valid JSON: {path}: {exc}") from exc
    if not isinstance(payload, dict) or not isinstance(payload.get("events"), list):
        raise ScannerError("events file must be an object with an events array")
    series: list[EventSeries] = []
    seen_ids: set[str] = set()
    for index, raw in enumerate(payload["events"]):
        context = f"events[{index}]"
        if not isinstance(raw, dict):
            raise ScannerError(f"{context} must be an object")
        event_id = raw.get("event_id")
        if not isinstance(event_id, str) or not event_id.replace("_", "").isalnum():
            raise ScannerError(f"{context}.event_id must be a lowercase slug")
        if event_id != event_id.lower():
            raise ScannerError(f"{context}.event_id must be lowercase")
        if event_id in RESERVED_EVENT_IDS:
            raise ScannerError(
                f"{event_id} is computed by the calendar engine and cannot be redefined in events.json"
            )
        if event_id in seen_ids:
            raise ScannerError(f"duplicate event_id {event_id}")
        seen_ids.add(event_id)
        label_zh = raw.get("label_zh") or event_id
        label_en = raw.get("label_en") or event_id
        if not isinstance(label_zh, str) or not isinstance(label_en, str):
            raise ScannerError(f"{context} labels must be strings")
        alignment = raw.get("anchor_alignment", "session_on_or_after")
        if alignment != "session_on_or_after":
            raise ScannerError(
                f"{context}.anchor_alignment must be session_on_or_after in this version"
            )
        coverage_note = raw.get("coverage_note") or ""
        if not isinstance(coverage_note, str):
            raise ScannerError(f"{context}.coverage_note must be a string")
        source_url = raw.get("source_url")
        if source_url is not None and not isinstance(source_url, str):
            raise ScannerError(f"{context}.source_url must be a string")
        source_urls_raw = raw.get("source_urls", [])
        if not isinstance(source_urls_raw, list) or not all(
            isinstance(item, str) for item in source_urls_raw
        ):
            raise ScannerError(f"{context}.source_urls must be a list of strings")
        occurrences_raw = raw.get("occurrences")
        if not isinstance(occurrences_raw, list) or not occurrences_raw:
            raise ScannerError(f"{context}.occurrences must be a non-empty list")
        occurrences = tuple(
            _occurrence(item, context=f"{context}.occurrences[{item_index}]")
            for item_index, item in enumerate(occurrences_raw)
        )
        anchors = [item.anchor_date for item in occurrences]
        if len(anchors) != len(set(anchors)):
            raise ScannerError(f"{event_id} has a duplicate anchor_date")
        if anchors != sorted(anchors):
            raise ScannerError(f"{event_id} occurrences must be sorted by anchor_date")
        series.append(
            EventSeries(
                event_id=event_id,
                label_zh=label_zh,
                label_en=label_en,
                anchor_alignment=alignment,
                coverage_note=coverage_note,
                source_url=source_url,
                source_urls=tuple(source_urls_raw),
                occurrences=occurrences,
            )
        )
    return series
