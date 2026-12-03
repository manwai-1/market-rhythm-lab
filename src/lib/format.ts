const MINUS = "\u2212";
const WEEKDAYS = ["星期日", "星期一", "星期二", "星期三", "星期四", "星期五", "星期六"];

export type SignedTone = "bull" | "bear" | "flat" | "missing";

export interface SignedPercent {
  text: string;
  tone: SignedTone;
}

/** API returns are decimal ratios. 0.015 is 1.5%. A ratio above 1 stays a ratio. */
export function formatSignedPercent(ratio: number | null | undefined): SignedPercent {
  if (ratio == null || !Number.isFinite(ratio)) {
    return { text: "—", tone: "missing" };
  }
  const percent = Math.round(ratio * 10000) / 100;
  if (percent === 0) {
    return { text: "0.00%", tone: "flat" };
  }
  const body = Math.abs(percent).toFixed(2);
  if (percent > 0) {
    return { text: `+${body}%`, tone: "bull" };
  }
  return { text: `${MINUS}${body}%`, tone: "bear" };
}

export function formatWinRate(ratio: number | null | undefined): string {
  if (ratio == null || !Number.isFinite(ratio)) return "—";
  const percent = Math.round(ratio * 1000) / 10;
  return `${percent.toFixed(1)}%`;
}

export function formatHkt(isoUtc: string | null | undefined): string | null {
  if (!isoUtc || !/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$/.test(isoUtc)) return null;
  const date = new Date(isoUtc);
  if (Number.isNaN(date.getTime())) return null;
  const parts = new Intl.DateTimeFormat("en-US", {
    timeZone: "Asia/Hong_Kong",
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    hourCycle: "h23",
  }).formatToParts(date);
  const pick = (type: Intl.DateTimeFormatPartTypes) => parts.find((part) => part.type === type)?.value ?? "";
  let hour = pick("hour");
  if (hour === "24") hour = "00";
  const year = pick("year");
  const month = pick("month");
  const day = pick("day");
  const minute = pick("minute");
  if (!year || !month || !day || hour === "" || !minute) return null;
  return `${year}-${month}-${day} ${hour}:${minute}`;
}

export function weekdayZh(isoDate: string): string {
  const match = /^(\d{4})-(\d{2})-(\d{2})$/.exec(isoDate);
  if (!match) return "";
  const year = Number(match[1]);
  const month = Number(match[2]);
  const day = Number(match[3]);
  const utc = new Date(Date.UTC(year, month - 1, day));
  return WEEKDAYS[utc.getUTCDay()] ?? "";
}

export function countdownLabel(days: number): string {
  if (days === 0) return "今日";
  if (days === 1) return "明日";
  return `尚餘 ${days} 日`;
}

export function axisOffsetLabel(offset: number): string {
  if (offset > 0) return `T+${offset}`;
  if (offset < 0) return `T${offset}`;
  return "T";
}

export function tooltipOffsetLabel(offset: number): string {
  if (offset > 0) return `T+${offset}`;
  if (offset < 0) return `T${offset}`;
  return "T+0";
}

export function toneClass(tone: SignedTone): string {
  if (tone === "bull") return "text-[#4CB894]";
  if (tone === "bear") return "text-[#E07A6E]";
  return "text-[#8B93A0]";
}

export function directionLabel(direction: "Bull" | "Bear" | null | undefined): string {
  if (direction === "Bull") return "偏多方";
  if (direction === "Bear") return "偏空方";
  return "方向不明";
}

export function officialHttpsUrl(url: string | null | undefined): string | null {
  if (!url) return null;
  try {
    const parsed = new URL(url);
    if (parsed.protocol !== "https:") return null;
    return parsed.toString();
  } catch {
    return null;
  }
}
