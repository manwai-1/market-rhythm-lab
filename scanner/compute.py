"""Turn adjusted closes and event anchors into the two static JSON documents."""

from __future__ import annotations

from datetime import date, timedelta

from scanner.calendars import (
    align_on_or_after,
    buyback_spans,
    hk_expiry_anchors,
    iter_days,
    pretax_spans,
    sessions_for_ticker,
    span_covering,
    tax_loss_spans,
    us_opex_anchors,
    xnys_sessions,
)
from scanner.errors import ScannerError
from scanner.clock import resolve_clock
from scanner.constants import (
    ASSET_LABEL_ZH,
    ASSETS,
    CURVE_OFFSETS,
    DEFAULT_ASSET,
    DOW_KEYS,
    DOW_LABEL_ZH,
    FOMC_CALENDAR_URL,
    FOMC_HISTORICAL_URL,
    GENERATED_AT_TIMEZONE,
    HEATMAP_FILL,
    HKEX_CALENDAR_URL,
    NYSE_HOURS_URL,
    RADAR_SCOPE,
    RETURNS_UNIT,
    SAMPLE_END,
    SAMPLE_START,
    SCHEMA_VERSION,
    WARMUP_START,
    WINDOW_LABEL_ZH,
)
from scanner.events_config import EventSeries
from scanner.stats import cell_from_observations, in_sample, presentation

QUARTER_MONTHS = (3, 6, 9, 12)
PriceBook = dict[str, list[tuple[date, float]]]


def _index(series: list[tuple[date, float]]) -> dict[date, float]:
    return {day: close for day, close in series}


def _daily_returns(series: list[tuple[date, float]]) -> dict[date, float]:
    returns: dict[date, float] = {}
    for index in range(1, len(series)):
        previous_day, previous_close = series[index - 1]
        day, close = series[index]
        del previous_day
        returns[day] = close / previous_close - 1.0
    return returns


def _close_on(closes: dict[date, float], day: date) -> float | None:
    return closes.get(day)


def _dated(observations: list[tuple[date, float]]) -> dict:
    return cell_from_observations(observations)


def _require(closes: dict[date, float], day: date | None) -> bool:
    return day is not None and day in closes


def _window_return(
    closes: dict[date, float],
    calendar: list[date],
    start_index: int,
    end_index: int,
) -> tuple[date, float] | None:
    """Close-to-close from the session before ``start_index`` through ``end_index``."""
    if start_index < 1 or end_index >= len(calendar) or end_index < start_index:
        return None
    previous = calendar[start_index - 1]
    end = calendar[end_index]
    if not _require(closes, previous) or not _require(closes, end):
        return None
    realized = end
    if not in_sample(realized):
        return None
    return realized, closes[end] / closes[previous] - 1.0


def _curve_paths(
    closes: dict[date, float],
    calendar: list[date],
    anchors: list[date],
    *,
    same_month: bool,
) -> list[dict]:
    paths = []
    for anchor in anchors:
        if anchor.year < 2006 or anchor.year > 2026:
            continue
        index = align_on_or_after(calendar, anchor)
        if index is None:
            continue
        aligned = calendar[index]
        if same_month and aligned.month != anchor.month:
            continue
        if index - 6 < 0 or index + 5 >= len(calendar):
            continue
        needed = [calendar[index + offset] for offset in range(-6, 6)]
        if any(day not in closes for day in needed):
            continue
        base = closes[calendar[index - 6]]
        points = [
            closes[calendar[index + offset]] / base - 1.0 for offset in CURVE_OFFSETS
        ]
        paths.append({"anchor": anchor, "points": points})
    return paths


def _average_curve(paths: list[dict], predicate) -> tuple[list[dict], int]:
    chosen = [path for path in paths if predicate(path)]
    count = len(chosen)
    points = []
    for offset_index, offset in enumerate(CURVE_OFFSETS):
        if count == 0:
            cumulative = None
        else:
            cumulative = sum(path["points"][offset_index] for path in chosen) / count
        points.append({"offset": offset, "cumulative_return": cumulative, "n": count})
    return points, count


def _curve_block(paths: list[dict]) -> dict:
    full, full_count = _average_curve(paths, lambda path: True)
    first, first_count = _average_curve(paths, lambda path: path["anchor"].year <= 2015)
    second, second_count = _average_curve(paths, lambda path: path["anchor"].year >= 2016)
    return {
        "points_full": full,
        "points_first_half": first,
        "points_second_half": second,
        "sample_count_full": full_count,
        "sample_count_first_half": first_count,
        "sample_count_second_half": second_count,
    }


