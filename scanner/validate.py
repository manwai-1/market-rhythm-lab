"""Validate scanner JSON against the committed schemas."""

from __future__ import annotations

import json
from pathlib import Path

import jsonschema

from scanner.errors import ScannerError

ROOT = Path(__file__).resolve().parents[1]
REPORT_SCHEMA = ROOT / "schema" / "rhythm_report.schema.json"
UPCOMING_SCHEMA = ROOT / "schema" / "upcoming_14d.schema.json"


def _schema(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ScannerError(f"schema file not found: {path}") from exc


def validate_payloads(report: dict, upcoming: dict) -> None:
    _validate(report, _schema(REPORT_SCHEMA), "rhythm_report")
    _validate(upcoming, _schema(UPCOMING_SCHEMA), "upcoming_14d")


def validate_directory(path: Path) -> None:
    report_path = path / "rhythm_report.json"
    upcoming_path = path / "upcoming_14d.json"
    try:
        report = json.loads(report_path.read_text(encoding="utf-8"))
        upcoming = json.loads(upcoming_path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ScannerError(f"missing scanner output under {path}") from exc
    except json.JSONDecodeError as exc:
        raise ScannerError(f"scanner output is not valid JSON: {exc}") from exc
    validate_payloads(report, upcoming)


def _validate(payload: dict, schema: dict, name: str) -> None:
    try:
        jsonschema.validate(payload, schema)
    except jsonschema.ValidationError as exc:
        raise ScannerError(f"{name} does not match the locked schema: {exc.message}") from exc
