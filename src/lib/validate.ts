import type { EventStudy, RadarWindow, RhythmReport, SeasonalitySlice, StatCell, UpcomingFile } from "@/lib/types";

const UPCOMING_KEYS = [
  "schema_version",
  "generated_at",
  "generated_at_timezone",
  "display_timezone",
  "returns_unit",
  "as_of_session",
  "horizon_start",
  "horizon_end",
  "horizon_dates",
  "default_asset",
  "radar_scope",
  "assets",
  "windows",
] as const;

const REPORT_KEYS = [
  "schema_version",
  "generated_at",
  "generated_at_timezone",
  "display_timezone",
  "returns_unit",
  "price_basis",
  "sample_start",
  "sample_end",
  "warmup_start",
  "assets",
  "default_asset",
  "radar_scope",
  "heatmap_fill",
  "price_coverage",
  "seasonality",
  "window_stats",
  "event_studies",
  "methodology",
] as const;

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function hasKeys(value: unknown, keys: readonly string[]): value is Record<string, unknown> {
  return isRecord(value) && keys.every((key) => key in value);
}

function isNullableNumber(value: unknown): value is number | null {
  return value === null || (typeof value === "number" && Number.isFinite(value));
}

function isDirection(value: unknown): boolean {
  return value === null || value === "Bull" || value === "Bear";
}

function isHalf(value: unknown): boolean {
  if (!isRecord(value)) return false;
  return (
    typeof value.sample_count === "number" &&
    isNullableNumber(value.mean_return) &&
    isNullableNumber(value.median_return) &&
    isNullableNumber(value.win_rate) &&
    isDirection(value.dominant_direction) &&
    isNullableNumber(value.worst_loss)
  );
}

function isCell(value: unknown): value is StatCell {
  if (!isRecord(value)) return false;
  return (
    isNullableNumber(value.mean_return) &&
    isNullableNumber(value.median_return) &&
    typeof value.sample_count === "number" &&
    isDirection(value.dominant_direction) &&
    isNullableNumber(value.win_rate) &&
    typeof value.bucket === "string" &&
    isHalf(value.first_half) &&
    isHalf(value.second_half)
  );
}

function isCurvePoint(value: unknown): boolean {
  if (!isRecord(value)) return false;
  return typeof value.offset === "number" && isNullableNumber(value.cumulative_return) && typeof value.n === "number";
}

function isCurve(value: unknown): boolean {
  return Array.isArray(value) && value.length === 11 && value.every(isCurvePoint);
}

function isStudy(value: unknown): value is EventStudy {
  if (!isRecord(value)) return false;
  return (
    typeof value.event_id === "string" &&
    typeof value.label_zh === "string" &&
    typeof value.coverage_note === "string" &&
    (value.source_url === null || typeof value.source_url === "string") &&
    isCurve(value.points_full) &&
    isCurve(value.points_first_half) &&
    isCurve(value.points_second_half) &&
    typeof value.sample_count_full === "number" &&
    typeof value.sample_count_first_half === "number" &&
    typeof value.sample_count_second_half === "number"
  );
}

function isSeasonality(value: unknown): value is SeasonalitySlice {
  if (!isRecord(value)) return false;
  return (
    Array.isArray(value.month) &&
    value.month.every(isCell) &&
    Array.isArray(value.trading_day_of_month) &&
    value.trading_day_of_month.every(isCell) &&
    Array.isArray(value.day_of_week) &&
    value.day_of_week.every(isCell) &&
    isCell(value.turn_of_the_month)
  );
}

function isWindow(value: unknown): value is RadarWindow {
  if (!isRecord(value)) return false;
  return (
    typeof value.id === "string" &&
    typeof value.date === "string" &&
    typeof value.end_date === "string" &&
    typeof value.asset === "string" &&
    typeof value.window_type === "string" &&
    typeof value.label_zh === "string" &&
    typeof value.detail_zh === "string" &&
    (value.classification === null || typeof value.classification === "string") &&
    isDirection(value.dominant_direction) &&
    isNullableNumber(value.win_rate) &&
    isNullableNumber(value.median_return) &&
    typeof value.countdown_days === "number" &&
    typeof value.is_quad_witching === "boolean"
  );
}

export function parseUpcoming(value: unknown): UpcomingFile | null {
  if (!hasKeys(value, UPCOMING_KEYS)) return null;
  if (!/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$/.test(String(value.generated_at))) return null;
  if (!Array.isArray(value.horizon_dates) || value.horizon_dates.length !== 15) return null;
  if (!value.horizon_dates.every((date) => typeof date === "string")) return null;
  if (!Array.isArray(value.windows) || !value.windows.every(isWindow)) return null;
  return value as unknown as UpcomingFile;
}

export function parseReport(value: unknown): RhythmReport | null {
  if (!hasKeys(value, REPORT_KEYS)) return null;
  if (!/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$/.test(String(value.generated_at))) return null;
  if (!isRecord(value.seasonality) || !isRecord(value.event_studies)) return null;
  if (!isRecord(value.methodology) || !Array.isArray(value.methodology.event_coverage)) return null;
  for (const slice of Object.values(value.seasonality)) {
    if (!isSeasonality(slice)) return null;
  }
  for (const book of Object.values(value.event_studies)) {
    if (!isRecord(book)) return null;
    for (const study of Object.values(book)) {
      if (!isStudy(study)) return null;
      if (study.event_id === "us_opex") {
        const quadCurves = [
          study.points_quad_witching_full,
          study.points_quad_witching_first_half,
          study.points_quad_witching_second_half,
        ];
        if (quadCurves.some((curve) => curve != null && !isCurve(curve))) return null;
      }
    }
  }
  return value as unknown as RhythmReport;
}
