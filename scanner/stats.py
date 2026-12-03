"""Symmetrical Bull/Bear statistics and the locked regime classification."""

from __future__ import annotations

from datetime import date

from scanner.constants import (
    CLASSIFICATIONS,
    DECAYED_SECOND_BELOW,
    EMERGING_SECOND_MIN,
    MEAN_ZERO_ABS_TOL,
    RATE_DECIMALS,
    REGIME_FIRST_END_YEAR,
    SAMPLE_END,
    SAMPLE_START,
    VERIFIED_MIN,
)


def in_sample(day: date) -> bool:
    return SAMPLE_START <= day <= SAMPLE_END


def regime_half(day: date) -> str | None:
    """Return ``first``, ``second``, or None when the day is outside 2006–2026."""
    if not in_sample(day):
        return None
    if day.year <= REGIME_FIRST_END_YEAR:
        return "first"
    return "second"


def _median(values: list[float]) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    mid = len(ordered) // 2
    if len(ordered) % 2:
        return ordered[mid]
    return (ordered[mid - 1] + ordered[mid]) / 2


def _direction(mean: float | None) -> str | None:
    if mean is None or abs(mean) <= MEAN_ZERO_ABS_TOL:
        return None
    return "Bull" if mean > 0 else "Bear"


def _worst_loss(values: list[float], direction: str | None) -> float | None:
    """Most adverse single-period result for the dominant side, capped at 0.

    Bull (long) loses when the return is negative, so the figure is
    ``min(0, min(returns))``. Bear (short) loses when the return is positive,
    so the figure is ``min(0, -max(returns))``. No losing period is ``0``.
    """
    if not values or direction is None:
        return None
    if direction == "Bull":
        return min(0.0, min(values))
    if direction == "Bear":
        return min(0.0, -max(values))
    return None


def summarize(values: list[float]) -> dict:
    """Symmetrical stats for one sample. Rates use the full sample as denominator."""
    n = len(values)
    if n == 0:
        return {
            "sample_count": 0,
            "mean_return": None,
            "median_return": None,
            "bull_win_rate": None,
            "bear_win_rate": None,
            "flat_rate": None,
            "dominant_direction": None,
            "win_rate": None,
            "directional_win_rate": None,
            "worst_loss": None,
        }
    bull = sum(1 for value in values if value > 0)
    bear = sum(1 for value in values if value < 0)
    flat = n - bull - bear
    mean = sum(values) / n
    direction = _direction(mean)
    bull_rate = bull / n
    bear_rate = bear / n
    directional = None
    if direction == "Bull":
        directional = bull_rate
    elif direction == "Bear":
        directional = bear_rate
    return {
        "sample_count": n,
        "mean_return": mean,
        "median_return": _median(values),
        "bull_win_rate": bull_rate,
        "bear_win_rate": bear_rate,
        "flat_rate": flat / n,
        "dominant_direction": direction,
        "win_rate": directional,
        "directional_win_rate": directional,
        "worst_loss": _worst_loss(values, direction),
    }


def _rate_at_least(value: float | None, threshold: float) -> bool:
    if value is None:
        return False
    return round(value, RATE_DECIMALS) >= threshold


def _significant(stats: dict, threshold: float) -> bool:
    return stats["sample_count"] > 0 and _rate_at_least(
        stats["directional_win_rate"], threshold
    )


def classify(first: dict, second: dict) -> str | None:
    """Classify one window from its two regime halves.

    A half with a mean of 0% has no dominant direction, so its directional
    win rate is null. Null is not ``>= 55%`` and is not a Verified Edge.
    Emerging treats that first half as not significant (the locked reading of
    "directional win rate < 55%"). Decayed requires the second half to have
    been observed; an empty second half is not treated as a win rate below 50%.
    """
    if first["sample_count"] == 0 and second["sample_count"] == 0:
        return None
    same_direction = (
        first["dominant_direction"] in ("Bull", "Bear")
        and first["dominant_direction"] == second["dominant_direction"]
    )
    if (
        same_direction
        and _significant(first, VERIFIED_MIN)
        and _significant(second, VERIFIED_MIN)
    ):
        return "Verified Edge"
    if (not _significant(first, VERIFIED_MIN)) and _significant(
        second, EMERGING_SECOND_MIN
    ):
        return "Emerging"
    if _significant(first, VERIFIED_MIN) and second["sample_count"] > 0:
        second_rate = second["directional_win_rate"]
        decayed = second_rate is None or round(second_rate, RATE_DECIMALS) < (
            DECAYED_SECOND_BELOW
        )
        if decayed:
            return "Decayed"
    if first["sample_count"] == 0 and second["sample_count"] == 0:
        return None
    return "Noise"


def assert_known_classification(label: str | None) -> None:
    if label is not None and label not in CLASSIFICATIONS:
        raise ValueError(f"unknown classification {label}")


def cell_from_observations(observations: list[tuple[date, float]]) -> dict:
    """Build the full-sample cell plus both halves. Regime uses realization year."""
    first_values: list[float] = []
    second_values: list[float] = []
    full_values: list[float] = []
    for day, value in observations:
        half = regime_half(day)
        if half == "first":
            first_values.append(value)
            full_values.append(value)
        elif half == "second":
            second_values.append(value)
            full_values.append(value)
    first = summarize(first_values)
    second = summarize(second_values)
    full = summarize(full_values)
    label = classify(first, second)
    assert_known_classification(label)
    return {
        "mean_return": full["mean_return"],
        "median_return": full["median_return"],
        "sample_count": full["sample_count"],
        "bull_win_rate": full["bull_win_rate"],
        "bear_win_rate": full["bear_win_rate"],
        "flat_rate": full["flat_rate"],
        "dominant_direction": full["dominant_direction"],
        "win_rate": full["win_rate"],
        "directional_win_rate": full["directional_win_rate"],
        "worst_loss": full["worst_loss"],
        "classification": label,
        "first_half": first,
        "second_half": second,
    }


def presentation(cell: dict) -> dict:
    """Numbers the radar card shows for this classification.

    Verified Edge and Noise use the full sample. Emerging uses the second
    half, because that is the half that cleared 60%. Decayed uses the first
    half, because that is the half that cleared 55%. ``dominant_direction``
    is the direction of that same slice, which is None when the slice has no
    dominant direction.
    """
    classification = cell["classification"]
    if classification == "Emerging":
        scope = "second_half"
        stats = cell["second_half"]
    elif classification == "Decayed":
        scope = "first_half"
        stats = cell["first_half"]
    else:
        scope = "full"
        stats = {
            "dominant_direction": cell["dominant_direction"],
            "bull_win_rate": cell["bull_win_rate"],
            "bear_win_rate": cell["bear_win_rate"],
            "median_return": cell["median_return"],
            "mean_return": cell["mean_return"],
            "sample_count": cell["sample_count"],
        }
    direction = stats["dominant_direction"]
    win_rate = None
    if direction == "Bull":
        win_rate = stats["bull_win_rate"]
    elif direction == "Bear":
        win_rate = stats["bear_win_rate"]
    return {
        "dominant_direction": direction,
        "win_rate": win_rate,
        "median_return": stats["median_return"],
        "mean_return": stats["mean_return"],
        "sample_count": stats["sample_count"],
        "stats_scope": scope,
    }
