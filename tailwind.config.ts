import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      fontFamily: {
        sans: ["var(--font-source-sans)", "var(--font-noto-sans-tc)", "sans-serif"],
        mono: ["var(--font-source-code)", "ui-monospace", "monospace"],
      },
    },
  },
  plugins: [],
};

export default config;
