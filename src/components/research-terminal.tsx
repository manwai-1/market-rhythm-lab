"use client";

import { useRef, useState } from "react";
import { TooltipProvider } from "@/components/ui/tooltip";
import { EventSection } from "@/components/event-section";
import { HeatmapSection } from "@/components/heatmap-section";
import { MethodologyDialog } from "@/components/methodology-dialog";
import { RadarSection } from "@/components/radar-section";
import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import type { AssetTicker } from "@/lib/types";
import { useMarketData } from "@/lib/use-market-data";

export function ResearchTerminal() {
  const { upcoming, report } = useMarketData();
  const [asset, setAsset] = useState<AssetTicker>("SPY");
  const [open, setOpen] = useState(false);
  const opener = useRef<HTMLButtonElement | null>(null);

  return (
    <TooltipProvider delayDuration={150}>
      <SiteHeader
        upcoming={upcoming}
        report={report}
        onOpenMethodology={(trigger) => {
          opener.current = trigger;
          setOpen(true);
        }}
      />
      <main>
        <RadarSection upcoming={upcoming} />
        <HeatmapSection report={report} asset={asset} onAsset={setAsset} />
        <EventSection report={report} asset={asset} />
        <SiteFooter />
      </main>
      <MethodologyDialog
        open={open}
        report={report}
        onOpenChange={setOpen}
        onCloseAutoFocus={(event) => {
          event.preventDefault();
          opener.current?.focus();
        }}
      />
    </TooltipProvider>
  );
}
