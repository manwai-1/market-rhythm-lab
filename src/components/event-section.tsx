"use client";

import { useMemo, useState } from "react";
import { AlertCircle } from "lucide-react";
import { CartesianGrid, Line, LineChart, ReferenceLine, ResponsiveContainer, Tooltip as RechartsTooltip, XAxis, YAxis } from "recharts";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { Switch } from "@/components/ui/switch";
import { ToggleGroup, ToggleGroupItem } from "@/components/ui/toggle-group";
import { Well } from "@/components/well";
import { coverageLine, percentDomain, sampleCaption, selectCurve, type CurveSeries } from "@/lib/curves";
import { axisOffsetLabel, formatSignedPercent, officialHttpsUrl, tooltipOffsetLabel } from "@/lib/format";
import type { AssetTicker, EventId, EventStudy, LoadState, RhythmReport } from "@/lib/types";
import { EVENT_IDS, EVENT_LABELS } from "@/lib/types";
import { useIsMobile, useReducedMotion } from "@/lib/use-mobile";

const OFFSETS = [-5, -4, -3, -2, -1, 0, 1, 2, 3, 4, 5];

function studyCounts(study: EventStudy, quad: boolean) {
  if (quad) {
    return {
      full: study.sample_count_quad_witching_full ?? 0,
      first: study.sample_count_quad_witching_first_half ?? 0,
      second: study.sample_count_quad_witching_second_half ?? 0,
    };
  }
  return {
    full: study.sample_count_full,
    first: study.sample_count_first_half,
    second: study.sample_count_second_half,
  };
}

function Readout({
  offset,
  series,
  onClose,
}: {
  offset: number;
  series: CurveSeries[];
  onClose?: () => void;
}) {
  return (
    <Card className="p-3">
      <p className="font-mono text-xs font-medium text-[#EDE8DF]">{tooltipOffsetLabel(offset)}</p>
      <ul className="mt-1 flex flex-col gap-1">
        {series.map((item) => {
          const point = item.points.find((entry) => entry.offset === offset);
          const signed = formatSignedPercent(point?.cumulative_return);
          return (
            <li key={item.id} className="font-stat text-xs font-medium text-[#EDE8DF]">
              {item.name} {signed.text}
              {point ? ` n=${point.n}` : ""}
            </li>
          );
        })}
      </ul>
      {onClose ? (
        <Button className="mt-3 h-11 w-full" onClick={onClose}>
          關閉
        </Button>
      ) : null}
    </Card>
  );
}

