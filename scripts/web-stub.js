#!/usr/bin/env node
/**
 * Green placeholder for the frontend job.
 *
 * This repository currently ships the Python scanner only. There is no CSS,
 * HTML, or UI package. CI still runs `npm run lint`, `npm test`, and
 * `npm run build` so the workflow does not have to change when the frontend
 * lands. Replace these three scripts in package.json with the real Next.js
 * commands. Keep them offline: they must not call yfinance or any network API.
 */
const step = process.argv[2] || "stub";
const messages = {
  lint: "web stub: no frontend package yet; lint is a no-op",
  test: "web stub: no frontend package yet; test is a no-op",
  build: "web stub: no frontend package yet; build is a no-op",
};
console.log(messages[step] || `web stub: ${step} is a no-op`);
process.exit(0);
