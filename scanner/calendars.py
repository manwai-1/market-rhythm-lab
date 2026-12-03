"""Exchange sessions and the algorithmic Layer-1 calendar.

US sessions are NYSE (``XNYS``). Hong Kong sessions are HKEX (``XHKG``).
Both come from ``exchange_calendars``, which ships its holiday tables in the
package so CI does not fetch them. Lunar New Year event anchors are not taken
from this library; those dates are the official HKEX windows in
``config/events.json``. This module is still checked against those windows.
"""

from __future__ import annotations

import bisect
from datetime import date, timedelta
from functools import lru_cache

import exchange_calendars as ec

from scanner.constants import CALENDAR_END, QUAD_MONTHS, WARMUP_START


def _sessions(calendar_name: str) -> list[date]:
    calendar = ec.get_calendar(
        calendar_name,
        start=WARMUP_START.isoformat(),
        end=CALENDAR_END.isoformat(),
    )
    days = [session.date() for session in calendar.sessions]
    if days != sorted(set(days)):
        raise RuntimeError(f"{calendar_name} sessions are not unique and sorted")
    return days


@lru_cache(maxsize=1)
def xnys_sessions() -> list[date]:
    return _sessions("XNYS")


@lru_cache(maxsize=1)
def xhkg_sessions() -> list[date]:
    return _sessions("XHKG")


def sessions_for_ticker(ticker: str) -> list[date]:
    if ticker == "^HSI":
        return xhkg_sessions()
    return xnys_sessions()


def align_on_or_after(sessions: list[date], anchor: date) -> int | None:
    """Index of the session on ``anchor`` or the next session after it."""
    index = bisect.bisect_left(sessions, anchor)
    if index >= len(sessions):
        return None
    return index


def previous_session_on_or_before(sessions: list[date], day: date) -> date | None:
    index = bisect.bisect_right(sessions, day) - 1
    if index < 0:
        return None
    return sessions[index]


def third_friday(year: int, month: int) -> date:
    first = date(year, month, 1)
    # Monday is 0. Friday is 4.
    offset = (4 - first.weekday()) % 7
    return date(year, month, 1 + offset + 14)


def us_opex_anchors(start_year: int = 2006, end_year: int = 2027) -> list[dict]:
    """Third Friday of each month, rolled to the previous NYSE session if shut.

    Quad Witching is the March, June, September, and December subset. It is
    flagged here and never inferred later by copying the full OPEX curve.
    """
    sessions = xnys_sessions()
    session_set = set(sessions)
    anchors = []
    for year in range(start_year, end_year + 1):
        for month in range(1, 13):
            friday = third_friday(year, month)
            expiry = friday
            if expiry not in session_set:
                expiry = previous_session_on_or_before(sessions, friday - timedelta(days=1))
                if expiry is None or expiry.month != month:
                    continue
            anchors.append(
                {
                    "anchor_date": expiry,
                    "nominal_date": friday,
                    "is_quad_witching": month in QUAD_MONTHS,
                    "year": year,
                    "month": month,
                }
            )
    return anchors


def hk_expiry_anchors(start_year: int = 2006, end_year: int = 2027) -> list[dict]:
    """Second-to-last HKEX session of each month (Hang Seng futures expiry)."""
    by_month: dict[tuple[int, int], list[date]] = {}
    for day in xhkg_sessions():
        if start_year <= day.year <= end_year:
            by_month.setdefault((day.year, day.month), []).append(day)
    anchors = []
    for (year, month), days in sorted(by_month.items()):
        if len(days) < 2:
            continue
        anchors.append(
            {
                "anchor_date": days[-2],
                "year": year,
                "month": month,
            }
        )
    return anchors


def month_sessions(sessions: list[date], year: int, month: int) -> list[date]:
    return [day for day in sessions if day.year == year and day.month == month]


def buyback_spans(start_year: int = 2005, end_year: int = 2027) -> list[tuple[date, date]]:
    """US corporate buyback blackout, coordinator default, inclusive.

    16 Mar/Jun/Sep/Dec through 15 Apr/Jul/Oct/Jan.
    """
    spans = []
    for year in range(start_year, end_year + 1):
        spans.append((date(year, 3, 16), date(year, 4, 15)))
        spans.append((date(year, 6, 16), date(year, 7, 15)))
        spans.append((date(year, 9, 16), date(year, 10, 15)))
        spans.append((date(year, 12, 16), date(year + 1, 1, 15)))
    return spans


def pretax_spans(start_year: int = 2006, end_year: int = 2027) -> list[tuple[date, date]]:
    return [(date(year, 4, 1), date(year, 4, 15)) for year in range(start_year, end_year + 1)]


def tax_loss_spans(start_year: int = 2006, end_year: int = 2027) -> list[tuple[date, date]]:
    return [(date(year, 12, 15), date(year, 12, 31)) for year in range(start_year, end_year + 1)]


def span_covering(spans: list[tuple[date, date]], day: date) -> tuple[date, date] | None:
    for start, end in spans:
        if start <= day <= end:
            return start, end
    return None


def iter_days(start: date, end: date) -> list[date]:
    days = []
    cursor = start
    while cursor <= end:
        days.append(cursor)
        cursor += timedelta(days=1)
    return days