def _study(
    event_id: str,
    label_zh: str,
    paths: list[dict],
    *,
    coverage_note: str,
    source_url: str | None,
    source_urls: list[str],
    anchor_count: int,
    quad_paths: list[dict] | None = None,
) -> dict:
    block = _curve_block(paths)
    block.update(
        {
            "event_id": event_id,
            "label_zh": label_zh,
            "anchor_alignment": "session_on_or_after",
            "coverage_note": coverage_note,
            "source_url": source_url,
            "source_urls": source_urls,
            "anchor_count": anchor_count,
        }
    )
    if quad_paths is not None:
        quad = _curve_block(quad_paths)
        block["points_quad_witching_full"] = quad["points_full"]
        block["points_quad_witching_first_half"] = quad["points_first_half"]
        block["points_quad_witching_second_half"] = quad["points_second_half"]
        block["sample_count_quad_witching_full"] = quad["sample_count_full"]
        block["sample_count_quad_witching_first_half"] = quad["sample_count_first_half"]
        block["sample_count_quad_witching_second_half"] = quad["sample_count_second_half"]
    return block


def _event_hold_return(
    closes: dict[date, float],
    calendar: list[date],
    window_start: date,
    window_end: date,
    last_price: date,
) -> tuple[date, float] | None:
    """Hold from the last close before the window through the first close on or after the end."""
    if window_end > last_price:
        return None
    exit_index = align_on_or_after(calendar, window_end)
    if exit_index is None:
        return None
    entry_index = align_on_or_after(calendar, window_start)
    if entry_index is None or entry_index < 1:
        return None
    previous = calendar[entry_index - 1]
    if previous >= window_start:
        return None
    exit_day = calendar[exit_index]
    if exit_day not in closes or previous not in closes:
        return None
    if not in_sample(exit_day):
        return None
    return exit_day, closes[exit_day] / closes[previous] - 1.0


