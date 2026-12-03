import localFont from "next/font/local";

export const sourceSans = localFont({
  src: [
    { path: "../fonts/source-sans-3-400.woff2", weight: "400", style: "normal" },
    { path: "../fonts/source-sans-3-500.woff2", weight: "500", style: "normal" },
    { path: "../fonts/source-sans-3-600.woff2", weight: "600", style: "normal" },
    { path: "../fonts/source-sans-3-700.woff2", weight: "700", style: "normal" },
  ],
  variable: "--font-source-sans",
  display: "swap",
  adjustFontFallback: false,
});

export const notoSansTc = localFont({
  src: [
    { path: "../fonts/noto-sans-tc-400.woff2", weight: "400", style: "normal" },
    { path: "../fonts/noto-sans-tc-500.woff2", weight: "500", style: "normal" },
    { path: "../fonts/noto-sans-tc-700.woff2", weight: "700", style: "normal" },
  ],
  variable: "--font-noto-sans-tc",
  display: "swap",
  adjustFontFallback: false,
});

export const sourceCode = localFont({
  src: [
    { path: "../fonts/source-code-pro-400.woff2", weight: "400", style: "normal" },
    { path: "../fonts/source-code-pro-500.woff2", weight: "500", style: "normal" },
    { path: "../fonts/source-code-pro-600.woff2", weight: "600", style: "normal" },
  ],
  variable: "--font-source-code",
  display: "swap",
  adjustFontFallback: false,
});
