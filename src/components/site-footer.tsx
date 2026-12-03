import { Separator } from "@/components/ui/separator";
import { Well } from "@/components/well";

export function SiteFooter() {
  return (
    <footer className="scroll-mt-24 py-20">
      <Well>
        <Separator />
        <div className="max-w-prose pt-6 text-xs leading-5 text-[#8B93A0]">
          <p>資料為經拆細及股息調整後的收市價，由離線掃描寫入靜態 JSON，並非投資建議，亦非即時報價。</p>
          <p className="mt-3">
            聯儲局議息日與香港交易所假期日期須由後端依官方來源寫入設定檔；本頁若未顯示來源，即表示尚未寫入，而不是可以用推估日期代替。
          </p>
          <p className="mt-3">Market Rhythm Lab</p>
        </div>
      </Well>
    </footer>
  );
}