def _asset_bundle(
    ticker: str,
    series: list[tuple[date, float]],
    events: list[EventSeries],
    opex: list[dict],
    hk_expiry: list[dict],
    blackouts: list[tuple[date, date]],
    pretax: list[tuple[date, date]],
    tax_loss: list[tuple[date, date]],
) -> dict:
    calendar = sessions_for_ticker(ticker)
    closes = _index(series)
    last_price = series[-1][0]
    daily = _daily_returns(series)
    dow: dict[str, list] = {key: [] for key in DOW_KEYS}
    trading_days: dict[int, list] = {td: [] for td in range(1, 22)}
    months: dict[int, list] = {month: [] for month in range(1, 13)}
    turn: list[tuple[date, float]] = []
    quarter: list[tuple[date, float]] = []
    opex_into: list[tuple[date, float]] = []
    opex_post: list[tuple[date, float]] = []
    quad_into: list[tuple[date, float]] = []
    hk_holds: list[tuple[date, float]] = []
    pretax_obs: list[tuple[date, float]] = []
    tax_obs: list[tuple[date, float]] = []
    blackout_obs: list[tuple[date, float]] = []

    for day, value in daily.items():
        if not in_sample(day) or day.weekday() > 4:
            continue
        dow[DOW_KEYS[day.weekday()]].append((day, value))

    by_month: dict[tuple[int, int], list[date]] = {}
    for day in calendar:
        if 2005 <= day.year <= 2027:
            by_month.setdefault((day.year, day.month), []).append(day)

    for (year, month), days in by_month.items():
        for td, day in enumerate(days, start=1):
            if td > 21:
                break
            if day in daily and in_sample(day):
                trading_days[td].append((day, daily[day]))
        previous_key = (year - 1, 12) if month == 1 else (year, month - 1)
        previous_days = by_month.get(previous_key, [])
        if len(previous_days) >= 2 and len(days) >= 3:
            span = previous_days[-2:] + days[:3]
            previous = _prior_calendar_day(calendar, span[0])
            if (
                _require(closes, previous)
                and _require(closes, span[-1])
                and in_sample(span[-1])
                and span[-1] <= last_price
            ):
                turn.append((span[-1], closes[span[-1]] / closes[previous] - 1.0))
        if month in QUARTER_MONTHS and len(days) >= 5:
            tail = days[-5:]
            previous = _prior_calendar_day(calendar, tail[0])
            if (
                _require(closes, previous)
                and _require(closes, tail[-1])
                and in_sample(tail[-1])
                and tail[-1] <= last_price
            ):
                quarter.append((tail[-1], closes[tail[-1]] / closes[previous] - 1.0))
        current_last = days[-1] if days else None
        previous_month_days = previous_days
        if previous_month_days and current_last is not None and month >= 1:
            prev_last = previous_month_days[-1]
            if (
                _require(closes, prev_last)
                and _require(closes, current_last)
                and in_sample(current_last)
                and current_last <= last_price
                and year >= 2006
            ):
                months[month].append(
                    (current_last, closes[current_last] / closes[prev_last] - 1.0)
                )

    opex_anchor_dates = []
    quad_anchor_dates = []
    for anchor in opex:
        opex_anchor_dates.append(anchor["anchor_date"])
        if anchor["is_quad_witching"]:
            quad_anchor_dates.append(anchor["anchor_date"])
        index = align_on_or_after(calendar, anchor["anchor_date"])
        if index is None:
            continue
        into = _window_return(closes, calendar, index - 3, index)
        post = _window_return(closes, calendar, index + 1, index + 5)
        if into is not None and into[0] <= last_price:
            opex_into.append(into)
            if anchor["is_quad_witching"]:
                quad_into.append(into)
        if post is not None and post[0] <= last_price:
            opex_post.append(post)

    hk_anchor_dates = [anchor["anchor_date"] for anchor in hk_expiry]
    for anchor in hk_expiry:
        index = align_on_or_after(calendar, anchor["anchor_date"])
        if index is None:
            continue
        held = _window_return(closes, calendar, index - 3, index + 3)
        if held is not None and held[0] <= last_price:
            hk_holds.append(held)

    def _span_observations(spans: list[tuple[date, date]]) -> list[tuple[date, float]]:
        found = []
        for start, end in spans:
            observation = _event_hold_return(closes, calendar, start, end, last_price)
            if observation is not None:
                found.append(observation)
        return found

    pretax_obs = _span_observations(pretax)
    tax_obs = _span_observations(tax_loss)
    blackout_obs = _span_observations(blackouts)

    event_cells = {}
    event_studies = {}
    for event in events:
        observations = []
        for occurrence in event.occurrences:
            observation = _event_hold_return(
                closes,
                calendar,
                occurrence.window_start,
                occurrence.window_end,
                last_price,
            )
            if observation is not None:
                observations.append(observation)
        event_cells[event.event_id] = _dated(observations)
        paths = _curve_paths(
            closes,
            calendar,
            [occurrence.anchor_date for occurrence in event.occurrences],
            same_month=False,
        )
        event_studies[event.event_id] = _study(
            event.event_id,
            event.label_zh,
            paths,
            coverage_note=event.coverage_note,
            source_url=event.source_url,
            source_urls=list(event.source_urls),
            anchor_count=len(event.occurrences),
        )

    quarter_anchor_dates = []
    for year in range(2006, 2028):
        for month in QUARTER_MONTHS:
            days = by_month.get((year, month), [])
            if days:
                quarter_anchor_dates.append(days[-1])

    opex_paths = _curve_paths(closes, calendar, opex_anchor_dates, same_month=False)
    quad_paths = _curve_paths(closes, calendar, quad_anchor_dates, same_month=False)
    quarter_paths = _curve_paths(closes, calendar, quarter_anchor_dates, same_month=True)
    hk_paths = _curve_paths(closes, calendar, hk_anchor_dates, same_month=False)

    seasonality = {
        "month": [
            {"month": month, "bucket": f"month:{month}", **_dated(months[month])}
            for month in range(1, 13)
        ],
        "trading_day_of_month": [
            {"td": td, "bucket": f"td:{td}", **_dated(trading_days[td])}
            for td in range(1, 22)
        ],
        "day_of_week": [
            {
                "dow": key,
                "bucket": f"dow:{key}",
                **_dated(dow[key]),
            }
            for key in DOW_KEYS
        ],
        "turn_of_the_month": {"bucket": "turn_of_the_month", **_dated(turn)},
    }
    windows = {
        "quarter_end": {"bucket": "quarter_end", **_dated(quarter)},
        "us_opex": {"bucket": "us_opex", **_dated(opex_into)},
        "us_opex_post": {"bucket": "us_opex_post", **_dated(opex_post)},
        "quad_witching": {"bucket": "quad_witching", **_dated(quad_into)},
        "hk_futures_expiry": {"bucket": "hk_futures_expiry", **_dated(hk_holds)},
        "us_pre_tax": {"bucket": "us_pre_tax", **_dated(pretax_obs)},
        "us_tax_loss": {"bucket": "us_tax_loss", **_dated(tax_obs)},
        "us_buyback_blackout": {"bucket": "us_buyback_blackout", **_dated(blackout_obs)},
    }
    studies = {
        "fomc": event_studies["fomc"],
        "us_opex": _study(
            "us_opex",
            WINDOW_LABEL_ZH["us_opex"],
            opex_paths,
            coverage_note=(
                "Third Friday of each month. If that Friday is not an NYSE session, "
                "expiry is the previous NYSE session. Quad Witching is the March, June, "
                "September, and December subset and is stored separately."
            ),
            source_url=NYSE_HOURS_URL,
            source_urls=[NYSE_HOURS_URL],
            anchor_count=len(opex_anchor_dates),
            quad_paths=quad_paths,
        ),
        "hk_futures_expiry": _study(
            "hk_futures_expiry",
            WINDOW_LABEL_ZH["hk_futures_expiry"],
            hk_paths,
            coverage_note=(
                "Second-to-last HKEX session of each month, T-5 to T+5. "
                "The anchor uses the HKEX calendar, not the NYSE calendar."
            ),
            source_url=HKEX_CALENDAR_URL,
            source_urls=[HKEX_CALENDAR_URL],
            anchor_count=len(hk_anchor_dates),
        ),
        "quarter_end": _study(
            "quarter_end",
            WINDOW_LABEL_ZH["quarter_end"],
            quarter_paths,
            coverage_note="Last trading session of March, June, September, and December on that asset's exchange.",
            source_url=None,
            source_urls=[],
            anchor_count=len([day for day in quarter_anchor_dates if day.year <= 2027]),
        ),
        "lunar_new_year": event_studies["lunar_new_year"],
    }
    for event_id, study in event_studies.items():
        if event_id not in studies:
            studies[event_id] = study
    return {
        "seasonality": seasonality,
        "windows": windows,
        "event_cells": event_cells,
        "event_studies": studies,
        "calendar": calendar,
        "by_month": by_month,
        "last_price": last_price,
        "price_start": series[0][0],
        "price_end": last_price,
        "sessions": len(series),
    }


