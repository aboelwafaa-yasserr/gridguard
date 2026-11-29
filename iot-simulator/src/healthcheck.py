"""Container health check for the simulator.

The running simulator "touches" a small heartbeat file while it publishes.
Docker runs ``python -m src.healthcheck`` every few seconds. If the file is
missing or old, the container is reported as unhealthy.
"""

from __future__ import annotations

import logging
import os
import socket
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


def check_tcp_port(host: str, port: int, timeout: float = 3.0) -> bool:
    """Check if a TCP port (e.g. EMQX 1883 or PostgreSQL 5432) is accepting connections."""
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def wait_for_services(
    mqtt_host: str = "localhost",
    mqtt_port: int = 1883,
    db_host: str = "localhost",
    db_port: int = 5432,
    timeout_s: float = 30.0,
    retry_delay_s: float = 1.0,
) -> bool:
    """Poll EMQX and PostgreSQL until both are reachable or timeout occurs.
    Satisfies Docker healthcheck prerequisite before starting telemetry stream."""
    start_time = time.time()
    while time.time() - start_time < timeout_s:
        emqx_ok = check_tcp_port(mqtt_host, mqtt_port)
        db_ok = check_tcp_port(db_host, db_port)
        if emqx_ok and db_ok:
            LOGGER.info(
                "Services healthy: EMQX (%s:%d) and DB (%s:%d)",
                mqtt_host,
                mqtt_port,
                db_host,
                db_port,
            )
            return True
        time.sleep(retry_delay_s)
    LOGGER.warning("Service readiness check timed out after %ss", timeout_s)
    return False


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


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if "--wait-services" in args:
        mqtt_host = os.getenv("MQTT_HOST", "localhost")
        mqtt_port = int(os.getenv("MQTT_PORT", "1883"))
        db_host = os.getenv("POSTGRES_HOST", "localhost")
        db_port = int(os.getenv("POSTGRES_PORT", "5432"))
        return 0 if wait_for_services(mqtt_host, mqtt_port, db_host, db_port) else 1
    return 0 if is_healthy() else 1


if __name__ == "__main__":
    sys.exit(main())
