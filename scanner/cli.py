"""Command line for fixture runs and the live ``--push`` download."""

from __future__ import annotations

import argparse
import sys
from datetime import datetime, timezone
from pathlib import Path

from scanner.clock import parse_as_of
from scanner.compute import build_documents
from scanner.errors import ScannerError
from scanner.events_config import load_events
from scanner.prices import fetch_closes, load_price_dir
from scanner.serialize import dumps
from scanner.validate import validate_directory, validate_payloads


def _write_pair(out: Path, report: dict, upcoming: dict) -> None:
    out.mkdir(parents=True, exist_ok=True)
    _atomic(out / "rhythm_report.json", dumps(report))
    _atomic(out / "upcoming_14d.json", dumps(upcoming))


def _atomic(path: Path, text: str) -> None:
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(text, encoding="utf-8")
    temporary.replace(path)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Build Market Rhythm Lab static JSON. Live yfinance runs only with --push."
    )
    parser.add_argument(
        "--push",
        action="store_true",
        help="Download adjusted closes with yfinance and write public JSON.",
    )
    parser.add_argument(
        "--prices-dir",
        type=Path,
        help="Read fixture CSVs (SPY.csv, QQQ.csv, IWM.csv, HSI.csv, GLD.csv, TLT.csv).",
    )
    parser.add_argument(
        "--events",
        type=Path,
        default=Path("config/events.json"),
        help="Event study file. Defaults to config/events.json.",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=Path("public/data"),
        help="Directory for rhythm_report.json and upcoming_14d.json.",
    )
    parser.add_argument(
        "--as-of",
        help="Timezone-aware ISO-8601 instant. Defaults to the current UTC time.",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Validate the JSON already in --out and exit. Does not download or rebuild.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.check:
            validate_directory(args.out)
            return 0
        if args.push and args.prices_dir is not None:
            raise ScannerError("pass either --push or --prices-dir, not both")
        if not args.push and args.prices_dir is None:
            raise ScannerError("pass --prices-dir for fixtures or --push for a live download")
        moment = parse_as_of(args.as_of) if args.as_of else datetime.now(timezone.utc)
        events = load_events(args.events)
        if args.push:
            from scanner.clock import resolve_clock

            prices = fetch_closes(
                resolve_clock(moment)["as_of_session"],
                allow_network=True,
            )
        else:
            prices = load_price_dir(args.prices_dir)
        report, upcoming = build_documents(prices, events, moment)
        validate_payloads(report, upcoming)
        _write_pair(args.out, report, upcoming)
        return 0
    except ScannerError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return exc.exit_code


if __name__ == "__main__":
    raise SystemExit(main())
