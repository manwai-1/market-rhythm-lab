# Market Rhythm Lab — API_SPEC

Schema version `1.0.0`. This is a file contract, not an HTTP API. Nothing in the repository serves these documents, and the scanner does not invent routes or a deployment URL.

The interface reads two static files:

- `public/data/rhythm_report.json`
- `public/data/upcoming_14d.json`

Machine-readable copies of this contract are `schema/rhythm_report.schema.json` and `schema/upcoming_14d.schema.json`. A payload that fails either schema is a failed scan. The scanner validates before it replaces the files.

`config/events.json` is the editable event list. It is not fetched by the browser.

## Locked defaults

| Rule | Value |
|---|---|
| Universe | `SPY`, `QQQ`, `IWM`, `^HSI`, `GLD`, `TLT` |
| Price | yfinance `auto_adjust=True`, field `Close` (split- and dividend-adjusted) |
| Sample | Realization dates from `2006-01-01` through `2026-12-31` |
| Warmup | Download from `2005-11-01` so January 2006 has a prior close |
| First half | Realization year 2006–2015 |
| Second half | Realization year 2016–2026 |
| Dominant direction | Sign of the mean return. A mean within `1e-12` of zero is `null` and cannot be Verified Edge |
| Win rate in the rules | Directional win rate of that dominant direction |
| Emerging | First half is not significant, and the second-half directional win rate is at least 60%. Not significant means the first-half directional win rate is below 55%, including no observations and no dominant direction |
| Verified Edge | Same non-null dominant direction in both halves, and both directional win rates are at least 55% |
| Decayed | First-half directional win rate at least 55%, and the second half was observed with no dominant direction or a directional win rate below 50%. An empty second half is not Decayed |
| Noise | Any other window that has at least one observation |
| No observations | `classification` is `null` |
| Heatmap fill | Full-sample (2006–2026) `mean_return` |
| Radar | Cross-asset |
| Heatmap and curves | One selected asset, default `SPY` |
| Buyback blackout | Calendar dates 16 Mar/Jun/Sep/Dec through 15 Apr/Jul/Oct/Jan inclusive. Coordinator default, pending owner confirmation. All four spans share one stat series |
| Quad Witching | March, June, September, and December US OPEX subset. Not a sixth curve. Stored on `us_opex` only. Never copied from the full OPEX curve |
| `generated_at` | UTC, `YYYY-MM-DDTHH:MM:SSZ` |
| Display zone | `Asia/Hong_Kong`, formatted by the interface as `YYYY-MM-DD HH:mm 香港時間` |
| Returns and rates | Decimal ratios. `0.015` is 1.5%. `0.55` is 55%. A ratio above 1 is still a ratio, not a pre-scaled percent |

Bull win rate is `count(return > 0) / n`. Bear win rate is `count(return < 0) / n`. A flat observation stays in `n` and in neither count. Comparisons round the directional win rate to 10 decimal places before testing 0.55, 0.60, and 0.50.

`worst_loss` is the worst single period against the dominant side, and it is never positive. Bull uses `min(0, min(return))`. Bear uses `min(0, -max(return))`. `0` means that sample had no losing period. `null` means there is no dominant direction or no sample.

The radar card uses one slice, named by `stats_scope`:

- Verified Edge and Noise: full sample
- Emerging: second half (the half that cleared 60%)
- Decayed: first half (the half that cleared 55%)
- `null` classification: full sample, with null rates

## Clock

The scheduled run is 22:00 UTC Monday–Friday, which is 06:00 in Hong Kong on the next calendar date. `workflow_dispatch` uses the same rules at the moment it starts.

- `horizon_start` is the Hong Kong calendar date of `generated_at`.
- `horizon_end` is 14 days later. `horizon_dates` is the 15 dates from start through end, inclusive.
- `as_of_session` is the last NYSE session that has closed. A regular session counts as closed at 16:00 `America/New_York`. Early closes are not special-cased; the scheduled instant is after the regular close.
- Closes after `as_of_session` are ignored.

Example, not a market statistic: `2016-03-15T22:00:00Z` has Hong Kong horizon start `2016-03-16` and NYSE `as_of_session` `2016-03-15`.

## `rhythm_report.json`

Top-level keys, in this order in the file: `schema_version`, `generated_at`, `generated_at_timezone`, `display_timezone`, `returns_unit`, `price_basis`, `sample_start`, `sample_end`, `warmup_start`, `assets`, `default_asset`, `radar_scope`, `heatmap_fill`, `price_coverage`, `seasonality`, `window_stats`, `event_studies`, `methodology`.

`assets` is exactly `["SPY", "QQQ", "IWM", "^HSI", "GLD", "TLT"]`. `price_coverage`, `seasonality`, `window_stats`, and `event_studies` use those six keys.

