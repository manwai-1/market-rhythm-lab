"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { TrendingDown, TrendingUp } from "lucide-react";
import { AlertCircle } from "lucide-react";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { Skeleton } from "@/components/ui/skeleton";
import { Switch } from "@/components/ui/switch";
import { ClassificationBadge } from "@/components/classification-badge";
import { Well } from "@/components/well";
import { countdownLabel, formatSignedPercent, formatWinRate, toneClass, weekdayZh } from "@/lib/format";
import { filterRadar, filterSummary, rangeCaption, windowLabel } from "@/lib/radar";
import type { LoadState, RadarWindow, UpcomingFile } from "@/lib/types";
import { cn } from "@/lib/utils";

const FOCUS =
  "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#DE8C4A] focus-visible:ring-offset-2 focus-visible:ring-offset-[#0A0C0F]";

function RadarCard({ window }: { window: RadarWindow }) {
  const median = formatSignedPercent(window.median_return);
  const win = formatWinRate(window.win_rate);
  const range = rangeCaption(window);
  const today = window.countdown_days === 0;

  return (
    <article
      tabIndex={0}
      className={cn("group relative min-w-0 rounded-lg border border-[#2C3340] bg-[#15191F] p-3", FOCUS)}
    >
      <span className="pointer-events-none absolute inset-0 rounded-lg group-hover:bg-[#DE8C4A]/10 group-active:bg-[#DE8C4A]/16" />
      <div className="relative flex min-w-0 flex-col gap-1.5">
        <div className="flex min-h-11 flex-wrap items-center justify-between gap-x-2 gap-y-0.5 md:min-h-0">
          <span className="font-mono text-sm font-semibold tabular-nums text-[#EDE8DF]">{window.asset}</span>
          <span className={cn("font-mono text-[13px] font-medium tabular-nums", today ? "text-[#DE8C4A]" : "text-[#8B93A0]")}>
            {countdownLabel(window.countdown_days)}
          </span>
        </div>
        <p className="break-words text-xs font-medium leading-4 text-[#EDE8DF]">{windowLabel(window)}</p>
        {window.detail_zh ? <p className="break-words text-xs leading-4 text-[#8B93A0]">{window.detail_zh}</p> : null}
        {range ? (
            <p className="font-mono text-[13px] font-medium tabular-nums leading-5 text-[#8B93A0]">
              {window.date}
              <wbr />–{window.end_date}
            </p>
          ) : null}
        <div className="flex flex-wrap items-center gap-1">
          <ClassificationBadge value={typeof window.classification === "string" ? window.classification : null} />
          {window.is_quad_witching ? (
            <span className="inline-flex h-5 items-center rounded-sm border border-[#DE8C4A]/50 px-1.5 text-xs font-medium text-[#DE8C4A]">
              四巫日
            </span>
          ) : null}
        </div>
        {window.dominant_direction === "Bull" ? (
          <p className="inline-flex items-center gap-1 text-xs font-medium text-[#4CB894]">
            <TrendingUp className="h-4 w-4 md:h-3.5 md:w-3.5" strokeWidth={1.75} aria-hidden />
            偏多方
          </p>
        ) : window.dominant_direction === "Bear" ? (
          <p className="inline-flex items-center gap-1 text-xs font-medium text-[#E07A6E]">
            <TrendingDown className="h-4 w-4 md:h-3.5 md:w-3.5" strokeWidth={1.75} aria-hidden />
            偏空方
          </p>
        ) : (
          <p className="text-xs font-medium text-[#8B93A0]">方向不明</p>
        )}
        <p className="break-words font-stat text-[13px] font-medium leading-5 text-[#EDE8DF]">
          勝率 {win === "—" ? <span className="text-[#8B93A0]">—</span> : win}
          <span className="text-[#8B93A0]"> · </span>
          中位報酬 <span className={toneClass(median.tone)}>{median.text}</span>
        </p>
      </div>
    </article>
  );
}

function DayHeading({ date, today }: { date: string; today: boolean }) {
  return (
    <div className="text-xs leading-4">
      <p className="font-mono font-medium tabular-nums text-[#EDE8DF]">{date}</p>
      <p className="text-[#8B93A0]">{weekdayZh(date)}</p>
      {today ? <p className="text-[#DE8C4A]">今日</p> : null}
    </div>
  );
}

