export const ASSET_TICKERS = ["SPY", "QQQ", "IWM", "^HSI", "GLD", "TLT"] as const;

export type AssetTicker = (typeof ASSET_TICKERS)[number];

export type Direction = "Bull" | "Bear" | null;

export type Classification = "Verified Edge" | "Emerging" | "Decayed" | "Noise" | null;

export type StatsScope = "full" | "first_half" | "second_half";

export interface HalfStats {
  sample_count: number;
  mean_return: number | null;
  median_return: number | null;
  bull_win_rate: number | null;
  bear_win_rate: number | null;
  flat_rate: number | null;
  dominant_direction: Direction;
  win_rate: number | null;
  directional_win_rate: number | null;
  worst_loss: number | null;
}

export interface StatCell {
  mean_return: number | null;
  median_return: number | null;
  sample_count: number;
  bull_win_rate: number | null;
  bear_win_rate: number | null;
  flat_rate: number | null;
  dominant_direction: Direction;
  win_rate: number | null;
  directional_win_rate: number | null;
  worst_loss: number | null;
  classification: Classification;
  first_half: HalfStats;
  second_half: HalfStats;
  bucket: string;
  month?: number;
  td?: number;
  dow?: "monday" | "tuesday" | "wednesday" | "thursday" | "friday";
}

export interface SeasonalitySlice {
  month: StatCell[];
  trading_day_of_month: StatCell[];
  day_of_week: StatCell[];
  turn_of_the_month: StatCell;
}

export interface CurvePoint {
  offset: number;
  cumulative_return: number | null;
  n: number;
}

export interface EventStudy {
  event_id: string;
  label_zh: string;
  anchor_alignment: string;
  coverage_note: string;
  source_url: string | null;
  source_urls: string[];
  anchor_count: number;
  points_full: CurvePoint[];
  points_first_half: CurvePoint[];
  points_second_half: CurvePoint[];
  sample_count_full: number;
  sample_count_first_half: number;
  sample_count_second_half: number;
  points_quad_witching_full?: CurvePoint[];
  points_quad_witching_first_half?: CurvePoint[];
  points_quad_witching_second_half?: CurvePoint[];
  sample_count_quad_witching_full?: number;
  sample_count_quad_witching_first_half?: number;
  sample_count_quad_witching_second_half?: number;
}

export interface CoverageRow {
  event_id: string;
  label_zh: string;
  coverage_note: string;
  source_url: string | null;
  source_urls: string[];
  event_count: number;
  curve_sample_count: number;
}

export interface Methodology {
  price_basis: string;
  history_note: string;
  regime_first: string;
  regime_second: string;
  thresholds: Record<string, unknown>;
  buyback_blackout_note: string;
  event_coverage: CoverageRow[];
}

export interface RhythmReport {
  schema_version: string;
  generated_at: string;
  generated_at_timezone: string;
  display_timezone: string;
  returns_unit: string;
  price_basis: string;
  sample_start: string;
  sample_end: string;
  warmup_start: string;
  assets: AssetTicker[];
  default_asset: AssetTicker;
  radar_scope: string;
  heatmap_fill: string;
  price_coverage: Record<string, unknown>;
  seasonality: Record<string, SeasonalitySlice>;
  window_stats: Record<string, unknown>;
  event_studies: Record<string, Record<string, EventStudy>>;
  methodology: Methodology;
}

export interface RadarWindow {
  id: string;
  date: string;
  span_start: string;
  end_date: string;
  asset: AssetTicker | string;
  window_type: string;
  bucket: string;
  label_zh: string;
  detail_zh: string;
  classification: Classification | string | null;
  dominant_direction: Direction;
  win_rate: number | null;
  median_return: number | null;
  mean_return: number | null;
  countdown_days: number;
  sample_count: number;
  stats_scope: StatsScope | string;
  is_quad_witching: boolean;
}

export interface UpcomingFile {
  schema_version: string;
  generated_at: string;
  generated_at_timezone: string;
  display_timezone: string;
  returns_unit: string;
  as_of_session: string;
  horizon_start: string;
  horizon_end: string;
  horizon_dates: string[];
  default_asset: AssetTicker;
  radar_scope: string;
  assets: AssetTicker[];
  windows: RadarWindow[];
}

export type LoadState<T> = { state: "loading" } | { state: "error" } | { state: "ready"; data: T };

export const EVENT_IDS = [
  "fomc",
  "us_opex",
  "hk_futures_expiry",
  "quarter_end",
  "lunar_new_year",
] as const;

export type EventId = (typeof EVENT_IDS)[number];

export const EVENT_LABELS: Record<EventId, string> = {
  fomc: "聯儲局議息（FOMC）",
  us_opex: "美國選擇權到期（US OPEX）",
  hk_futures_expiry: "香港期貨結算",
  quarter_end: "季末窗口",
  lunar_new_year: "農曆新年",
};

export const ASSET_OPTIONS: { ticker: AssetTicker; hint: string }[] = [
  { ticker: "SPY", hint: "標普500" },
  { ticker: "QQQ", hint: "納指100" },
  { ticker: "IWM", hint: "羅素2000" },
  { ticker: "^HSI", hint: "恒生指數" },
  { ticker: "GLD", hint: "黃金" },
  { ticker: "TLT", hint: "20年期以上美債" },
];

export const WINDOW_LABELS: Record<string, string> = {
  day_of_week: "星期效應",
  trading_day_of_month: "月內交易日",
  turn_of_the_month: "月初周轉窗口（Turn-of-the-Month）",
  month_of_year: "月份效應",
  quarter_end: "季末窗口",
  us_opex: "美國選擇權到期（US OPEX）",
  us_opex_post: "選擇權到期後一週（Post-OPEX）",
  quad_witching: "四巫日",
  hk_futures_expiry: "香港期貨結算",
  us_pre_tax: "美國報稅前窗口",
  us_tax_loss: "美國稅務止蝕窗口",
  us_buyback_blackout: "美國回購靜默期",
  fomc: "聯儲局議息（FOMC）",
  lunar_new_year: "農曆新年",
};