`price_coverage[ticker]` is `{start, end, sessions, calendar, label_zh}`. `calendar` is `XHKG` for `^HSI` and `XNYS` for the other five. `label_zh` is `標普500`, `納指100`, `羅素2000`, `恒生指數`, `黃金`, `20年期以上美債`.

### Stat cell

Full-sample fields sit on the cell. `first_half` and `second_half` repeat the same stat object without `classification`.

| Field | Meaning |
|---|---|
| `mean_return`, `median_return` | Full-sample moments. Heatmap fill reads `mean_return` |
| `sample_count` | Full-sample `n` |
| `bull_win_rate`, `bear_win_rate`, `flat_rate` | Shares of `n` |
| `dominant_direction` | `Bull`, `Bear`, or `null` |
| `win_rate`, `directional_win_rate` | The same number: directional win rate, or `null` |
| `worst_loss` | Defined above |
| `classification` | `Verified Edge`, `Emerging`, `Decayed`, `Noise`, or `null` |
| `bucket` | Stable id such as `month:3`, `td:5`, `dow:monday`, `us_opex` |

`seasonality[ticker].month` is 12 cells, `month` 1–12. `trading_day_of_month` is 21 cells, `td` 1–21. Days after TD21 are not in the heatmap. `day_of_week` is Monday through Friday. `turn_of_the_month` is one cell. Empty buckets are present with `sample_count: 0` and null numbers. The interface shows `—` for those, not `0.00%`.

`window_stats[ticker]` holds one cell each for `quarter_end`, `us_opex`, `us_opex_post`, `quad_witching`, `hk_futures_expiry`, `us_pre_tax`, `us_tax_loss`, and `us_buyback_blackout`.

Fixture cell, not a market statistic:

```json
{
  "month": 1,
  "bucket": "month:1",
  "mean_return": 0.012,
  "median_return": 0.009,
  "sample_count": 20,
  "bull_win_rate": 0.6,
  "bear_win_rate": 0.35,
  "flat_rate": 0.05,
  "dominant_direction": "Bull",
  "win_rate": 0.6,
  "directional_win_rate": 0.6,
  "worst_loss": -0.08,
  "classification": "Verified Edge",
  "first_half": {
    "sample_count": 10,
    "mean_return": 0.011,
    "median_return": 0.008,
    "bull_win_rate": 0.6,
    "bear_win_rate": 0.4,
    "flat_rate": 0.0,
    "dominant_direction": "Bull",
    "win_rate": 0.6,
    "directional_win_rate": 0.6,
    "worst_loss": -0.04
  },
  "second_half": {
    "sample_count": 10,
    "mean_return": 0.013,
    "median_return": 0.01,
    "bull_win_rate": 0.6,
    "bear_win_rate": 0.3,
    "flat_rate": 0.1,
    "dominant_direction": "Bull",
    "win_rate": 0.6,
    "directional_win_rate": 0.6,
    "worst_loss": -0.08
  }
}
```

### Window definitions

Daily close-to-close return on a session is that close divided by the previous close, minus one. Monday includes the weekend. A missing bar is not invented. Offsets for exchange events use the asset's exchange calendar (`XNYS` or `XHKG`), then look up those dates in the price file.

| Window | Observation |
|---|---|
| Day of week | One daily return per Monday–Friday session |
| Trading day of month | Daily return on TD1–TD21. TD1 is the first exchange session of the calendar month. Numbering does not slide when a bar is missing |
| Turn of the month | One hold per month: last two sessions of the previous month plus the first three of the current month. Realization date is the third session |
| Month of year | Last close of the month over the last close of the previous month, grouped into months 1–12 |
| Quarter-end | Hold over the last five sessions of March, June, September, and December on that asset's exchange. One pooled series |
| US OPEX | Third Friday, or the previous NYSE session when that Friday is shut (18 March 2008 is a Friday holiday; expiry is 20 March 2008). Hold from the close before T-3 through T. NYSE defines T for every asset, including `^HSI` |
| Post-OPEX | Close at T+5 over the close at T |
| Quad Witching | The same into-expiry hold, restricted to March, June, September, and December. Its own cell. It is not estimated from the other months |
| HK futures expiry | T is the second-to-last HKEX session of the month. Hold from the close before T-3 through T+3. HKEX defines T for every asset |
| US pre-tax | One hold per year from the last close before 1 April through the first close on or after 15 April, once 15 April is on or before the last price date |
| US tax-loss | Same construction for 15–31 December |
| US buyback blackout | Same construction for each of the four inclusive spans |

An in-progress multi-day window is omitted from the stats and still appears on the radar.

### Event curves

