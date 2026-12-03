import type { CurvePoint, EventStudy } from "@/lib/types";

export interface CurveSeries {
  id: "full" | "first" | "second";
  name: string;
  points: CurvePoint[];
  sampleCount: number;
  color: string;
  strokeWidth: number;
  dashed: boolean;
}

export type CurveSelection =
  | { status: "empty" }
  | { status: "quad-missing" }
  | { status: "ready"; series: CurveSeries[] };

const FULL_NAME = "全樣本（2006–2026）";
const FIRST_NAME = "前半段（2006–2015）";
const SECOND_NAME = "後半段（2016–2026）";

function usable(points: CurvePoint[] | undefined, sampleCount: number | undefined): points is CurvePoint[] {
  return Boolean(points && points.length > 0 && (sampleCount ?? 0) > 0 && points.some((point) => point.cumulative_return != null));
}

function fullSeries(points: CurvePoint[], sampleCount: number): CurveSeries {
  return {
    id: "full",
    name: FULL_NAME,
    points,
    sampleCount,
    color: "#DE8C4A",
    strokeWidth: 2,
    dashed: false,
  };
}

function firstSeries(points: CurvePoint[], sampleCount: number): CurveSeries {
  return {
    id: "first",
    name: FIRST_NAME,
    points,
    sampleCount,
    color: "#8B93A0",
    strokeWidth: 1.5,
    dashed: true,
  };
}

function secondSeries(points: CurvePoint[], sampleCount: number): CurveSeries {
  return {
    id: "second",
    name: SECOND_NAME,
    points,
    sampleCount,
    color: "#DE8C4A",
    strokeWidth: 2,
    dashed: false,
  };
}

/**
 * Quad Witching reads only points_quad_witching_*. It never copies points_full.
 */
export function selectCurve(study: EventStudy | null | undefined, overlay: boolean, quad: boolean): CurveSelection {
  if (!study) return { status: "empty" };

  if (quad) {
    const points = study.points_quad_witching_full;
    const first = study.points_quad_witching_first_half;
    const second = study.points_quad_witching_second_half;
    if (!usable(points, study.sample_count_quad_witching_full) || !first || !second) {
      return { status: "quad-missing" };
    }
    if (!overlay) {
      return {
        status: "ready",
        series: [fullSeries(points, study.sample_count_quad_witching_full ?? 0)],
      };
    }
    return {
      status: "ready",
      series: [
        firstSeries(first, study.sample_count_quad_witching_first_half ?? 0),
        secondSeries(second, study.sample_count_quad_witching_second_half ?? 0),
      ],
    };
  }

  if (!usable(study.points_full, study.sample_count_full)) return { status: "empty" };
  if (!overlay) return { status: "ready", series: [fullSeries(study.points_full, study.sample_count_full)] };
  return {
    status: "ready",
    series: [
      firstSeries(study.points_first_half, study.sample_count_first_half),
      secondSeries(study.points_second_half, study.sample_count_second_half),
    ],
  };
}

export function sampleCaption(
  counts: { full: number; first: number; second: number },
  overlay: boolean,
): string {
  if (!overlay) return `事件次數：全樣本 n=${counts.full}`;
  return `事件次數：全樣本 n=${counts.full} 前半段 n=${counts.first} · 後半段 n=${counts.second}`;
}

export function percentDomain(values: number[]): { domain: [number, number]; ticks: number[] } {
  const finite = values.filter((value) => Number.isFinite(value));
  const min = finite.length ? Math.min(0, ...finite) : -0.01;
  const max = finite.length ? Math.max(0, ...finite) : 0.01;
  let minTick = Math.floor(min * 100) / 100;
  let maxTick = Math.ceil(max * 100) / 100;
  if (minTick === maxTick) {
    minTick -= 0.01;
    maxTick += 0.01;
  }
  const ticks: number[] = [];
  const start = Math.round(minTick * 100);
  const end = Math.round(maxTick * 100);
  for (let percent = start; percent <= end; percent += 1) ticks.push(percent / 100);
  return { domain: [minTick, maxTick], ticks };
}

export function coverageLine(note: string | null | undefined): { pending: boolean; text: string } {
  if (!note || !note.trim()) {
    return { pending: true, text: "事件日期與來源待後端依官方資料寫入，本頁不臆造日期。" };
  }
  return { pending: false, text: `資料覆蓋：${note}` };
}
