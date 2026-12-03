"use client";

import { useEffect, useRef, useState, type KeyboardEvent } from "react";
import { AlertCircle } from "lucide-react";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Popover, PopoverClose, PopoverContent, PopoverTrigger } from "@/components/ui/popover";
import { Skeleton } from "@/components/ui/skeleton";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { ToggleGroup, ToggleGroupItem } from "@/components/ui/toggle-group";
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip";
import { CellStats } from "@/components/cell-stats";
import { Well } from "@/components/well";
import { formatSignedPercent } from "@/lib/format";
import { HEAT_FILLS, HEAT_LEGEND, heatStep, isInsufficient } from "@/lib/heatmap";
import type { AssetTicker, LoadState, RhythmReport, StatCell } from "@/lib/types";
import { ASSET_OPTIONS } from "@/lib/types";
import { useIsMobile } from "@/lib/use-mobile";
import { cn } from "@/lib/utils";

const DOW_CAPTIONS = ["星期一", "星期二", "星期三", "星期四", "星期五"];

function cellValue(cell: StatCell | undefined) {
  if (!cell || isInsufficient(cell)) return { text: "—", className: "text-[#8B93A0]" };
  const signed = formatSignedPercent(cell.mean_return);
  if (heatStep(cell.mean_return, cell.sample_count) === "zero" || signed.tone === "flat") {
    return { text: signed.text, className: "text-[#8B93A0]" };
  }
  return { text: signed.text, className: "text-[#EDE8DF]" };
}

function captionClass(cell: StatCell | undefined): string {
  if (!cell || isInsufficient(cell) || heatStep(cell.mean_return, cell.sample_count) === "zero") return "text-[#8B93A0]";
  return "text-[#EDE8DF]";
}

function HeatCell({
  cell,
  caption,
  mobileCaption,
  accessibleName,
  asset,
  index,
  active,
  columns,
  count,
  onActivate,
  register,
  mobile,
  minHeight,
  inline,
}: {
  cell: StatCell | undefined;
  caption: string;
  mobileCaption?: string;
  accessibleName: string;
  asset: string;
  index: number;
  active: number;
  columns: number;
  count: number;
  onActivate: (index: number) => void;
  register: (index: number, node: HTMLButtonElement | null) => void;
  mobile: boolean;
  minHeight: string;
  inline?: boolean;
}) {
  const buttonRef = useRef<HTMLButtonElement>(null);
  const value = cellValue(cell);
  const fill = HEAT_FILLS[cell ? heatStep(cell.mean_return, cell.sample_count) : "empty"];
  const verified = cell?.classification === "Verified Edge" && !isInsufficient(cell);

  function onKeyDown(event: KeyboardEvent<HTMLButtonElement>) {
    const column = index % columns;
    const row = Math.floor(index / columns);
    const rowCount = Math.ceil(count / columns);
    let next: number | null = null;
    if (event.key === "ArrowRight" && column < columns - 1 && index + 1 < count) next = index + 1;
    else if (event.key === "ArrowLeft" && column > 0) next = index - 1;
    else if (event.key === "ArrowDown" && row < rowCount - 1 && index + columns < count) next = index + columns;
    else if (event.key === "ArrowUp" && row > 0) next = index - columns;
    else if (event.key === "Home") next = 0;
    else if (event.key === "End") next = count - 1;
    if (next == null) return;
    event.preventDefault();
    onActivate(next);
  }

  const button = (
    <Button
      ref={(node) => {
        buttonRef.current = node;
        register(index, node);
      }}
      variant="ghost"
      size="cell"
      tabIndex={active === index ? 0 : -1}
      aria-label={accessibleName}
      onKeyDown={onKeyDown}
      onFocus={() => onActivate(index)}
      className={cn(
        "group relative min-w-0 border border-[#2C3340]",
        minHeight,
        verified && "border-t-2 border-t-[#DE8C4A]",
        inline ? "flex-row items-center justify-between" : "flex-col items-start justify-between",
      )}
      style={{ backgroundColor: fill }}
    >
      <span className="pointer-events-none absolute inset-0 rounded-sm group-hover:bg-[#DE8C4A]/10 group-active:bg-[#DE8C4A]/16" />
      <span className={cn("relative text-xs font-medium", captionClass(cell))}>
        {mobile && mobileCaption ? (
          <>
            <span className="md:hidden">{mobileCaption}</span>
            <span className="hidden md:inline">{caption}</span>
          </>
        ) : (
          caption
        )}
      </span>
      <span className={cn("relative font-mono text-[11px] font-medium tabular-nums leading-[14px] md:text-xs md:leading-4", value.className)}>
        {value.text}
      </span>
    </Button>
  );

  const title = `${asset} · ${accessibleName}`;
  if (!cell) return button;

  if (mobile) {
    return (
      <Popover>
        <PopoverTrigger asChild>{button}</PopoverTrigger>
        <PopoverContent>
          <p className="text-xs font-medium text-[#EDE8DF]">{title}</p>
          <div className="mt-2">
            <CellStats cell={cell} />
          </div>
          <PopoverClose asChild>
            <Button className="mt-3 h-11 w-full">關閉</Button>
          </PopoverClose>
        </PopoverContent>
      </Popover>
    );
  }

  return (
    <Tooltip>
      <TooltipTrigger asChild>{button}</TooltipTrigger>
      <TooltipContent>
        <p className="font-medium">{title}</p>
        <div className="mt-1">
          <CellStats cell={cell} />
        </div>
      </TooltipContent>
    </Tooltip>
  );
}