`event_studies[ticker]` always contains `fomc`, `us_opex`, `hk_futures_expiry`, `quarter_end`, and `lunar_new_year`, in that order, then any extra id from `config/events.json` in file order.

Offset 0 is the asset's exchange session on the anchor date, or the next session when the anchor is closed. The cumulative return at offset `k` is the close at that session divided by the close of the session before offset `-5`, minus one. An anchor contributes only when offsets `-5` through `+5` all have closes and the anchor year is 2006–2026. `n` is the same at every offset of a curve. Regime halves split on the anchor year, not the year of T+5.

`us_opex` also has `points_quad_witching_full`, `points_quad_witching_first_half`, `points_quad_witching_second_half`, and the three `sample_count_quad_witching_*` fields. Other studies do not have those keys. When the subset has no complete path, the quad cumulative returns are `null` and `n` is 0. They are not filled from `points_full`.

Each point is `{"offset": -5, "cumulative_return": 0.004, "n": 120}` with `offset` running from `-5` to `+5`. The `0.004` figure is a fixture shape, not a published average.

`anchor_count` is the number of configured or computed anchors through 2027, including anchors that do not yet have a complete price path. `sample_count_full` is the curve's `n`.

### Methodology

`methodology.event_coverage` repeats, for the SPY study order, `event_id`, `label_zh`, `coverage_note`, `source_url`, `source_urls`, `event_count`, and `curve_sample_count`. `curve_sample_count` is SPY's full-sample curve `n`. Per-asset counts stay on `event_studies`. `source_url` is null only when the window is a pure calendar rule with no single official page (`quarter_end`). The interface may render `source_url` as `官方來源` and must not invent a URL when it is null.

`methodology.thresholds` records the three numeric gates and the Emerging and Decayed sentences above. `buyback_blackout_note` records the pending owner confirmation.

## `upcoming_14d.json`

Top-level keys: `schema_version`, `generated_at`, `generated_at_timezone`, `display_timezone`, `returns_unit`, `as_of_session`, `horizon_start`, `horizon_end`, `horizon_dates`, `default_asset`, `radar_scope`, `assets`, `windows`.

`windows[]` is sorted by `date`, then the asset order above, then `window_type`, then `bucket`. Ids are unique. A card is one asset, one window, one horizon date.

| Field | Meaning |
|---|---|
| `id` | `{asset}\|{window_type}\|{bucket}\|{date}` |
| `date` | Horizon column. Place the card on this date |
| `span_start`, `end_date` | Full window. `end_date` is the design's end date |
| `asset` | One of the six tickers |
| `window_type` | See the label table |
| `bucket` | Stat identity, for example `td:5` or `fomc` |
| `label_zh` | Visible type label |
| `detail_zh` | Bucket detail such as `TD5`, `3月`, or the span |
| `classification` | Four labels, or `null` when there is no sample. The interface treats unknown and null as Noise for the quality filter |
| `dominant_direction` | `Bull`, `Bear`, or `null` (`方向不明`) |
| `win_rate`, `median_return`, `mean_return` | From `stats_scope`. Null when that slice has no direction or no sample |
| `countdown_days` | Days from `horizon_start` to `date`, 0 through 14 |
| `sample_count` | `n` of `stats_scope` |
| `stats_scope` | `full`, `first_half`, or `second_half` |
| `is_quad_witching` | True on `us_opex` and `quad_witching` cards whose expiry month is a quad month. False on Post-OPEX |

Trigger rules inside the 15 calendar days:

- Day of week and TD1–TD21: that asset's exchange sessions only.
- Month of year: every calendar day, labeled with that month's historical series.
- Turn of the month: the five sessions defined above.
- Quarter-end, OPEX, Post-OPEX, Quad Witching, HK expiry: the session offsets above. Quad Witching is an extra card on the OPEX days, with its own stats.
- Pre-tax, tax-loss, buyback: every calendar day inside the span, including weekends.
- FOMC: the announcement date only.
- Lunar New Year and any other configured event: every calendar day from `window_start` through `window_end`.

Labels:

| `window_type` | `label_zh` |
|---|---|
| `day_of_week` | `星期效應` |
| `trading_day_of_month` | `月內交易日` |
| `turn_of_the_month` | `月初周轉窗口（Turn-of-the-Month）` |
| `month_of_year` | `月份效應` |
| `quarter_end` | `季末窗口` |
| `us_opex` | `美國選擇權到期（US OPEX）` |
| `us_opex_post` | `選擇權到期後一週（Post-OPEX）` |
| `quad_witching` | `四巫日` |
| `hk_futures_expiry` | `香港期貨結算` |
| `us_pre_tax` | `美國報稅前窗口` |
| `us_tax_loss` | `美國稅務止蝕窗口` |
| `us_buyback_blackout` | `美國回購靜默期` |
| `fomc` | `聯儲局議息（FOMC）` |
| `lunar_new_year` | `農曆新年` |

