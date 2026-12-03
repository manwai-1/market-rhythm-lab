"use client";

import { useEffect, useRef } from "react";
import { BookOpen } from "lucide-react";
import { Button } from "@/components/ui/button";
import { WordmarkMark } from "@/components/wordmark";
import { formatHkt } from "@/lib/format";
import type { LoadState, RhythmReport, UpcomingFile } from "@/lib/types";

function timestampText(upcoming: LoadState<UpcomingFile>, report: LoadState<RhythmReport>): { text: string; dateTime?: string } {
  if (upcoming.state === "loading" || report.state === "loading") {
    return { text: "最近產生：載入中" };
  }
  const candidates: string[] = [];
  if (upcoming.state === "ready") candidates.push(upcoming.data.generated_at);
  if (report.state === "ready") candidates.push(report.data.generated_at);
  for (const raw of candidates) {
    const hkt = formatHkt(raw);
    if (hkt) return { text: `最近產生：${hkt} 香港時間`, dateTime: raw };
  }
  return { text: "最近產生：無法讀取" };
}

export function SiteHeader({
  upcoming,
  report,
  onOpenMethodology,
}: {
  upcoming: LoadState<UpcomingFile>;
  report: LoadState<RhythmReport>;
  onOpenMethodology: (trigger: HTMLButtonElement) => void;
}) {
  const headerRef = useRef<HTMLElement>(null);
  const stamp = timestampText(upcoming, report);

  useEffect(() => {
    const header = headerRef.current;
    if (!header) return;
    const apply = () => {
      document.documentElement.style.setProperty("--header-h", `${header.offsetHeight}px`);
    };
    apply();
    const observer = new ResizeObserver(apply);
    observer.observe(header);
    return () => observer.disconnect();
  }, [stamp.text]);

  return (
    <header ref={headerRef} className="sticky top-0 z-20 border-b border-[#2C3340] bg-[#0A0C0F] md:h-16">
      <div className="mx-auto flex h-full w-full max-w-[1440px] flex-wrap items-center px-4 md:flex-nowrap md:px-8">
        <div className="flex h-14 min-w-0 flex-1 items-center gap-2 md:h-16">
          <WordmarkMark />
          <div className="min-w-0">
            <h1 className="text-lg font-semibold leading-6 tracking-tight text-[#EDE8DF] md:text-xl md:leading-7">
              Market Rhythm Lab
            </h1>
            <p className="hidden text-[13px] leading-5 text-[#8B93A0] md:block">市場節奏研究室</p>
          </div>
        </div>
        <Button
          size="icon"
          className="md:hidden"
          aria-label="計算方法"
          onClick={(event) => onOpenMethodology(event.currentTarget)}
        >
          <BookOpen className="h-5 w-5" strokeWidth={1.75} />
        </Button>
        <div className="hidden items-center gap-4 md:flex">
          <time dateTime={stamp.dateTime} className="font-mono text-[13px] font-medium tabular-nums text-[#8B93A0]">
            {stamp.text}
          </time>
          <Button className="h-9 px-[14px]" onClick={(event) => onOpenMethodology(event.currentTarget)}>
            計算方法
          </Button>
        </div>
        <div className="basis-full pb-2 pt-2 md:hidden">
          <p className="text-[13px] leading-5 text-[#8B93A0]">市場節奏研究室</p>
          <time dateTime={stamp.dateTime} className="mt-0 block font-mono text-[13px] font-medium tabular-nums text-[#8B93A0]">
            {stamp.text}
          </time>
        </div>
      </div>
    </header>
  );
}