function Grid({
  cells,
  captions,
  mobileCaptions,
  names,
  columnsClass,
  columns,
  mobileColumns,
  minHeight,
  asset,
  inline,
}: {
  cells: StatCell[];
  captions: string[];
  mobileCaptions?: string[];
  names: string[];
  columnsClass: string;
  columns: number;
  mobileColumns?: number;
  minHeight: string;
  asset: string;
  inline?: boolean;
}) {
  const mobile = useIsMobile();
  const [active, setActive] = useState(0);
  const refs = useRef<Array<HTMLButtonElement | null>>([]);
  const count = Math.max(cells.length, captions.length);
  const columnCount = mobile ? (mobileColumns ?? (inline ? 1 : columns)) : columns;

  useEffect(() => {
    setActive(0);
  }, [asset, columnCount, count]);

  function move(next: number) {
    setActive(next);
    refs.current[next]?.focus();
  }

  return (
    <div role="grid" className={cn("grid gap-[2px]", columnsClass)}>
      {captions.map((caption, index) => (
        <HeatCell
          key={names[index] ?? caption}
          cell={cells[index]}
          caption={caption}
          mobileCaption={mobileCaptions?.[index]}
          accessibleName={names[index] ?? caption}
          asset={asset}
          index={index}
          active={active}
          columns={columnCount}
          count={count}
          onActivate={move}
          register={(cellIndex, node) => {
            refs.current[cellIndex] = node;
          }}
          mobile={mobile}
          minHeight={minHeight}
          inline={inline && mobile}
        />
      ))}
    </div>
  );
}

