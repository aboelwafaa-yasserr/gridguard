"""Synthetic electrical fault injection.

Engineers use this to send a short "burst" of faulty telemetry so they can check
that alerts and the AI service react correctly. Every faulty message is clearly
marked with ``synthetic_fault`` so it can never be confused with real data.
"""

from __future__ import annotations

import logging
import random
import time
from collections.abc import Callable, Iterable, Iterator
from datetime import UTC, datetime
from itertools import islice, repeat
from pathlib import Path

from src.simulator import PublishFn, publish_reading, read_readings

LOGGER = logging.getLogger("iot-simulator")

FAULT_TYPES = ("overheat", "overload", "degradation")

# Safety cap so one typo cannot flood the broker.
MAX_BURST = 1000


def make_rng(seed: int | None = None) -> random.Random:
    """Random generator for simulated values (not used for anything security related)."""
    return random.Random(seed)  # nosec B311


def apply_fault(reading: dict, fault_type: str, rng: random.Random) -> dict:
    """Return a copy of the reading with fault values applied."""
    if fault_type not in FAULT_TYPES:
        raise ValueError(f"Unknown fault type '{fault_type}'. Use one of {FAULT_TYPES}")

    faulty = dict(reading)
    if fault_type == "overheat":
        faulty["temperature_c"] = round(rng.uniform(85.0, 120.0), 1)
        faulty["failure_probability"] = round(rng.uniform(0.6, 0.9), 2)
    elif fault_type == "overload":
        faulty["load_percent"] = round(rng.uniform(110.0, 150.0), 1)
        faulty["temperature_c"] = round(reading["temperature_c"] + 15.0, 1)
    elif fault_type == "degradation":
        faulty["health_score"] = round(rng.uniform(5.0, 20.0), 1)
        faulty["failure_probability"] = round(rng.uniform(0.8, 1.0), 2)

    faulty["synthetic_fault"] = fault_type
    faulty["timestamp"] = datetime.now(UTC).isoformat()
    return faulty


def pick_readings(
    csv_path: str | Path, count: int, asset_id: str | None = None
) -> Iterator[dict]:
    """Choose the readings a burst will be built from.

    With an asset id, the burst hits that single asset ``count`` times.
    Without one, it hits the first ``count`` assets in the CSV.
    """
    if asset_id is None:
        yield from islice(read_readings(csv_path), count)
        return
    for reading in read_readings(csv_path):
        if reading["asset_id"] == asset_id:
            yield from repeat(reading, count)
            return
    raise ValueError(f"Asset '{asset_id}' was not found in the CSV")


def inject_burst(
    readings: Iterable[dict],
    publish: PublishFn,
    fault_type: str,
    count: int,
    interval_s: float = 0.2,
    rng: random.Random | None = None,
    sleep: Callable[[float], None] = time.sleep,
) -> int:
    """Publish ``count`` faulty readings. Returns how many were sent."""
    if not 1 <= count <= MAX_BURST:
        raise ValueError(f"count must be between 1 and {MAX_BURST}")
    rng = rng or make_rng()
    sent = 0
    for reading in readings:
        publish_reading(apply_fault(reading, fault_type, rng), publish)
        sent += 1
        if sent >= count:
            break
        sleep(interval_s)
    LOGGER.info("Injected %s '%s' fault messages", sent, fault_type)
    return sent
