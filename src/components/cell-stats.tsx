import type { StatCell } from "@/lib/types";
import { classificationVisible, fullSampleLine, halfLine, isInsufficient } from "@/lib/heatmap";

export function CellStats({ cell }: { cell: StatCell }) {
  const insufficient = isInsufficient(cell);
  return (
    <div className="flex flex-col gap-1 text-xs leading-5 text-[#EDE8DF]">
      {insufficient ? <p>樣本不足，無法分類。</p> : null}
      <p className="font-stat font-medium">{fullSampleLine(cell)}</p>
      <p className="font-stat font-medium">{halfLine("前半段（2006–2015）", cell.first_half)}</p>
      <p className="font-stat font-medium">{halfLine("後半段（2016–2026）", cell.second_half)}</p>
      {insufficient ? null : <p>分類：{classificationVisible(cell.classification)}</p>}
    </div>
  );
}