export function EventSection({ report, asset }: { report: LoadState<RhythmReport>; asset: AssetTicker }) {
  const [eventId, setEventId] = useState<EventId>("fomc");
  const [overlay, setOverlay] = useState(false);
  const [quad, setQuad] = useState(false);
  const [active, setActive] = useState<number | null>(null);
  const [pinned, setPinned] = useState<number | null>(null);
  const mobile = useIsMobile();
  const reduced = useReducedMotion();

  const study = report.state === "ready" ? report.data.event_studies[asset]?.[eventId] : undefined;
  const quadOn = eventId === "us_opex" && quad;
  const selection = useMemo(() => selectCurve(study, overlay, quadOn), [study, overlay, quadOn]);

  const rows = useMemo(() => {
    return OFFSETS.map((offset) => {
      const row: Record<string, number | null> = { offset };
      if (selection.status === "ready") {
        for (const series of selection.series) {
          const point = series.points.find((entry) => entry.offset === offset);
          row[series.id] = point?.cumulative_return ?? null;
        }
      }
      return row;
    });
  }, [selection]);

  const values =
    selection.status === "ready"
      ? selection.series.flatMap((series) => series.points.map((point) => point.cumulative_return).filter((value): value is number => value != null))
      : [];
  const scale = percentDomain(values);
  const coverage = coverageLine(study?.coverage_note);
  const source = officialHttpsUrl(study?.source_url);
  const shownIndex = active ?? pinned;

  return (
    <section id="events" className="scroll-mt-24 py-20">
      <Well>
        <div className="flex flex-wrap items-baseline gap-3">
          <h2 className="text-xl font-bold tracking-tight text-[#EDE8DF] md:text-2xl md:leading-8">事件研究曲線</h2>
          <p className="font-stat text-[13px] font-medium text-[#8B93A0]">
            資產：<span className="font-mono">{asset}</span>
          </p>
        </div>

        {report.state === "loading" ? (
          <div className="mt-4">
            <p className="sr-only" role="status">
              正在載入事件研究曲線
            </p>
            <Skeleton className="h-[240px] w-full md:h-[360px]" />
          </div>
        ) : null}

        {report.state === "error" ? (
          <Alert variant="destructive" className="mt-4">
            <AlertCircle className="mt-1 h-4 w-4 shrink-0" strokeWidth={1.75} aria-hidden />
            <AlertDescription>無法讀取 rhythm_report.json。請稍後重新整理。</AlertDescription>
          </Alert>
        ) : null}

        {report.state === "ready" ? (
          <div className="mt-4">
            <div className="flex flex-col gap-3 md:flex-row md:items-center">
              <div className="min-w-0 md:flex-1">
                <ToggleGroup
                  type="single"
                  value={eventId}
                  aria-label="選擇事件"
                  data-testid="event-switcher"
                  onValueChange={(value) => {
                    if (!value) return;
                    setEventId(value as EventId);
                    setActive(null);
                    setPinned(null);
                  }}
                  className="w-full max-w-full snap-x snap-mandatory gap-2 overflow-x-auto"
                >
                  {EVENT_IDS.map((id) => (
                    <ToggleGroupItem
                      key={id}
                      value={id}
                      className="h-11 min-w-[148px] flex-1 snap-start whitespace-nowrap px-3 md:h-9"
                    >
                      {EVENT_LABELS[id]}
                    </ToggleGroupItem>
                  ))}
                </ToggleGroup>
                <p className="mt-2 text-xs text-[#8B93A0] md:hidden">左右滑動選擇事件</p>
              </div>
              <div className="flex min-h-11 shrink-0 items-center justify-between gap-3 md:min-h-0">
                <label htmlFor="overlay-switch" className="flex min-h-11 flex-1 items-center text-xs font-medium md:min-h-0 md:flex-none">
                  疊加前半段／後半段
                </label>
                <Switch id="overlay-switch" checked={overlay} onCheckedChange={setOverlay} data-testid="overlay-switch" />
              </div>
            </div>

            {eventId === "us_opex" ? (
              <div className="mt-3 flex min-h-11 items-center justify-between gap-3 md:min-h-0 md:justify-end">
                <label htmlFor="quad-switch" className="flex min-h-11 flex-1 items-center text-xs font-medium md:min-h-0 md:flex-none">
                  僅顯示四巫日
                </label>
                <Switch id="quad-switch" checked={quad} onCheckedChange={setQuad} data-testid="quad-switch" />
              </div>
            ) : null}

            {!study || selection.status === "empty" ? (
              <Alert className="mt-4" role="status">
                <AlertDescription>沒有此資產在此事件的曲線資料。</AlertDescription>
              </Alert>
            ) : null}

            {selection.status === "quad-missing" ? (
              <Alert className="mt-4" role="status">
                <AlertDescription>沒有四巫日子樣本曲線，請勿用完整 US OPEX 曲線代替。</AlertDescription>
              </Alert>
            ) : null}

            <Card className="mt-4 p-4">
              <div className="mb-3 flex flex-wrap items-center gap-4">
                {selection.status === "ready"
                  ? selection.series.map((series) => (
                      <span key={series.id} className="inline-flex items-center gap-2 text-xs text-[#8B93A0]">
                        <svg width="16" height="3" aria-hidden="true">
                          <line
                            x1="0"
                            y1="1.5"
                            x2="16"
                            y2="1.5"
                            stroke={series.color}
                            strokeWidth={series.dashed ? 1.5 : 2}
                            strokeDasharray={series.dashed ? "4 3" : undefined}
                          />
                        </svg>
                        {series.name}
                      </span>
                    ))
                  : null}
              </div>
              <p className="mb-2 text-xs text-[#8B93A0]">平均累積報酬（%）</p>
              <div
                className="h-[240px] outline-none focus-visible:ring-2 focus-visible:ring-[#DE8C4A] focus-visible:ring-offset-2 focus-visible:ring-offset-[#0A0C0F] md:h-[360px]"
                tabIndex={0}
                role="application"
                aria-label="事件研究曲線"
                data-testid="event-chart"
                onFocus={() => setActive((current) => current ?? 5)}
                onBlur={() => setActive(null)}
                onKeyDown={(event) => {
                  if (event.key !== "ArrowLeft" && event.key !== "ArrowRight") return;
                  event.preventDefault();
                  setPinned(null);
                  setActive((current) => {
                    const index = current ?? 5;
                    if (event.key === "ArrowLeft") return Math.max(0, index - 1);
                    return Math.min(OFFSETS.length - 1, index + 1);
                  });
                }}
              >
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart
                    data={rows}
                    margin={{ top: 8, right: 12, left: 0, bottom: 36 }}
                    onMouseMove={(state) => {
                      if (state?.activeTooltipIndex == null) return;
                      setActive(Number(state.activeTooltipIndex));
                    }}
                    onMouseLeave={() => setActive(null)}
                    onClick={(state) => {
                      if (state?.activeTooltipIndex == null) return;
                      setPinned(Number(state.activeTooltipIndex));
                    }}
                  >
                    <CartesianGrid stroke="#2C3340" strokeOpacity={0.6} vertical={false} />
                    <ReferenceLine y={0} stroke="#2C3340" strokeWidth={1} />
                    <XAxis
                      dataKey="offset"
                      ticks={mobile ? [-5, 0, 5] : OFFSETS}
                      tickFormatter={axisOffsetLabel}
                      tick={{ fill: "#8B93A0", fontSize: 12 }}
                      axisLine={{ stroke: "#2C3340" }}
                      tickLine={{ stroke: "#2C3340" }}
                      interval={0}
                    />
                    <YAxis
                      width={mobile ? 58 : 72}
                      domain={scale.domain}
                      ticks={scale.ticks}
                      tickFormatter={(value: number) => formatSignedPercent(value).text}
                      tick={{ fill: "#8B93A0", fontSize: 12 }}
                      axisLine={{ stroke: "#2C3340" }}
                      tickLine={false}
                    />
                    <RechartsTooltip
                      cursor={{ stroke: "rgba(237,232,223,0.4)", strokeWidth: 1 }}
                      content={() => null}
                    />
                    {selection.status === "ready"
                      ? selection.series.map((series) => (
                          <Line
                            key={series.id}
                            type="linear"
                            dataKey={series.id}
                            stroke={series.color}
                            strokeWidth={series.strokeWidth}
                            strokeDasharray={series.dashed ? "4 3" : undefined}
                            dot={false}
                            activeDot={{ r: 3, fill: series.color, stroke: "none" }}
                            connectNulls={false}
                            isAnimationActive={!reduced}
                            animationDuration={reduced ? 0 : 200}
                          />
                        ))
                      : null}
                  </LineChart>
                </ResponsiveContainer>
              </div>
              {shownIndex != null && selection.status === "ready" && !mobile ? (
                <div className="mt-3">
                  <Readout offset={OFFSETS[shownIndex] ?? 0} series={selection.series} />
                </div>
              ) : null}
              {mobile && pinned != null && selection.status === "ready" ? (
                <div className="mt-3">
                  <Readout offset={OFFSETS[pinned] ?? 0} series={selection.series} onClose={() => setPinned(null)} />
                </div>
              ) : null}
            </Card>

            {selection.status === "ready" && study ? (
              <p className="mt-3 font-stat text-[13px] font-medium text-[#8B93A0]">{sampleCaption(studyCounts(study, quadOn), overlay)}</p>
            ) : null}
            {study ? (
              <p className="mt-2 text-xs leading-5 text-[#8B93A0]">
                {coverage.text}
                {source ? (
                  <>
                    {" "}
                    <a href={source} target="_blank" rel="noopener noreferrer" className="text-[#DE8C4A] underline">
                      官方來源
                    </a>
                  </>
                ) : null}
              </p>
            ) : null}
          </div>
        ) : null}
      </Well>
    </section>
  );
}
