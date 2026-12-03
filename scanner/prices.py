"""Adjusted-close loading. Network access exists only behind ``allow_network``."""

from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path

from scanner.constants import ASSETS, WARMUP_START
from scanner.errors import ScannerError

FILE_NAMES = {
    "SPY": "SPY.csv",
    "QQQ": "QQQ.csv",
    "IWM": "IWM.csv",
    "^HSI": "HSI.csv",
    "GLD": "GLD.csv",
    "TLT": "TLT.csv",
}


def download_end_exclusive(as_of_session: date) -> date:
    """yfinance ``end`` is exclusive. Include the last closed session."""
    return as_of_session + timedelta(days=1)


def _clean_series(ticker: str, rows: list[tuple[date, float]]) -> list[tuple[date, float]]:
    if len(rows) < 2:
        raise ScannerError(f"{ticker} needs at least two adjusted closes")
    cleaned: list[tuple[date, float]] = []
    previous: date | None = None
    for day, close in rows:
        if close != close or close <= 0:
            raise ScannerError(f"{ticker} has a non-positive close on {day.isoformat()}")
        if previous is not None and day <= previous:
            raise ScannerError(f"{ticker} dates must be strictly increasing")
        cleaned.append((day, float(close)))
        previous = day
    return cleaned


def load_price_dir(path: Path) -> dict[str, list[tuple[date, float]]]:
    if not path.is_dir():
        raise ScannerError(f"price directory not found: {path}")
    loaded: dict[str, list[tuple[date, float]]] = {}
    for ticker, name in FILE_NAMES.items():
        file_path = path / name
        if not file_path.is_file():
            raise ScannerError(f"missing price file for {ticker}: {file_path}")
        loaded[ticker] = _read_csv(ticker, file_path)
    return loaded


def _read_csv(ticker: str, path: Path) -> list[tuple[date, float]]:
    lines = path.read_text(encoding="utf-8").splitlines()
    if not lines:
        raise ScannerError(f"{path} is empty")
    header = [part.strip().lower() for part in lines[0].split(",")]
    if header[:2] != ["date", "close"]:
        raise ScannerError(f"{path} must start with the header date,close")
    rows: list[tuple[date, float]] = []
    for line_number, line in enumerate(lines[1:], start=2):
        if not line.strip():
            continue
        parts = [part.strip() for part in line.split(",")]
        if len(parts) < 2:
            raise ScannerError(f"{path}:{line_number} needs date and close")
        try:
            day = date.fromisoformat(parts[0])
            close = float(parts[1])
        except ValueError as exc:
            raise ScannerError(f"{path}:{line_number} is not a date and close") from exc
        rows.append((day, close))
    return _clean_series(ticker, rows)


def fetch_closes(
    as_of_session: date,
    *,
    allow_network: bool,
    tickers: tuple[str, ...] = ASSETS,
) -> dict[str, list[tuple[date, float]]]:
    """Download split- and dividend-adjusted closes.

    ``allow_network`` must be true. Tests and CI call this only with a stub
    in place of yfinance, or they do not call it at all.
    """
    if not allow_network:
        raise ScannerError(
            "Refusing to call yfinance. Pass --push for a live download, or pass --prices-dir."
        )
    try:
        import yfinance as yf
    except ImportError as exc:
        raise ScannerError("yfinance is not installed", exit_code=3) from exc

    start = WARMUP_START.isoformat()
    end = download_end_exclusive(as_of_session).isoformat()
    loaded: dict[str, list[tuple[date, float]]] = {}
    for ticker in tickers:
        try:
            frame = yf.download(
                tickers=ticker,
                start=start,
                end=end,
                auto_adjust=True,
                actions=False,
                progress=False,
                threads=False,
            )
        except Exception as exc:
            raise ScannerError(f"yfinance failed for {ticker}: {exc}", exit_code=3) from exc
        loaded[ticker] = _frame_to_rows(ticker, frame)
    return loaded


def _frame_to_rows(ticker: str, frame: object) -> list[tuple[date, float]]:
    import pandas as pd

    if frame is None or not isinstance(frame, pd.DataFrame) or frame.empty:
        raise ScannerError(f"yfinance returned no rows for {ticker}", exit_code=3)
    data = frame
    if isinstance(data.columns, pd.MultiIndex):
        data = data.copy()
        data.columns = data.columns.get_level_values(0)
    if "Close" not in data.columns:
        raise ScannerError(f"yfinance frame for {ticker} has no Close column", exit_code=3)
    rows: list[tuple[date, float]] = []
    for timestamp, value in data["Close"].items():
        if pd.isna(value):
            continue
        day = timestamp.date() if hasattr(timestamp, "date") else timestamp
        rows.append((day, float(value)))
    if not rows:
        raise ScannerError(f"yfinance Close column for {ticker} was empty", exit_code=3)
    return _clean_series(ticker, rows)