def _prior_calendar_day(calendar: list[date], day: date) -> date | None:
    index = align_on_or_after(calendar, day)
    if index is None or calendar[index] != day or index < 1:
        return None
    return calendar[index - 1]


def _lookup_cell(bundle: dict, window_type: str, bucket: str) -> dict:
    seasonality = bundle["seasonality"]
    if window_type == "day_of_week":
        key = bucket.split(":", 1)[1]
        for cell in seasonality["day_of_week"]:
            if cell["dow"] == key:
                return cell
    if window_type == "trading_day_of_month":
        td = int(bucket.split(":", 1)[1])
        for cell in seasonality["trading_day_of_month"]:
            if cell["td"] == td:
                return cell
    if window_type == "month_of_year":
        month = int(bucket.split(":", 1)[1])
        for cell in seasonality["month"]:
            if cell["month"] == month:
                return cell
    if window_type == "turn_of_the_month":
        return seasonality["turn_of_the_month"]
    if window_type in bundle["windows"]:
        return bundle["windows"][window_type]
    return bundle["event_cells"][window_type]


def _card(
    *,
    ticker: str,
    window_type: str,
    bucket: str,
    day: date,
    span_start: date,
    span_end: date,
    cell: dict,
    horizon_start: date,
    detail_zh: str,
    is_quad_witching: bool,
    label_zh: str | None = None,
) -> dict:
    shown = presentation(cell)
    return {
        "id": f"{ticker}|{window_type}|{bucket}|{day.isoformat()}",
        "date": day.isoformat(),
        "span_start": span_start.isoformat(),
        "end_date": span_end.isoformat(),
        "asset": ticker,
        "window_type": window_type,
        "bucket": bucket,
        "label_zh": label_zh or WINDOW_LABEL_ZH.get(window_type, window_type),
        "detail_zh": detail_zh,
        "classification": cell["classification"],
        "dominant_direction": shown["dominant_direction"],
        "win_rate": shown["win_rate"],
        "median_return": shown["median_return"],
        "mean_return": shown["mean_return"],
        "countdown_days": (day - horizon_start).days,
        "sample_count": shown["sample_count"],
        "stats_scope": shown["stats_scope"],
        "is_quad_witching": is_quad_witching,
    }


