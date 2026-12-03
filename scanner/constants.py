"""Locked product defaults. Field names are restated in API_SPEC.md."""

from __future__ import annotations

from datetime import date

ASSETS: tuple[str, ...] = ("SPY", "QQQ", "IWM", "^HSI", "GLD", "TLT")

ASSET_CALENDAR = {
    "SPY": "XNYS",
    "QQQ": "XNYS",
    "IWM": "XNYS",
    "^HSI": "XHKG",
    "GLD": "XNYS",
    "TLT": "XNYS",
}

ASSET_LABEL_ZH = {
    "SPY": "標普500",
    "QQQ": "納指100",
    "IWM": "羅素2000",
    "^HSI": "恒生指數",
    "GLD": "黃金",
    "TLT": "20年期以上美債",
}

# Observations whose realization date falls in this inclusive range.
SAMPLE_START = date(2006, 1, 1)
SAMPLE_END = date(2026, 12, 31)
# Download and calendar warmup so January 2006 has a prior close.
WARMUP_START = date(2005, 11, 1)
# Algorithmic anchors and the exchange calendars run through this year.
CALENDAR_END = date(2027, 12, 31)

REGIME_FIRST_END_YEAR = 2015
REGIME_SECOND_START_YEAR = 2016

SCHEMA_VERSION = "1.0.0"
DEFAULT_ASSET = "SPY"
HEATMAP_FILL = "full_sample_mean_return"
RADAR_SCOPE = "cross_asset"
RETURNS_UNIT = "decimal_ratio"
DISPLAY_TIMEZONE = "Asia/Hong_Kong"
GENERATED_AT_TIMEZONE = "UTC"

# Comparisons use win rates rounded to this many decimal places.
RATE_DECIMALS = 10
# A mean inside this absolute tolerance has no dominant direction.
MEAN_ZERO_ABS_TOL = 1e-12

VERIFIED_MIN = 0.55
EMERGING_SECOND_MIN = 0.60
DECAYED_SECOND_BELOW = 0.50

QUAD_MONTHS = frozenset({3, 6, 9, 12})
CURVE_OFFSETS = tuple(range(-5, 6))

DOW_KEYS = ("monday", "tuesday", "wednesday", "thursday", "friday")
DOW_LABEL_ZH = {
    "monday": "星期一",
    "tuesday": "星期二",
    "wednesday": "星期三",
    "thursday": "星期四",
    "friday": "星期五",
}

WINDOW_LABEL_ZH = {
    "day_of_week": "星期效應",
    "trading_day_of_month": "月內交易日",
    "turn_of_the_month": "月初周轉窗口（Turn-of-the-Month）",
    "month_of_year": "月份效應",
    "quarter_end": "季末窗口",
    "us_opex": "美國選擇權到期（US OPEX）",
    "us_opex_post": "選擇權到期後一週（Post-OPEX）",
    "quad_witching": "四巫日",
    "hk_futures_expiry": "香港期貨結算",
    "us_pre_tax": "美國報稅前窗口",
    "us_tax_loss": "美國稅務止蝕窗口",
    "us_buyback_blackout": "美國回購靜默期",
    "fomc": "聯儲局議息（FOMC）",
    "lunar_new_year": "農曆新年",
}

# These ids are produced by the algorithmic calendar. events.json must not
# redefine them; a new study uses a new event_id.
RESERVED_EVENT_IDS = frozenset(
    {
        "day_of_week",
        "trading_day_of_month",
        "turn_of_the_month",
        "month_of_year",
        "quarter_end",
        "us_opex",
        "us_opex_post",
        "quad_witching",
        "hk_futures_expiry",
        "us_pre_tax",
        "us_tax_loss",
        "us_buyback_blackout",
    }
)

CLASSIFICATIONS = ("Verified Edge", "Emerging", "Decayed", "Noise")

NYSE_HOURS_URL = "https://www.nyse.com/markets/hours-calendars"
HKEX_CALENDAR_URL = "https://www.hkex.com.hk/News/HKEX-Calendar?sc_lang=en"
FOMC_CALENDAR_URL = "https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm"
FOMC_HISTORICAL_URL = "https://www.federalreserve.gov/monetarypolicy/fomc_historical_year.htm"
