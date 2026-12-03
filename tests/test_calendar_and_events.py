"""Calendar rules and the official event file."""

import json
from datetime import date
from pathlib import Path

import pytest

from scanner.calendars import (
    buyback_spans,
    hk_expiry_anchors,
    pretax_spans,
    span_covering,
    tax_loss_spans,
    third_friday,
    us_opex_anchors,
    xhkg_sessions,
    xnys_sessions,
)
from scanner.errors import ScannerError
from scanner.events_config import load_events

ROOT = Path(__file__).resolve().parents[1]
EVENTS = ROOT / "config" / "events.json"


def test_march_2008_opex_moves_off_good_friday_and_is_quad_witching():
    assert third_friday(2008, 3) == date(2008, 3, 21)
    assert date(2008, 3, 21) not in set(xnys_sessions())
    anchor = next(
        item
        for item in us_opex_anchors()
        if item["year"] == 2008 and item["month"] == 3
    )
    assert anchor["nominal_date"] == date(2008, 3, 21)
    assert anchor["anchor_date"] == date(2008, 3, 20)
    assert anchor["is_quad_witching"] is True


def test_quad_witching_is_only_the_four_expiry_months():
    anchors = [item for item in us_opex_anchors() if item["year"] == 2016]
    assert [item["month"] for item in anchors if item["is_quad_witching"]] == [3, 6, 9, 12]
    january = next(item for item in anchors if item["month"] == 1)
    assert january["is_quad_witching"] is False
    assert january["anchor_date"] == date(2016, 1, 15)


def test_hk_expiry_is_the_second_to_last_hkex_session_not_a_us_session():
    hk = xhkg_sessions()
    us = xnys_sessions()
    anchors = [item for item in hk_expiry_anchors() if item["year"] == 2016]
    differed = False
    for item in anchors:
        month_days = [day for day in hk if day.year == 2016 and day.month == item["month"]]
        us_days = [day for day in us if day.year == 2016 and day.month == item["month"]]
        assert item["anchor_date"] == month_days[-2]
        assert item["anchor_date"] != month_days[-1]
        if item["anchor_date"] != us_days[-2]:
            differed = True
    assert differed


def test_buyback_blackout_is_inclusive_and_crosses_the_year():
    spans = buyback_spans(2015, 2015)
    assert (date(2015, 3, 16), date(2015, 4, 15)) in spans
    assert (date(2015, 12, 16), date(2016, 1, 15)) in spans
    spring = (date(2016, 3, 16), date(2016, 4, 15))
    assert span_covering([spring], date(2016, 3, 16)) == spring
    assert span_covering([spring], date(2016, 4, 15)) == spring
    assert span_covering([spring], date(2016, 3, 15)) is None
    assert span_covering([spring], date(2016, 4, 16)) is None
    assert span_covering(pretax_spans(2016, 2016), date(2016, 4, 1)) is not None
    assert span_covering(pretax_spans(2016, 2016), date(2016, 4, 16)) is None
    assert span_covering(tax_loss_spans(2016, 2016), date(2016, 12, 15)) is not None
    assert span_covering(tax_loss_spans(2016, 2016), date(2016, 12, 14)) is None


def test_events_file_cites_fed_and_hkex_and_does_not_invent_known_exclusions():
    events = {item.event_id: item for item in load_events(EVENTS)}
    fomc = events["fomc"]
    lunar = events["lunar_new_year"]
    fomc_dates = [item.anchor_date.isoformat() for item in fomc.occurrences]
    assert len(fomc_dates) == 185
    assert fomc_dates == sorted(set(fomc_dates))
    for required in ("2006-01-31", "2007-06-28", "2008-01-22", "2020-03-03", "2020-03-15", "2026-12-09", "2027-11-17"):
        assert required in fomc_dates
    for excluded in ("2007-06-18", "2020-03-17", "2020-08-27", "2025-08-22"):
        assert excluded not in fomc_dates
    june_2007 = next(item for item in fomc.occurrences if item.anchor_date == date(2007, 6, 28))
    assert june_2007.source_url.endswith("/20070618a.htm")
    assert "federalreserve.gov" in fomc.source_url
    assert all("federalreserve.gov" in item.source_url for item in fomc.occurrences)

    assert [item.anchor_date.year for item in lunar.occurrences] == list(range(2006, 2028))
    assert "hkex.com.hk" in lunar.source_url
    by_year = {item.anchor_date.year: item for item in lunar.occurrences}
    assert by_year[2026].window_start == date(2026, 2, 17)
    assert by_year[2026].window_end == date(2026, 2, 19)
    assert by_year[2026].half_day_eve == date(2026, 2, 16)
    assert by_year[2027].window_start == date(2027, 2, 8)
    assert by_year[2027].window_end == date(2027, 2, 9)
    assert by_year[2014].window_start == date(2014, 1, 31)
    assert by_year[2014].window_end == date(2014, 2, 3)
    assert all("hkex.com.hk" in (item.source_url or "") for item in lunar.occurrences)
    sessions = set(xhkg_sessions())
    for item in lunar.occurrences:
        for holiday in item.holiday_dates:
            if holiday.weekday() < 5:
                assert holiday not in sessions, holiday
        if item.half_day_eve and item.half_day_eve.weekday() < 5:
            assert item.half_day_eve in sessions


def test_a_new_event_is_only_a_json_edit(tmp_path: Path):
    payload = json.loads(EVENTS.read_text(encoding="utf-8"))
    payload["events"].append(
        {
            "event_id": "msci_rebalance",
            "label_zh": "MSCI再平衡",
            "label_en": "MSCI rebalance",
            "coverage_note": "Fixture event added without a code change.",
            "occurrences": ["2016-02-10", "2016-05-12"],
        }
    )
    path = tmp_path / "events.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    loaded = load_events(path)
    added = loaded[-1]
    assert added.event_id == "msci_rebalance"
    assert [item.anchor_date.isoformat() for item in added.occurrences] == ["2016-02-10", "2016-05-12"]


def test_reserved_and_duplicate_events_fail(tmp_path: Path):
    payload = json.loads(EVENTS.read_text(encoding="utf-8"))
    payload["events"].append(
        {"event_id": "us_opex", "label_zh": "重複", "occurrences": ["2016-01-15"]}
    )
    path = tmp_path / "events.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(ScannerError, match="cannot be redefined"):
        load_events(path)