export function HeatmapSection({
  report,
  asset,
  onAsset,
}: {
  report: LoadState<RhythmReport>;
  asset: AssetTicker;
  onAsset: (asset: AssetTicker) => void;
}) {
  const slice = report.state === "ready" ? report.data.seasonality[asset] : undefined;

  return (
    <section id="seasonality" className="scroll-mt-24 py-20">
      <Well>
        <div>
          <ToggleGroup
            type="single"
            value={asset}
            onValueChange={(value) => {
              if (value) onAsset(value as AssetTicker);
            }}
            aria-label="選擇資產"
            data-testid="asset-switcher"
            className="w-full max-w-full snap-x snap-mandatory gap-2 overflow-x-auto"
          >
            {ASSET_OPTIONS.map((option) => (
              <ToggleGroupItem
                key={option.ticker}
                value={option.ticker}
                className="h-12 min-w-[120px] flex-1 snap-start flex-col gap-0 px-2 md:min-w-0"
              >
                <span className="font-mono text-sm font-semibold tabular-nums">{option.ticker}</span>
                <span className="text-xs font-medium text-[#8B93A0] [[data-state=on]_&]:text-[#0A0C0F]">
                  {option.hint}
                </span>
              </ToggleGroupItem>
            ))}
          </ToggleGroup>
          <p className="mt-2 text-xs text-[#8B93A0] md:hidden">左右滑動選擇資產</p>
        </div>

        <div className="mt-6 flex flex-wrap items-baseline gap-3">
          <h2 className="text-xl font-bold tracking-tight text-[#EDE8DF] md:text-2xl md:leading-8">季節性熱圖</h2>
          <p className="font-stat text-[13px] font-medium text-[#8B93A0]">
            資產：<span className="font-mono">{asset}</span>
          </p>
        </div>

        {report.state === "loading" ? (
          <div className="mt-4">
            <p className="sr-only" role="status">
              正在載入季節性熱圖
            </p>
            <div className="grid grid-cols-3 gap-[2px] md:grid-cols-4">
              {Array.from({ length: 12 }, (_, index) => (
                <Skeleton key={index} className="h-16 md:h-[72px]" />
              ))}
            </div>
          </div>
        ) : null}

        {report.state === "error" ? (
          <Alert variant="destructive" className="mt-4">
            <AlertCircle className="mt-1 h-4 w-4 shrink-0" strokeWidth={1.75} aria-hidden />
            <AlertDescription>無法讀取 rhythm_report.json。請稍後重新整理。</AlertDescription>
          </Alert>
        ) : null}

        {report.state === "ready" && !slice ? (
          <Alert className="mt-4" role="status">
            <AlertDescription>沒有此資產的季節性資料。</AlertDescription>
          </Alert>
        ) : null}

        {report.state === "ready" && slice ? (
          <Tabs defaultValue="month" className="mt-4">
            <TabsList aria-label="季節性熱圖視圖">
              <TabsTrigger value="month" aria-label="月份（Month）">
                月份
              </TabsTrigger>
              <TabsTrigger value="tdom" aria-label="月內交易日（Trading Day of Month）">
                月內交易日
              </TabsTrigger>
              <TabsTrigger value="dow" aria-label="星期（Day of Week）">
                星期
              </TabsTrigger>
            </TabsList>
            <TabsContent value="month">
              <Grid
                cells={slice.month}
                captions={Array.from({ length: 12 }, (_, index) => `${index + 1}月`)}
                names={Array.from({ length: 12 }, (_, index) => `${index + 1}月`)}
                columnsClass="grid-cols-3 md:grid-cols-4"
                columns={4}
                mobileColumns={3}
                minHeight="min-h-14 md:min-h-[72px]"
                asset={asset}
              />
            </TabsContent>
            <TabsContent value="tdom">
              <Grid
                cells={slice.trading_day_of_month}
                captions={Array.from({ length: 21 }, (_, index) => `TD${index + 1}`)}
                mobileCaptions={Array.from({ length: 21 }, (_, index) => String(index + 1))}
                names={Array.from({ length: 21 }, (_, index) => `TD${index + 1}`)}
                columnsClass="grid-cols-7"
                columns={7}
                minHeight="min-h-11 md:min-h-16"
                asset={asset}
              />
              <Card className="mt-4">
                <CardHeader className="p-4 md:p-6">
                  <CardTitle className="text-base font-bold tracking-tight md:text-xl">月初周轉窗口（Turn-of-the-Month）</CardTitle>
                </CardHeader>
                <CardContent className="p-4 pt-0 md:p-6 md:pt-0">
                  <p className="text-base leading-7">上月最後2個交易日加本月首3個交易日。</p>
                  <div className="mt-3">
                    <CellStats cell={slice.turn_of_the_month} />
                  </div>
                </CardContent>
              </Card>
            </TabsContent>
            <TabsContent value="dow">
              <Grid
                cells={slice.day_of_week}
                captions={DOW_CAPTIONS}
                names={DOW_CAPTIONS}
                columnsClass="grid-cols-1 md:grid-cols-5"
                columns={5}
                minHeight="min-h-11 md:min-h-[88px]"
                asset={asset}
                inline
              />
            </TabsContent>
          </Tabs>
        ) : null}

        {report.state === "ready" && slice ? (
          <div className="mt-4 flex flex-wrap items-center gap-2">
            <span className="text-xs text-[#8B93A0]">較低平均報酬</span>
            <div className="flex gap-[2px]" aria-hidden>
              {HEAT_LEGEND.map((swatch) => (
                <span
                  key={swatch.step}
                  className="h-3 w-4 rounded-sm border border-[#2C3340]"
                  style={{ backgroundColor: swatch.fill }}
                />
              ))}
            </div>
            <span className="text-xs text-[#8B93A0]">較高平均報酬</span>
          </div>
        ) : null}
      </Well>
    </section>
  );
}
