import { ArrowUpRight, BadgeCheck, CircleDashed, Undo2, type LucideIcon } from "lucide-react";
import { Badge } from "@/components/ui/badge";

const META: Record<string, { visible: string; name: string; className: string; Icon: LucideIcon }> = {
  "Verified Edge": {
    visible: "已驗證優勢",
    name: "已驗證優勢（Verified Edge）",
    className: "border-[#DE8C4A]/50 text-[#DE8C4A]",
    Icon: BadgeCheck,
  },
  Emerging: {
    visible: "新興訊號",
    name: "新興訊號（Emerging）",
    className: "border-[#EDE8DF]/50 text-[#EDE8DF]",
    Icon: ArrowUpRight,
  },
  Decayed: {
    visible: "衰退",
    name: "衰退（Decayed）",
    className: "border-[#E07A6E]/50 text-[#E07A6E]",
    Icon: Undo2,
  },
  Noise: {
    visible: "雜訊",
    name: "雜訊（Noise）",
    className: "border-[#8B93A0]/50 text-[#8B93A0]",
    Icon: CircleDashed,
  },
};

export function ClassificationBadge({ value }: { value: string | null | undefined }) {
  const meta = value && META[value] ? META[value] : META.Noise;
  const Icon = meta.Icon;
  return (
    <Badge className={meta.className} aria-label={meta.name}>
      <Icon className="h-3 w-3" strokeWidth={1.75} aria-hidden />
      <span aria-hidden="true">{meta.visible}</span>
    </Badge>
  );
}
