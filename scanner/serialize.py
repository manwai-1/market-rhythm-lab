"""JSON rendering. Rates and returns stay decimal ratios, rounded for stability."""

from __future__ import annotations

import json
import math
from typing import Any


def scrub(value: Any) -> Any:
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError("refusing to write a non-finite number")
        rounded = round(value, 10)
        if rounded == 0:
            return 0.0
        return rounded
    if isinstance(value, dict):
        return {key: scrub(item) for key, item in value.items()}
    if isinstance(value, list):
        return [scrub(item) for item in value]
    if isinstance(value, tuple):
        return [scrub(item) for item in value]
    return value


def dumps(payload: dict) -> str:
    return json.dumps(scrub(payload), indent=2, ensure_ascii=False) + "\n"