def _cards_on(
    cards: list[dict],
    *,
    ticker: str,
    window_type: str,
    bucket: str,
    days: list[date],
    span_start: date,
    span_end: date,
    cell: dict,
    horizon: set[date],
    horizon_start: date,
    detail_zh: str,
    is_quad_witching: bool = False,
    label_zh: str | None = None,
) -> None:
    for day in days:
        if day not in horizon:
            continue
        cards.append(
            _card(
                ticker=ticker,
                window_type=window_type,
                bucket=bucket,
                day=day,
                span_start=span_start,
                span_end=span_end,
                cell=cell,
                horizon_start=horizon_start,
                detail_zh=detail_zh,
                is_quad_witching=is_quad_witching,
                label_zh=label_zh,
            )
        )


def _upcoming_for_asset(
    ticker: str,
    bundle: dict,
    events: list[EventSeries],
    opex: list[dict],
    hk_expiry: list[dict],
    blackouts: list[tuple[date, date]],
    pretax: list[tuple[date, date]],
    tax_loss: list[tuple[date, date]],
    horizon_days: list[date],
    horizon_start: date,
) -> list[dict]:
    horizon = set(horizon_days)
    calendar = bundle["calendar"]
    by_month = bundle["by_month"]
    cards: list[dict] = []
    cal_set = set(calendar)

    for day in horizon_days:
        if day in cal_set and day.weekday() < 5:
            key = DOW_KEYS[day.weekday()]
            cell = _lookup_cell(bundle, "day_of_week", f"dow:{key}")
            _cards_on(
                cards,
                ticker=ticker,
                window_type="day_of_week",
                bucket=f"dow:{key}",
                days=[day],
                span_start=day,
                span_end=day,
                cell=cell,
                horizon=horizon,
                horizon_start=horizon_start,
                detail_zh=DOW_LABEL_ZH[key],
            )
        month_days = by_month.get((day.year, day.month), [])
        if day in month_days:
            td = month_days.index(day) + 1
            if td <= 21:
                cell = _lookup_cell(bundle, "trading_day_of_month", f"td:{td}")
                _cards_on(
                    cards,
                    ticker=ticker,
                    window_type="trading_day_of_month",
                    bucket=f"td:{td}",
                    days=[day],
                    span_start=day,
                    span_end=day,
                    cell=cell,
                    horizon=horizon,
                    horizon_start=horizon_start,
                    detail_zh=f"TD{td}",
                )
        cell = _lookup_cell(bundle, "month_of_year", f"month:{day.month}")
        month_start = date(day.year, day.month, 1)
        if day.month == 12:
            month_end = date(day.year, 12, 31)
        else:
            month_end = date(day.year, day.month + 1, 1) - timedelta(days=1)
        _cards_on(
            cards,
            ticker=ticker,
            window_type="month_of_year",
            bucket=f"month:{day.month}",
            days=[day],
            span_start=month_start,
            span_end=month_end,
            cell=cell,
            horizon=horizon,
            horizon_start=horizon_start,
            detail_zh=f"{day.month}月",
        )
        covered = span_covering(blackouts, day)
        if covered:
            _cards_on(
                cards,
                ticker=ticker,
                window_type="us_buyback_blackout",
                bucket="us_buyback_blackout",
                days=[day],
                span_start=covered[0],
                span_end=covered[1],
                cell=_lookup_cell(bundle, "us_buyback_blackout", "us_buyback_blackout"),
                horizon=horizon,
                horizon_start=horizon_start,
                detail_zh=f"{covered[0].isoformat()}–{covered[1].isoformat()}",
            )
        covered = span_covering(pretax, day)
        if covered:
            _cards_on(
                cards,
                ticker=ticker,
                window_type="us_pre_tax",
                bucket="us_pre_tax",
                days=[day],
                span_start=covered[0],
                span_end=covered[1],
                cell=_lookup_cell(bundle, "us_pre_tax", "us_pre_tax"),
                horizon=horizon,
                horizon_start=horizon_start,
                detail_zh="4月1日至15日",
            )
        covered = span_covering(tax_loss, day)
        if covered:
            _cards_on(
                cards,
                ticker=ticker,
                window_type="us_tax_loss",
                bucket="us_tax_loss",
                days=[day],
                span_start=covered[0],
                span_end=covered[1],
                cell=_lookup_cell(bundle, "us_tax_loss", "us_tax_loss"),
                horizon=horizon,
                horizon_start=horizon_start,
                detail_zh="12月15日至31日",
            )

    for (year, month), days in by_month.items():
        if len(days) < 3:
            continue
        previous_key = (year - 1, 12) if month == 1 else (year, month - 1)
        previous = by_month.get(previous_key, [])
        if len(previous) < 2:
            continue
        span = previous[-2:] + days[:3]
        if any(day in horizon for day in span):
            _cards_on(
                cards,
                ticker=ticker,
                window_type="turn_of_the_month",
                bucket="turn_of_the_month",
                days=span,
                span_start=span[0],
                span_end=span[-1],
                cell=_lookup_cell(bundle, "turn_of_the_month", "turn_of_the_month"),
                horizon=horizon,
                horizon_start=horizon_start,
                detail_zh="上月最後2個交易日加本月首3個交易日",
            )
        if month in QUARTER_MONTHS and len(days) >= 5:
            tail = days[-5:]
            _cards_on(
                cards,
                ticker=ticker,
                window_type="quarter_end",
                bucket="quarter_end",
                days=tail,
                span_start=tail[0],
                span_end=tail[-1],
                cell=_lookup_cell(bundle, "quarter_end", "quarter_end"),
                horizon=horizon,
                horizon_start=horizon_start,
                detail_zh=f"{month}月最後5個交易日",
            )

    for anchor in opex:
        index = align_on_or_after(calendar, anchor["anchor_date"])
        if index is None:
            continue
        into = calendar[max(0, index - 3) : index + 1]
        post = calendar[index + 1 : index + 6]
        quad = bool(anchor["is_quad_witching"])
        if any(day in horizon for day in into):
            _cards_on(
                cards,
                ticker=ticker,
                window_type="us_opex",
                bucket="us_opex",
                days=into,
                span_start=into[0],
                span_end=into[-1],
                cell=_lookup_cell(bundle, "us_opex", "us_opex"),
                horizon=horizon,
                horizon_start=horizon_start,
                detail_zh="T-3至T",
                is_quad_witching=quad,
            )
            if quad:
                _cards_on(
                    cards,
                    ticker=ticker,
                    window_type="quad_witching",
                    bucket="quad_witching",
                    days=into,
                    span_start=into[0],
                    span_end=into[-1],
                    cell=_lookup_cell(bundle, "quad_witching", "quad_witching"),
                    horizon=horizon,
                    horizon_start=horizon_start,
                    detail_zh="T-3至T",
                    is_quad_witching=True,
                )
        if any(day in horizon for day in post):
            _cards_on(
                cards,
                ticker=ticker,
                window_type="us_opex_post",
                bucket="us_opex_post",
                days=post,
                span_start=post[0],
                span_end=post[-1],
                cell=_lookup_cell(bundle, "us_opex_post", "us_opex_post"),
                horizon=horizon,
                horizon_start=horizon_start,
                detail_zh="T+1至T+5",
                is_quad_witching=False,
            )
    for anchor in hk_expiry:
        index = align_on_or_after(calendar, anchor["anchor_date"])
        if index is None:
            continue
        span = calendar[max(0, index - 3) : index + 4]
        _cards_on(
            cards,
            ticker=ticker,
            window_type="hk_futures_expiry",
            bucket="hk_futures_expiry",
            days=span,
            span_start=span[0],
            span_end=span[-1],
            cell=_lookup_cell(bundle, "hk_futures_expiry", "hk_futures_expiry"),
            horizon=horizon,
            horizon_start=horizon_start,
            detail_zh="T-3至T+3",
        )
    for event in events:
        cell = bundle["event_cells"][event.event_id]
        for occurrence in event.occurrences:
            days = iter_days(occurrence.window_start, occurrence.window_end)
            _cards_on(
                cards,
                ticker=ticker,
                window_type=event.event_id,
                bucket=event.event_id,
                days=days,
                span_start=occurrence.window_start,
                span_end=occurrence.window_end,
                cell=cell,
                horizon=horizon,
                horizon_start=horizon_start,
                detail_zh=event.label_zh,
                label_zh=event.label_zh,
            )
    return cards


