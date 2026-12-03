import type { HalfStats, StatCell } from "@/lib/types";
import { directionLabel, formatSignedPercent, formatWinRate } from "@/lib/format";

export type HeatStep =
  | "bear4"
  | "bear3"
  | "bear2"
  | "bear1"
  | "zero"
  | "bull1"
  | "bull2"
  | "bull3"
  | "bull4"
  | "empty";

export const HEAT_FILLS: Record<HeatStep, string> = {
  bear4: "#8D4A45",
  bear3: "#6F3E3B",
  bear2: "#513232",
  bear1: "#37272A",
  zero: "#15191F",
  bull1: "#1C312F",
  bull2: "#22443C",
  bull3: "#29594B",
  bull4: "#2F6E59",
  empty: "#15191F",
};

export const HEAT_LEGEND: { step: HeatStep; fill: string }[] = [
  { step: "bear4", fill: HEAT_FILLS.bear4 },
  { step: "bear3", fill: HEAT_FILLS.bear3 },
  { step: "bear2", fill: HEAT_FILLS.bear2 },
  { step: "bear1", fill: HEAT_FILLS.bear1 },
  { step: "zero", fill: HEAT_FILLS.zero },
  { step: "bull1", fill: HEAT_FILLS.bull1 },
  { step: "bull2", fill: HEAT_FILLS.bull2 },
  { step: "bull3", fill: HEAT_FILLS.bull3 },
  { step: "bull4", fill: HEAT_FILLS.bull4 },
];

/** Bins are percentages of the decimal-ratio mean. Empty and exact zero share the zero fill. */
export function heatStep(mean: number | null | undefined, sampleCount: number | null | undefined): HeatStep {
  if (sampleCount == null || sampleCount <= 0 || mean == null || !Number.isFinite(mean)) return "empty";
  const percent = mean * 100;
  if (percent === 0) return "zero";
  if (percent <= -0.6) return "bear4";
  if (percent <= -0.35) return "bear3";
  if (percent <= -0.15) return "bear2";
  if (percent < 0) return "bear1";
  if (percent < 0.15) return "bull1";
  if (percent < 0.35) return "bull2";
  if (percent < 0.6) return "bull3";
  return "bull4";
}

export function isInsufficient(cell: StatCell | null | undefined): boolean {
  if (!cell) return true;
  return cell.sample_count <= 0 || cell.mean_return == null;
}

export function halfLine(label: string, half: HalfStats | null | undefined): string {
  if (!half) {
    return `${label}：—`;
  }
  const direction = directionLabel(half.dominant_direction);
  return `${label}：${direction} · 勝率 ${formatWinRate(half.win_rate)} · 平均 ${formatSignedPercent(half.mean_return).text} · 中位 ${formatSignedPercent(half.median_return).text} · 最差單期 ${formatSignedPercent(half.worst_loss).text} · n=${half.sample_count}`;
}

export function fullSampleLine(cell: StatCell | null | undefined): string {
  if (!cell) return "全樣本（2006–2026）：平均 — · 中位 — · n=—";
  return `全樣本（2006–2026）：平均 ${formatSignedPercent(cell.mean_return).text} · 中位 ${formatSignedPercent(cell.median_return).text} · n=${cell.sample_count}`;
}

const CLASS_VISIBLE: Record<string, string> = {
  "Verified Edge": "已驗證優勢",
  Emerging: "新興訊號",
  Decayed: "衰退",
  Noise: "雜訊",
};

export function classificationVisible(value: string | null | undefined): string {
  if (value && CLASS_VISIBLE[value]) return CLASS_VISIBLE[value];
  if (value == null) return "雜訊";
  return "雜訊";
}

export function classificationLine(cell: StatCell | null | undefined): string {
  if (!cell || isInsufficient(cell)) return "樣本不足，無法分類。";
  return `分類：${classificationVisible(cell.classification)}`;
}
