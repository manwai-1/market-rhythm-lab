import type { RadarWindow } from "@/lib/types";
import { WINDOW_LABELS } from "@/lib/types";

const QUALITY = new Set(["Verified Edge", "Emerging"]);

export function isQualityClassification(value: string | null | undefined): boolean {
  return value != null && QUALITY.has(value);
}

export function windowLabel(window: Pick<RadarWindow, "label_zh" | "window_type">): string {
  if (window.label_zh && window.label_zh.trim()) return window.label_zh;
  return WINDOW_LABELS[window.window_type] ?? window.window_type;
}

export interface RadarFilter {
  visible: RadarWindow[];
  hiddenCount: number;
}

export function filterRadar(windows: RadarWindow[], horizonDates: readonly string[], includeNoise: boolean): RadarFilter {
  const horizon = new Set(horizonDates);
  const inHorizon = windows.filter((window) => horizon.has(window.date));
  const hidden = inHorizon.filter((window) => !isQualityClassification(window.classification));
  const visible = includeNoise ? inHorizon : inHorizon.filter((window) => isQualityClassification(window.classification));
  return { visible, hiddenCount: hidden.length };
}

export function filterSummary(visibleCount: number, hiddenCount: number, includeNoise: boolean): string {
  if (includeNoise || hiddenCount === 0) return `顯示 ${visibleCount} 項`;
  return `顯示 ${visibleCount} 項，已隱藏 ${hiddenCount} 項衰退／雜訊`;
}

export function rangeCaption(window: Pick<RadarWindow, "date" | "end_date" | "detail_zh">): string | null {
  if (!window.end_date || window.end_date === window.date) return null;
  if (window.detail_zh && window.detail_zh.includes(window.end_date)) return null;
  return `${window.date}–${window.end_date}`;
}
