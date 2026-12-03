import { readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";
import { sampleCaption, selectCurve } from "@/lib/curves";
import { countdownLabel, formatHkt, formatSignedPercent, formatWinRate, weekdayZh } from "@/lib/format";
import { heatStep } from "@/lib/heatmap";
import { filterRadar, filterSummary } from "@/lib/radar";
import type { EventStudy, RadarWindow } from "@/lib/types";
import { parseReport, parseUpcoming } from "@/lib/validate";

describe("committed JSON contract", () => {
  const upcoming = JSON.parse(readFileSync("public/data/upcoming_14d.json", "utf8")) as unknown;
  const report = JSON.parse(readFileSync("public/data/rhythm_report.json", "utf8")) as unknown;

  it("accepts the scanner files", () => {
    expect(parseUpcoming(upcoming)).not.toBeNull();
    expect(parseReport(report)).not.toBeNull();
  });

  it("rejects a missing top-level key", () => {
    const parsed = parseUpcoming(upcoming);
    expect(parsed).not.toBeNull();
    if (!parsed) return;
    const broken = { ...parsed };
    delete (broken as { generated_at?: string }).generated_at;
    expect(parseUpcoming(broken)).toBeNull();
  });
});

describe("format", () => {
  it("renders Hong Kong time from UTC", () => {
    expect(formatHkt("2026-12-03T07:48:40Z")).toBe("2026-12-03 15:48");
    expect(formatHkt("2016-03-15T22:00:00Z")).toBe("2016-03-16 06:00");
  });

  it("keeps ratios above 1 as ratios and uses a minus sign", () => {
    expect(formatSignedPercent(0.015)).toEqual({ text: "+1.50%", tone: "bull" });
    expect(formatSignedPercent(1.5).text).toBe("+150.00%");
    expect(formatSignedPercent(-0.008).text).toBe("\u22120.80%");
    expect(formatSignedPercent(0)).toEqual({ text: "0.00%", tone: "flat" });
    expect(formatSignedPercent(null).text).toBe("—");
  });

  it("formats win rate to one decimal", () => {
    expect(formatWinRate(0.5581854043)).toBe("55.8%");
    expect(formatWinRate(null)).toBe("—");
  });

  it("names weekdays and countdowns", () => {
    expect(weekdayZh("2026-12-03")).toBe("星期四");
    expect(countdownLabel(0)).toBe("今日");
    expect(countdownLabel(1)).toBe("明日");
    expect(countdownLabel(4)).toBe("尚餘 4 日");
  });
});

describe("heatmap bins", () => {
  it("uses the nine percent edges", () => {
    expect(heatStep(-0.006, 10)).toBe("bear4");
    expect(heatStep(-0.0059, 10)).toBe("bear3");
    expect(heatStep(-0.0035, 10)).toBe("bear3");
    expect(heatStep(-0.0015, 10)).toBe("bear2");
    expect(heatStep(-0.0014, 10)).toBe("bear1");
    expect(heatStep(0, 10)).toBe("zero");
    expect(heatStep(0.001, 10)).toBe("bull1");
    expect(heatStep(0.0015, 10)).toBe("bull2");
    expect(heatStep(0.0035, 10)).toBe("bull3");
    expect(heatStep(0.006, 10)).toBe("bull4");
    expect(heatStep(null, 0)).toBe("empty");
    expect(heatStep(0.01, 0)).toBe("empty");
  });
});

describe("radar filter", () => {
  const horizon = ["2026-12-03"];
  const windows: RadarWindow[] = [
    windowRow("a", "Verified Edge"),
    windowRow("b", "Emerging"),
    windowRow("c", "Decayed"),
    windowRow("d", "Noise"),
    windowRow("e", "Unknown"),
    windowRow("f", null),
    { ...windowRow("g", "Verified Edge"), date: "2020-01-01" },
  ];

  it("hides decayed, noise, unknown, and null until the toggle", () => {
    const hidden = filterRadar(windows, horizon, false);
    expect(hidden.visible.map((item) => item.id)).toEqual(["a", "b"]);
    expect(hidden.hiddenCount).toBe(4);
    expect(filterSummary(2, 4, false)).toBe("顯示 2 項，已隱藏 4 項衰退／雜訊");
    const shown = filterRadar(windows, horizon, true);
    expect(shown.visible).toHaveLength(6);
    expect(filterSummary(6, 4, true)).toBe("顯示 6 項");
  });
});

describe("event curves", () => {
  const study = {
    event_id: "us_opex",
    points_full: offsets(0.01),
    points_first_half: offsets(0.02),
    points_second_half: offsets(0.03),
    sample_count_full: 10,
    sample_count_first_half: 4,
    sample_count_second_half: 6,
    points_quad_witching_full: offsets(0.05),
    points_quad_witching_first_half: offsets(0.06),
    points_quad_witching_second_half: offsets(0.07),
    sample_count_quad_witching_full: 3,
    sample_count_quad_witching_first_half: 1,
    sample_count_quad_witching_second_half: 2,
  } as EventStudy;

  it("plots the stored quad series and never the full OPEX curve", () => {
    const selected = selectCurve(study, false, true);
    expect(selected.status).toBe("ready");
    if (selected.status !== "ready") return;
    expect(selected.series[0]?.points[0]?.cumulative_return).toBe(0.05);
    expect(selected.series[0]?.points[0]?.cumulative_return).not.toBe(0.01);
    expect(sampleCaption({ full: 3, first: 1, second: 2 }, false)).toBe("事件次數：全樣本 n=3");
    expect(sampleCaption({ full: 176, first: 86, second: 90 }, true)).toBe("事件次數：前半段 n=86 · 後半段 n=90");
    expect(sampleCaption({ full: 83, first: 40, second: 43 }, true)).toBe("事件次數：前半段 n=40 · 後半段 n=43");
  });

  it("refuses to approximate a missing quad series", () => {
    const missing = { ...study, points_quad_witching_full: undefined, sample_count_quad_witching_full: 0 };
    expect(selectCurve(missing, false, true).status).toBe("quad-missing");
    expect(selectCurve({ ...study, sample_count_full: 0 }, false, false).status).toBe("empty");
  });

  it("hides the full-sample line while the overlay is on", () => {
    const selected = selectCurve(study, true, false);
    expect(selected.status).toBe("ready");
    if (selected.status !== "ready") return;
    expect(selected.series.map((series) => series.id)).toEqual(["first", "second"]);
    expect(selected.series[0]?.dashed).toBe(true);
    expect(selected.series[1]?.dashed).toBe(false);
  });
});

function offsets(value: number) {
  return Array.from({ length: 11 }, (_, index) => ({
    offset: index - 5,
    cumulative_return: value,
    n: 3,
  }));
}

function windowRow(id: string, classification: string | null): RadarWindow {
  return {
    id,
    date: "2026-12-03",
    span_start: "2026-12-03",
    end_date: "2026-12-03",
    asset: "SPY",
    window_type: "fomc",
    bucket: "fomc",
    label_zh: "聯儲局議息（FOMC）",
    detail_zh: "FOMC",
    classification,
    dominant_direction: "Bull",
    win_rate: 0.55,
    median_return: 0.01,
    mean_return: 0.01,
    countdown_days: 0,
    sample_count: 10,
    stats_scope: "full",
    is_quad_witching: false,
  };
}
