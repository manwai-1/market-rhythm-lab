"""End-to-end scanner behavior on isolated prices. No live yfinance."""

import sys
from datetime import date, datetime, timezone
from pathlib import Path

import pytest

from scanner.calendars import sessions_for_ticker
from scanner.clock import resolve_clock
from scanner.compute import build_documents
from scanner.constants import ASSETS
from scanner.errors import ScannerError
from scanner.events_config import load_events
from scanner.prices import fetch_closes
from scanner.serialize import scrub
from scanner.validate import validate_payloads

ROOT = Path(__file__).resolve().parents[1]


def _prices(start: str, end: str) -> dict:
    book = {}
    for ticker in ASSETS:
        days = [
            day
            for day in sessions_for_ticker(ticker)
            if start <= day.isoformat() <= end
        ]
        book[ticker] = [(day, 100.0 + index) for index, day in enumerate(days)]
    return book


def _events():
    return load_events(ROOT / "config" / "events.json")


def test_scheduled_clock_is_hong_kong_morning_after_the_us_close():
    moment = datetime(2016, 6, 15, 22, 0, tzinfo=timezone.utc)
    clock = resolve_clock(moment)
    assert clock["generated_at_text"] == "2016-06-15T22:00:00Z"
    assert clock["horizon_start"] == date(2016, 6, 16)
    assert clock["horizon_end"] == date(2016, 6, 30)
    assert clock["as_of_session"] == date(2016, 6, 15)


def test_fixture_scan_shapes_quad_subset_and_failure_guards():
    moment = datetime(2016, 6, 15, 22, 0, tzinfo=timezone.utc)
    assert "yfinance" not in sys.modules
    report, upcoming = build_documents(_prices("2014-11-01", "2016-06-30"), _events(), moment)
    validate_payloads(scrub(report), scrub(upcoming))
    assert "yfinance" not in sys.modules

    assert report["returns_unit"] == "decimal_ratio"
    assert report["heatmap_fill"] == "full_sample_mean_return"
    assert report["default_asset"] == "SPY"
    assert report["radar_scope"] == "cross_asset"
    assert upcoming["horizon_dates"][0] == "2016-06-16"
    assert upcoming["horizon_dates"][-1] == "2016-06-30"
    assert len(upcoming["horizon_dates"]) == 15
    assert upcoming["windows"]
    assert len({card["id"] for card in upcoming["windows"]}) == len(upcoming["windows"])

    monday = report["seasonality"]["SPY"]["day_of_week"][0]
    assert monday["dow"] == "monday"
    assert monday["mean_return"] is not None
    assert monday["mean_return"] < 0.2
    assert report["seasonality"]["SPY"]["trading_day_of_month"][20]["td"] == 21
    assert report["seasonality"]["SPY"]["month"][0]["month"] == 1

    opex = report["event_studies"]["SPY"]["us_opex"]
    assert opex["sample_count_quad_witching_full"] < opex["sample_count_full"]
    assert opex["points_quad_witching_full"] != opex["points_full"]
    assert "points_quad_witching_full" not in report["event_studies"]["SPY"]["fomc"]
    assert "points_quad_witching_full" not in report["event_studies"]["SPY"]["lunar_new_year"]
    assert [point["offset"] for point in opex["points_full"]] == list(range(-5, 6))

    coverage = {row["event_id"]: row for row in report["methodology"]["event_coverage"]}
    assert "federalreserve.gov" in coverage["fomc"]["source_url"]
    assert "hkex.com.hk" in coverage["lunar_new_year"]["source_url"]
    assert coverage["fomc"]["event_count"] == 185
    assert coverage["lunar_new_year"]["event_count"] == 22


def test_missing_quad_subset_is_not_copied_from_the_full_opex_curve():
    # January 2016 expiry is inside this tape. March 2016 quad witching is not.
    moment = datetime(2016, 2, 12, 22, 0, tzinfo=timezone.utc)
    report, _upcoming = build_documents(_prices("2016-01-04", "2016-02-12"), _events(), moment)
    opex = report["event_studies"]["SPY"]["us_opex"]
    assert opex["sample_count_full"] > 0
    assert opex["sample_count_quad_witching_full"] == 0
    assert opex["points_full"][0]["cumulative_return"] is not None
    assert all(point["cumulative_return"] is None for point in opex["points_quad_witching_full"])


def test_buyback_and_quad_cards_follow_the_horizon():
    moment = datetime(2016, 3, 15, 22, 0, tzinfo=timezone.utc)
    _report, upcoming = build_documents(_prices("2015-11-01", "2016-03-31"), _events(), moment)
    spy = [
        card
        for card in upcoming["windows"]
        if card["asset"] == "SPY" and card["date"] == "2016-03-18"
    ]
    kinds = {card["window_type"]: card for card in spy}
    assert kinds["us_opex"]["is_quad_witching"] is True
    assert kinds["quad_witching"]["is_quad_witching"] is True
    assert "us_opex_post" not in kinds
    post = [
        card
        for card in upcoming["windows"]
        if card["asset"] == "SPY" and card["window_type"] == "us_opex_post"
    ]
    assert post
    assert all(card["is_quad_witching"] is False for card in post)
    blackout = next(
        card
        for card in upcoming["windows"]
        if card["asset"] == "SPY"
        and card["window_type"] == "us_buyback_blackout"
        and card["date"] == "2016-03-16"
    )
    assert blackout["span_start"] == "2016-03-16"
    assert blackout["end_date"] == "2016-04-15"
    assert blackout["countdown_days"] == 0
    assert "2016-03-15" not in {card["date"] for card in upcoming["windows"]}


def test_new_event_appears_without_a_code_change(tmp_path: Path):
    import json

    payload = json.loads((ROOT / "config" / "events.json").read_text(encoding="utf-8"))
    payload["events"].append(
        {
            "event_id": "msci_rebalance",
            "label_zh": "MSCI再平衡",
            "coverage_note": "Fixture only.",
            "source_url": "https://example.com/msci",
            "occurrences": ["2016-02-10"],
        }
    )
    path = tmp_path / "events.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    moment = datetime(2016, 6, 15, 22, 0, tzinfo=timezone.utc)
    report, upcoming = build_documents(
        _prices("2015-11-01", "2016-06-30"),
        load_events(path),
        moment,
    )
    study = report["event_studies"]["SPY"]["msci_rebalance"]
    assert study["anchor_count"] == 1
    assert study["sample_count_full"] == 1
    assert "points_quad_witching_full" not in study
    assert any(card["window_type"] == "msci_rebalance" for card in upcoming["windows"]) is False
    # 10 February 2016 is outside the June horizon, so the radar stays quiet.


def test_network_download_is_refused_unless_push_enables_it():
    with pytest.raises(ScannerError, match="Refusing to call yfinance"):
        fetch_closes(date(2016, 6, 15), allow_network=False)
    assert "yfinance" not in sys.modules


def test_public_data_matches_the_schema_when_present():
    """Live --push overwrites these files. The schema, not a frozen fixture, is the contract."""
    data = ROOT / "public" / "data"
    report_path = data / "rhythm_report.json"
    upcoming_path = data / "upcoming_14d.json"
    if not report_path.exists() or not upcoming_path.exists():
        pytest.fail("public/data JSON is missing; commit scanner output before opening the PR")
    from scanner.validate import validate_directory

    validate_directory(data)