export function RadarSection({ upcoming }: { upcoming: LoadState<UpcomingFile> }) {
  const [includeNoise, setIncludeNoise] = useState(false);
  const scrollerRef = useRef<HTMLDivElement>(null);
  const [overflow, setOverflow] = useState(false);

  const filtered = useMemo(() => {
    if (upcoming.state !== "ready") return null;
    return filterRadar(upcoming.data.windows, upcoming.data.horizon_dates, includeNoise);
  }, [upcoming, includeNoise]);

  useEffect(() => {
    const scroller = scrollerRef.current;
    if (!scroller) return;
    const check = () => setOverflow(scroller.scrollWidth > scroller.clientWidth + 1);
    check();
    const observer = new ResizeObserver(check);
    observer.observe(scroller);
    return () => observer.disconnect();
  }, [filtered, includeNoise, upcoming.state]);

  const byDate = useMemo(() => {
    const map = new Map<string, RadarWindow[]>();
    if (!filtered || upcoming.state !== "ready") return map;
    for (const date of upcoming.data.horizon_dates) map.set(date, []);
    for (const window of filtered.visible) {
      const list = map.get(window.date);
      if (list) list.push(window);
    }
    return map;
  }, [filtered, upcoming]);

  return (
    <section id="radar" className="scroll-mt-24 py-20">
      <Well>
        <h2 className="text-xl font-bold tracking-tight text-[#EDE8DF] md:text-2xl md:leading-8">未來14日節奏雷達</h2>
        {upcoming.state === "loading" ? (
          <div>
            <p className="sr-only" role="status">
              正在載入未來14日節奏資料
            </p>
            <div className="mt-4 grid gap-2 md:hidden">
              {Array.from({ length: 3 }, (_, index) => (
                <Skeleton key={index} className="h-28 w-full" />
              ))}
            </div>
            <div className="mt-4 hidden gap-1 md:grid md:grid-cols-[repeat(15,minmax(84px,1fr))]">
              {Array.from({ length: 15 }, (_, index) => (
                <Skeleton key={index} className="h-40 w-full" />
              ))}
            </div>
          </div>
        ) : null}

        {upcoming.state === "error" ? (
          <Alert variant="destructive" className="mt-4">
            <AlertCircle className="mt-1 h-4 w-4 shrink-0" strokeWidth={1.75} aria-hidden />
            <AlertDescription>無法讀取 upcoming_14d.json。請稍後重新整理。</AlertDescription>
          </Alert>
        ) : null}

        {upcoming.state === "ready" && filtered ? (
          <>
            <div className="mt-4 flex flex-col gap-3 md:flex-row md:items-center md:justify-between">
              <p className="text-base leading-7 text-[#EDE8DF]">預設只顯示已驗證優勢與新興訊號的偏多方／偏空方向。</p>
              <div className="flex flex-col gap-3 md:flex-row md:items-center">
                <p className="font-stat text-[13px] font-medium text-[#8B93A0]">
                  {filterSummary(filtered.visible.length, filtered.hiddenCount, includeNoise)}
                </p>
                <div className="flex min-h-11 items-center justify-between gap-3 md:min-h-8 md:justify-start">
                  <label htmlFor="include-noise" className="flex min-h-11 flex-1 items-center text-xs font-medium md:min-h-0 md:flex-none">
                    包含衰退與雜訊
                  </label>
                  <Switch
                    id="include-noise"
                    checked={includeNoise}
                    onCheckedChange={setIncludeNoise}
                    data-testid="radar-noise-switch"
                  />
                </div>
              </div>
            </div>

            {filtered.visible.length === 0 ? (
              <Alert className="mt-4" role="status">
                <AlertDescription>
                  {includeNoise
                    ? "未來14日沒有掃描到行事曆或事件窗口。"
                    : "未來14日沒有已驗證優勢或新興訊號窗口。可開啟「包含衰退與雜訊」查看其餘項目。"}
                </AlertDescription>
              </Alert>
            ) : (
              <>
                <div ref={scrollerRef} className="mt-4 hidden w-full max-w-full overflow-x-auto md:block">
                  <div className="grid w-full min-w-[2096px] grid-cols-[repeat(15,minmax(136px,1fr))] gap-1">
                    {upcoming.data.horizon_dates.map((date) => {
                      const cards = byDate.get(date) ?? [];
                      const today = date === upcoming.data.horizon_start;
                      return (
                        <div
                          key={date}
                          className={cn("flex min-w-0 flex-col gap-2 rounded-md", today && "border border-dashed border-[#DE8C4A] p-1")}
                        >
                          <DayHeading date={date} today={today} />
                          {cards.length === 0 ? (
                            <div className="flex min-h-12 items-center justify-center text-xs text-[#8B93A0]">—</div>
                          ) : (
                            <div className={cn("flex flex-col gap-2", cards.length > 3 && "max-h-[360px] overflow-y-auto")}>
                              {cards.map((window) => (
                                <RadarCard key={window.id} window={window} />
                              ))}
                            </div>
                          )}
                        </div>
                      );
                    })}
                  </div>
                </div>
                {overflow ? <p className="mt-2 hidden text-xs text-[#8B93A0] md:block">左右滑動查看其餘日期</p> : null}

                <div className="mt-4 flex flex-col gap-4 md:hidden">
                  {upcoming.data.horizon_dates.map((date) => {
                    const cards = byDate.get(date) ?? [];
                    const today = date === upcoming.data.horizon_start;
                    return (
                      <section key={date} className={cn("min-w-0", today && "rounded-md border border-dashed border-[#DE8C4A] p-2")}>
                        <div className="sticky top-[var(--header-h)] z-10 bg-[#0A0C0F] py-2">
                          <DayHeading date={date} today={today} />
                        </div>
                        {cards.length === 0 ? (
                          <div className="flex min-h-12 items-center text-xs text-[#8B93A0]">—</div>
                        ) : (
                          <div className="flex flex-col gap-2">
                            {cards.map((window) => (
                              <RadarCard key={window.id} window={window} />
                            ))}
                          </div>
                        )}
                      </section>
                    );
                  })}
                </div>
              </>
            )}
          </>
        ) : null}
      </Well>
    </section>
  );
}