def _coverage_row(study: dict) -> dict:
    return {
        "event_id": study["event_id"],
        "label_zh": study["label_zh"],
        "coverage_note": study["coverage_note"],
        "source_url": study["source_url"],
        "source_urls": study["source_urls"],
        "event_count": study["anchor_count"],
        "curve_sample_count": study["sample_count_full"],
    }


def _truncate_prices(
    ticker: str,
    series: list[tuple[date, float]],
    cutoff: date,
) -> list[tuple[date, float]]:
    rows = [(day, close) for day, close in series if day <= cutoff]
    if len(rows) < 2:
        raise ScannerError(f"{ticker} has fewer than two closes on or before {cutoff.isoformat()}")
    return rows


def build_documents(
    prices: PriceBook,
    events: list[EventSeries],
    moment,
) -> tuple[dict, dict]:
    missing = [ticker for ticker in ASSETS if ticker not in prices]
    if missing:
        raise ScannerError(f"missing prices for {', '.join(missing)}")
    present = {event.event_id for event in events}
    if "fomc" not in present or "lunar_new_year" not in present:
        raise ScannerError("events.json must include fomc and lunar_new_year")
    clock = resolve_clock(moment)
    cutoff = clock["as_of_session"]
    prices = {
        ticker: _truncate_prices(ticker, series, cutoff) for ticker, series in prices.items()
    }
    opex = us_opex_anchors()
    hk_expiry = hk_expiry_anchors()
    blackouts = buyback_spans()
    pretax = pretax_spans()
    tax_loss = tax_loss_spans()
    bundles = {
        ticker: _asset_bundle(
            ticker,
            prices[ticker],
            events,
            opex,
            hk_expiry,
            blackouts,
            pretax,
            tax_loss,
        )
        for ticker in ASSETS
    }
    # Curve order follows the UI, then any extra config events.
    preferred = ["fomc", "us_opex", "hk_futures_expiry", "quarter_end", "lunar_new_year"]
    extra_ids = [
        event.event_id
        for event in events
        if event.event_id not in preferred
    ]
    study_order = preferred + extra_ids
    seasonality = {ticker: bundles[ticker]["seasonality"] for ticker in ASSETS}
    window_stats = {ticker: bundles[ticker]["windows"] for ticker in ASSETS}
    event_studies = {}
    for ticker in ASSETS:
        ordered = {}
        for event_id in study_order:
            ordered[event_id] = bundles[ticker]["event_studies"][event_id]
        event_studies[ticker] = ordered
    reference = bundles["SPY"]["event_studies"]
    event_coverage = [_coverage_row(reference[event_id]) for event_id in study_order]
    report = {
        "schema_version": SCHEMA_VERSION,
        "generated_at": clock["generated_at_text"],
        "generated_at_timezone": GENERATED_AT_TIMEZONE,
        "display_timezone": "Asia/Hong_Kong",
        "returns_unit": RETURNS_UNIT,
        "price_basis": "split- and dividend-adjusted closes (yfinance auto_adjust=True, Close)",
        "sample_start": SAMPLE_START.isoformat(),
        "sample_end": SAMPLE_END.isoformat(),
        "warmup_start": WARMUP_START.isoformat(),
        "assets": list(ASSETS),
        "default_asset": DEFAULT_ASSET,
        "radar_scope": RADAR_SCOPE,
        "heatmap_fill": HEATMAP_FILL,
        "price_coverage": {
            ticker: {
                "start": bundles[ticker]["price_start"].isoformat(),
                "end": bundles[ticker]["price_end"].isoformat(),
                "sessions": bundles[ticker]["sessions"],
                "calendar": "XHKG" if ticker == "^HSI" else "XNYS",
                "label_zh": ASSET_LABEL_ZH[ticker],
            }
            for ticker in ASSETS
        },
        "seasonality": seasonality,
        "window_stats": window_stats,
        "event_studies": event_studies,
        "methodology": _methodology(event_coverage),
    }
    horizon_days = iter_days(clock["horizon_start"], clock["horizon_end"])
    cards: list[dict] = []
    for ticker in ASSETS:
        cards.extend(
            _upcoming_for_asset(
                ticker,
                bundles[ticker],
                events,
                opex,
                hk_expiry,
                blackouts,
                pretax,
                tax_loss,
                horizon_days,
                clock["horizon_start"],
            )
        )
    order = {ticker: index for index, ticker in enumerate(ASSETS)}
    cards.sort(key=lambda card: (card["date"], order[card["asset"]], card["window_type"], card["bucket"]))
    identities = [card["id"] for card in cards]
    if len(identities) != len(set(identities)):
        raise ScannerError("duplicate upcoming window id")
    upcoming = {
        "schema_version": SCHEMA_VERSION,
        "generated_at": clock["generated_at_text"],
        "generated_at_timezone": GENERATED_AT_TIMEZONE,
        "display_timezone": "Asia/Hong_Kong",
        "returns_unit": RETURNS_UNIT,
        "as_of_session": clock["as_of_session"].isoformat(),
        "horizon_start": clock["horizon_start"].isoformat(),
        "horizon_end": clock["horizon_end"].isoformat(),
        "horizon_dates": [day.isoformat() for day in horizon_days],
        "default_asset": DEFAULT_ASSET,
        "radar_scope": RADAR_SCOPE,
        "assets": list(ASSETS),
        "windows": cards,
    }
    return report, upcoming


