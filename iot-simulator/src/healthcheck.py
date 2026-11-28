"""Container health check for the simulator.

The running simulator "touches" a small heartbeat file while it publishes.
Docker runs ``python -m src.healthcheck`` every few seconds. If the file is
missing or old, the container is reported as unhealthy.
"""

from __future__ import annotations

import logging
import os
import sys
import tempfile
import time
from collections.abc import Callable
from pathlib import Path

LOGGER = logging.getLogger("iot-simulator")

HEARTBEAT_PATH = Path(
    os.getenv(
        "SIMULATOR_HEARTBEAT_PATH",
        str(Path(tempfile.gettempdir()) / "simulator_heartbeat"),
    )
)
# Must be larger than the replay interval (default 1 second).
MAX_AGE_SECONDS = float(os.getenv("SIMULATOR_HEARTBEAT_MAX_AGE", "60"))
TOUCH_EVERY_SECONDS = 5.0


def touch_heartbeat(path: Path = HEARTBEAT_PATH) -> None:
    """Mark the simulator as alive. Never crashes the simulator if it fails."""
    try:
        path.touch()
    except OSError as exc:
        LOGGER.warning("Could not write heartbeat file %s: %s", path, exc)


def is_healthy(
    path: Path = HEARTBEAT_PATH,
    max_age: float = MAX_AGE_SECONDS,
    now: Callable[[], float] = time.time,
) -> bool:
    """True if the heartbeat file exists and was updated recently."""
    try:
        age = now() - path.stat().st_mtime
    except OSError:
        return False
    return age <= max_age


def with_heartbeat(
    publish: Callable[[str, str], None],
    path: Path = HEARTBEAT_PATH,
    every: float = TOUCH_EVERY_SECONDS,
    clock: Callable[[], float] = time.monotonic,
) -> Callable[[str, str], None]:
    """Wrap a publish function so it refreshes the heartbeat while publishing."""
    last = {"time": float("-inf")}

    def wrapped(topic: str, payload: str) -> None:
        publish(topic, payload)
        current = clock()
        if current - last["time"] >= every:
            touch_heartbeat(path)
            last["time"] = current

    return wrapped


def main() -> int:
    return 0 if is_healthy() else 1


if __name__ == "__main__":
    sys.exit(main())
