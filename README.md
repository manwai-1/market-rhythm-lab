# Market Rhythm Lab

Deterministic calendar and event-study pipeline for six macro markets. A weekday GitHub Action downloads split- and dividend-adjusted closes, writes two static JSON files, and commits them. The site reads those files only. There is no application server, no client secret, and no model call in the routine run.

This change is the backend and the data contract. It does not include the Next.js interface.

## Data

- `public/data/rhythm_report.json` — seasonality, window stats, event curves, methodology.
- `public/data/upcoming_14d.json` — cross-asset windows for the Hong Kong calendar day of the run and the next 14 days.
- `config/events.json` — FOMC announcement dates and HKEX Lunar New Year closure windows, plus any later study. A new study is a new object in that file.
- `API_SPEC.md` — the locked JSON contract. Field names there win over the design proposal.

`generated_at` is UTC. The interface formats it in `Asia/Hong_Kong` as `YYYY-MM-DD HH:mm 香港時間`.

## Tests and the fixture scanner

```bash
pip install -r requirements-dev.txt
pytest -q
```

Pytest uses the CSVs in `tests/fixtures/prices` and in-memory session tapes. It does not call yfinance.

```bash
python -m scanner --prices-dir tests/fixtures/prices \
  --as-of 2016-03-15T22:00:00Z \
  --out /tmp/mrl-fixture
python -m scanner --check --out /tmp/mrl-fixture
```

`HSI.csv` is the file for `^HSI`. Closes in the fixture directory are a rising tape for the scanner path, not market statistics.

## Live scan

```bash
pip install -r requirements.txt
python -m scanner --push --out public/data
```

`--push` is the only command that imports yfinance. It requests `auto_adjust=True` and reads `Close`. The scheduled workflow runs that command at 22:00 UTC, Monday–Friday, and on `workflow_dispatch`, then commits `public/data` when the JSON changed.

No environment variable is required. There is no `.env` file.

## Web job

`npm run lint`, `npm test`, and `npm run build` are an offline stub in `scripts/web-stub.js`. CI runs them so the workflow stays in place when the frontend replaces the three `package.json` scripts. The stub does not generate a page.