A new `event_id` uses the `label_zh` from `config/events.json`. Post-OPEX is the only label that the design proposal did not name; the curve screen still has five types, and Post-OPEX is a radar window rather than a sixth curve.

Fixture card, not a market statistic:

```json
{
  "id": "SPY|us_buyback_blackout|us_buyback_blackout|2016-03-16",
  "date": "2016-03-16",
  "span_start": "2016-03-16",
  "end_date": "2016-04-15",
  "asset": "SPY",
  "window_type": "us_buyback_blackout",
  "bucket": "us_buyback_blackout",
  "label_zh": "美國回購靜默期",
  "detail_zh": "2016-03-16–2016-04-15",
  "classification": "Noise",
  "dominant_direction": "Bull",
  "win_rate": 0.52,
  "median_return": 0.004,
  "mean_return": 0.003,
  "countdown_days": 0,
  "sample_count": 40,
  "stats_scope": "full",
  "is_quad_witching": false
}
```

## `config/events.json`

Version 1. `events[]` requires `event_id`, `label_zh`, and `occurrences`. An occurrence is a `YYYY-MM-DD` string or an object with `anchor_date` plus optional `window_start`, `window_end`, `holiday_dates`, `half_day_eve`, `source_url`, `kind`, and `note`. Occurrences must be unique and sorted.

`anchor_alignment` is `session_on_or_after` in this version.

These ids are reserved for the calendar engine and cannot be repeated in the file: `day_of_week`, `trading_day_of_month`, `turn_of_the_month`, `month_of_year`, `quarter_end`, `us_opex`, `us_opex_post`, `quad_witching`, `hk_futures_expiry`, `us_pre_tax`, `us_tax_loss`, `us_buyback_blackout`.

`fomc` and `lunar_new_year` are required. Adding `msci_rebalance`, or another new id, is a JSON edit only. The scanner then writes a curve, a coverage row, and radar cards.

V1 FOMC dates are the Federal Reserve statement release dates, not meeting-start dates. Sources: [Meeting calendars, 2021–2027](https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm) and [historical materials by year](https://www.federalreserve.gov/monetarypolicy/fomc_historical_year.htm). Each occurrence links to its statement page. 9 December 2026 and the 2027 dates are the scheduled second days; the Fed marks future dates tentative until the preceding meeting confirms them. Excluded on purpose: the cancelled 17–18 March 2020 meeting, and notation votes that published only the Statement on Longer-Run Goals (27 August 2020, 22 August 2025). The 28 June 2007 page prints that release date; its file name is `20070618a.htm`.

V1 Lunar New Year rows are HKEX full-closure windows for 2006–2027. The anchor is the first named holiday. `window_end` is the last named holiday, so a weekend between them stays inside the closure. A half-day eve is a trading day and is not part of the closure. Each row cites the HKEX circular or the archived HKEX holiday page it was read from. The event-level link is the [HKEX calendar](https://www.hkex.com.hk/News/HKEX-Calendar?sc_lang=en). Weekday holiday dates in that file are not HKEX sessions.

NYSE session rules used for OPEX and the US tape are the exchange calendar behind [NYSE hours and calendars](https://www.nyse.com/markets/hours-calendars). HKEX session rules used for futures expiry and the `^HSI` tape are the exchange calendar checked against those HKEX Lunar New Year closures.

## Run and CI

Fixture scan and check:

```bash
pip install -r requirements-dev.txt
pytest -q
python -m scanner --prices-dir tests/fixtures/prices \
  --as-of 2016-03-15T22:00:00Z \
  --out /tmp/mrl-fixture
python -m scanner --check --out /tmp/mrl-fixture
```

Live scan, the only path that imports yfinance:

```bash
python -m scanner --push --out public/data
```

No environment variable is required for the scan, the tests, or the site. Do not add a client `.env`. Do not commit a secret. There is no `.env.example` because none is needed.

CI on push and pull request runs `pytest -q` and `npm run lint`, `npm test`, `npm run build`. Pytest is offline. The npm scripts are `scripts/web-stub.js` until the frontend replaces the three entries in `package.json`. The stub exits 0 and does not create a page. The scanner workflow is separate: cron `0 22 * * 1-5` and `workflow_dispatch`, then `python -m scanner --push`.

Committed `public/data/*.json` is scanner output. Tests check its schema and do not require it to stay byte-for-byte equal to the fixture tape, so a later live `--push` does not turn CI red.

Exit codes: `0` success, `2` bad arguments or bad local inputs, `3` a yfinance download failure. A failed live run does not replace the previous JSON.
