"use client";

import { Accordion, AccordionContent, AccordionItem, AccordionTrigger } from "@/components/ui/accordion";
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { ScrollArea } from "@/components/ui/scroll-area";
import { officialHttpsUrl } from "@/lib/format";
import type { LoadState, RhythmReport } from "@/lib/types";

const PENDING = "待後端依官方來源補上，不可臆造";

const PRICE = [
  "價格取拆細及股息調整後的收市價（yfinance auto_adjust=True）。",
  "歷史區間為 2006 至 2026 年。",
  "掃描在美國收市後執行：22:00 UTC / 06:00 香港時間，星期一至星期五，亦可手動觸發 workflow_dispatch。",
  "介面讀取 public/data/rhythm_report.json 與 public/data/upcoming_14d.json。",
];

const RULES = [
  "前半段：2006–2015。後半段：2016–2026。",
  "每個資產與每個日期窗口計算對稱的多方／空方統計：多方勝率（報酬 > 0%）、空方勝率（報酬 < 0%）、平均報酬、中位報酬，以及相對主導方向的最差單期虧損。",
  "已驗證優勢（Verified Edge）：兩段主導方向相同，且兩段勝率均 ≥ 55%。",
  "新興訊號（Emerging）：前半段未達顯著（本規格預設為主導方向勝率 < 55%，最終以 API_SPEC.md 為準），但後半段勝率 ≥ 60%。",
  "衰退（Decayed）：前半段勝率 ≥ 55%，但後半段勝率 < 50%。",
  "雜訊（Noise）：其餘情況。",
];

const WINDOWS = [
  "星期：星期一至星期五的日報酬。",
  "月內交易日：TD1 至 TD21。超過 TD21 的交易日不進入熱圖。",
  "月初周轉窗口：上月最後 2 個交易日加本月首 3 個交易日。",
  "月份：1 月至 12 月的月報酬。",
  "季末窗口：3、6、9、12 月最後 5 個交易日。",
  "美國選擇權到期（US OPEX）：每月第三個星期五，追蹤 T-3 至 T，以及到期後一週 T+1 至 T+5。四巫日為 3、6、9、12 月第三個星期五的子集。",
  "香港期貨結算：每月倒數第二個香港交易日，追蹤 T-3 至 T+3，使用已核實的香港交易日曆，不用美國日曆。",
  "美國報稅前窗口：4 月 1 日至 15 日。",
  "美國稅務止蝕窗口：12 月 15 日至 31 日。",
  "美國回購靜默期（待擁有人確認）：3／6／9／12 月 16 日至 4／7／10／1 月 15 日（含首尾）。此為協調人預設，若擁有人更正，以後端設定與本段文字為準。",
];

function Paragraphs({ lines }: { lines: string[] }) {
  return (
    <div className="flex flex-col gap-2">
      {lines.map((line) => (
        <p key={line} className="text-base leading-7 text-[#EDE8DF]">
          {line}
        </p>
      ))}
    </div>
  );
}

export function MethodologyDialog({
  open,
  onOpenChange,
  onCloseAutoFocus,
  report,
}: {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  onCloseAutoFocus: (event: Event) => void;
  report: LoadState<RhythmReport>;
}) {
  const rows = report.state === "ready" ? report.data.methodology.event_coverage : [];

  return (
    <Dialog modal open={open} onOpenChange={onOpenChange}>
      <DialogContent aria-describedby="methodology-description" onCloseAutoFocus={onCloseAutoFocus}>
        <DialogHeader>
          <DialogTitle>計算方法</DialogTitle>
          <DialogDescription id="methodology-description">
            本工具只讀靜態掃描結果，不會在瀏覽器呼叫行情介面，也不會在客戶端存放金鑰。
          </DialogDescription>
        </DialogHeader>
        <ScrollArea className="mt-4 min-h-0 flex-1 pr-3">
          <Accordion type="multiple" defaultValue={["price", "regime"]}>
            <AccordionItem value="price">
              <AccordionTrigger>價格基準</AccordionTrigger>
              <AccordionContent>
                <Paragraphs lines={PRICE} />
              </AccordionContent>
            </AccordionItem>
            <AccordionItem value="regime">
              <AccordionTrigger>區間劃分與分類門檻</AccordionTrigger>
              <AccordionContent>
                <Paragraphs lines={RULES} />
              </AccordionContent>
            </AccordionItem>
            <AccordionItem value="windows">
              <AccordionTrigger>行事曆窗口</AccordionTrigger>
              <AccordionContent>
                <Paragraphs lines={WINDOWS} />
              </AccordionContent>
            </AccordionItem>
            <AccordionItem value="coverage">
              <AccordionTrigger>事件設定覆蓋範圍</AccordionTrigger>
              <AccordionContent>
                <Paragraphs
                  lines={[
                    "事件研究引擎讀取 config/events.json 的日期清單，計算 T-5 至 T+5 平均累積報酬曲線。新增事件只需改設定檔，不必改程式。",
                    "第一版應涵蓋已核實的 2006–2027 年聯儲局議息公布日，以及香港交易所假期日曆中的農曆新年休市窗口。日期必須來自官方來源，規格與介面均不臆造。",
                  ]}
                />
                <table className="mt-4 w-full table-fixed border-collapse text-left text-xs leading-5">
                  <thead>
                    <tr className="text-[#8B93A0]">
                      <th className="w-[24%] border-b border-[#2C3340] py-2 pr-2 font-medium">事件</th>
                      <th className="border-b border-[#2C3340] py-2 pr-2 font-medium">覆蓋說明</th>
                      <th className="w-[18%] border-b border-[#2C3340] py-2 pr-2 font-medium">來源</th>
                      <th className="w-[14%] border-b border-[#2C3340] py-2 font-medium">筆數</th>
                    </tr>
                  </thead>
                  <tbody>
                    {rows.map((row) => {
                      const source = officialHttpsUrl(row.source_url);
                      return (
                        <tr key={row.event_id} className="align-top text-[#EDE8DF]">
                          <td className="break-words border-b border-[#2C3340] py-2 pr-2">{row.label_zh || PENDING}</td>
                          <td className="break-words border-b border-[#2C3340] py-2 pr-2">
                            {row.coverage_note?.trim() ? row.coverage_note : PENDING}
                          </td>
                          <td className="break-words border-b border-[#2C3340] py-2 pr-2">
                            {source ? (
                              <a href={source} target="_blank" rel="noopener noreferrer" className="text-[#DE8C4A] underline">
                                官方來源
                              </a>
                            ) : (
                              PENDING
                            )}
                          </td>
                          <td className="border-b border-[#2C3340] py-2 font-mono tabular-nums">{row.event_count}</td>
                        </tr>
                      );
                    })}
                    {rows.length === 0 ? (
                      <tr>
                        <td className="py-2 text-[#8B93A0]" colSpan={4}>
                          {PENDING}
                        </td>
                      </tr>
                    ) : null}
                  </tbody>
                </table>
              </AccordionContent>
            </AccordionItem>
          </Accordion>
        </ScrollArea>
      </DialogContent>
    </Dialog>
  );
}
