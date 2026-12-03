"use client";

import { useEffect, useState } from "react";
import type { LoadState, RhythmReport, UpcomingFile } from "@/lib/types";
import { parseReport, parseUpcoming } from "@/lib/validate";

async function loadJson<T>(url: string, parse: (value: unknown) => T | null, signal: AbortSignal): Promise<LoadState<T>> {
  try {
    const response = await fetch(url, { signal, cache: "no-store" });
    if (!response.ok) return { state: "error" };
    const payload: unknown = await response.json();
    const data = parse(payload);
    return data ? { state: "ready", data } : { state: "error" };
  } catch (error) {
    if (error instanceof DOMException && error.name === "AbortError") return { state: "loading" };
    return { state: "error" };
  }
}

export function useMarketData() {
  const [upcoming, setUpcoming] = useState<LoadState<UpcomingFile>>({ state: "loading" });
  const [report, setReport] = useState<LoadState<RhythmReport>>({ state: "loading" });

  useEffect(() => {
    const controller = new AbortController();
    void loadJson("/data/upcoming_14d.json", parseUpcoming, controller.signal).then((result) => {
      if (!controller.signal.aborted) setUpcoming(result);
    });
    void loadJson("/data/rhythm_report.json", parseReport, controller.signal).then((result) => {
      if (!controller.signal.aborted) setReport(result);
    });
    return () => controller.abort();
  }, []);

  return { upcoming, report };
}