def _methodology(event_coverage: list[dict]) -> dict:
    return {
        "price_basis": "split- and dividend-adjusted closes (yfinance auto_adjust=True, Close)",
        "history_note": (
            "Observations are realized from 2006-01-01 through 2026-12-31. "
            "The download starts earlier so January 2006 has a prior close."
        ),
        "regime_first": "2006-2015",
        "regime_second": "2016-2026",
        "regime_rule": "A window is assigned to the half that contains its realization date.",
        "dominant_direction_rule": (
            "Sign of the sample mean return. A mean within 1e-12 of zero has no "
            "dominant direction and cannot be Verified Edge."
        ),
        "win_rate_definition": (
            "Directional win rate of the dominant direction. Bull win rate is the "
            "share of observations with return > 0. Bear win rate is the share with "
            "return < 0. Flat observations stay in the denominator and in neither rate."
        ),
        "worst_loss_definition": (
            "Worst single-period result against the dominant direction, signed at or "
            "below zero. Bull uses min(0, min(return)). Bear uses min(0, -max(return)). "
            "Zero means that sample had no losing period."
        ),
        "returns_unit": RETURNS_UNIT,
        "heatmap_fill": HEATMAP_FILL,
        "default_asset": DEFAULT_ASSET,
        "radar_scope": RADAR_SCOPE,
        "thresholds": {
            "verified_edge": {
                "same_dominant_direction": True,
                "min_directional_win_rate_both_halves": 0.55,
            },
            "emerging": {
                "first_half_not_significant_below": 0.55,
                "second_half_directional_win_rate_at_least": 0.60,
                "definition": (
                    "Emerging means the first half is not significant and the second "
                    "half directional win rate is at least 60%. Not significant means "
                    "the first-half directional win rate is below 55%, including a first "
                    "half with no observations or no dominant direction."
                ),
            },
            "decayed": {
                "first_half_directional_win_rate_at_least": 0.55,
                "second_half_directional_win_rate_below": 0.50,
                "definition": (
                    "Decayed means the first-half directional win rate is at least 55% "
                    "and the second half was observed with no dominant direction or with "
                    "a directional win rate below 50%. An empty second half is not Decayed."
                ),
            },
            "noise": "Every remaining window that has at least one observation.",
        },
        "curve_rule": (
            "Offset 0 is the asset session on the anchor date, or the next session "
            "when the anchor is not a session. Cumulative return at offset k is the "
            "close at that session divided by the close of the session before offset "
            "-5, minus one. An anchor is included only when offsets -5 through +5 are "
            "all inside the price history. Quad Witching is averaged only from the "
            "March/June/September/December expiries and is omitted from the copy of "
            "the full OPEX curve."
        ),
        "buyback_blackout_note": (
            "Coordinator default, pending owner confirmation: calendar dates from "
            "16 Mar/Jun/Sep/Dec through 15 Apr/Jul/Oct/Jan inclusive. All four spans "
            "share one stat series."
        ),
        "calendar_sources": {
            "xnys": NYSE_HOURS_URL,
            "xhkg": HKEX_CALENDAR_URL,
            "fomc": [FOMC_CALENDAR_URL, FOMC_HISTORICAL_URL],
        },
        "event_coverage": event_coverage,
    }


# Imported names kept for tests that want the session list without building a report.
def reference_xnys() -> list[date]:
    return xnys_sessions()
