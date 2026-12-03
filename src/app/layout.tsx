import type { Metadata } from "next";
import type { ReactNode } from "react";
import { notoSansTc, sourceCode, sourceSans } from "@/lib/fonts";
import "./globals.css";

export const metadata: Metadata = {
  title: "Market Rhythm Lab",
  description: "市場節奏研究室",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="zh-Hant" className={`${sourceSans.variable} ${notoSansTc.variable} ${sourceCode.variable}`}>
      <body className="bg-[#0A0C0F] font-sans text-[#EDE8DF]">{children}</body>
    </html>
  );
}
