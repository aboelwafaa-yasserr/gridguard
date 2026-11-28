"""Command line entry point for the IoT telemetry simulator.

Examples (run from the iot-simulator folder):
    python -m src.main run --dry-run --limit 5
    python -m src.main inject --fault overheat --count 20 --dry-run

Inside the container, engineers trigger a burst with:
    docker exec <container> python -m src.main inject --fault overheat --count 20
"""

from __future__ import annotations

import argparse
import logging
import os
import signal
import sys
import time
from dataclasses import replace
from pathlib import Path

from src.fault_injector import (
    FAULT_TYPES,
    MAX_BURST,
    inject_burst,
    make_rng,
    pick_readings,
)
from src.healthcheck import touch_heartbeat, with_heartbeat
from src.simulator import MqttPublisher, MqttSettings, PublishFn, replay

LOGGER = logging.getLogger("iot-simulator")

def get_default_csv_path() -> Path:
    """Resolve smart grid CSV dataset with fallback to ai-service data folder."""
    primary = (
        Path(__file__).resolve().parents[2]
        / "data"
        / "raw"
        / "Smart_Grid_Asset_Management_50000.csv"
    )
    if primary.exists():
        return primary
    fallback = (
        Path(__file__).resolve().parents[2]
        / "ai-service"
        / "data"
        / "raw"
        / "Smart_Grid_Asset_Management_50000.csv"
    )
    return fallback if fallback.exists() else primary


DEFAULT_CSV = get_default_csv_path()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="iot-simulator", description="GridGuard IoT telemetry simulator"
    )
    # Options shared by every command (written after the command name).
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument(
        "--csv",
        default=os.getenv("SIMULATOR_CSV_PATH", str(DEFAULT_CSV)),
        help="Path to the smart grid CSV file",
    )
    common.add_argument(
        "--dry-run",
        action="store_true",
        help="Print messages instead of sending them to the broker",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    run = sub.add_parser(
        "run", parents=[common], help="Replay the CSV as live telemetry"
    )
    run.add_argument(
        "--interval",
        type=float,
        default=float(os.getenv("SIMULATOR_INTERVAL_SECONDS", "1.0")),
        help="Seconds between messages",
    )
    run.add_argument("--limit", type=int, default=None, help="Stop after N messages")
    run.add_argument("--once", action="store_true", help="Do not loop the CSV")
    run.add_argument(
        "--wait-services",
        action="store_true",
        default=os.getenv("WAIT_FOR_SERVICES", "").lower() in ("1", "true", "yes"),
        help="Wait for EMQX and Database to report healthy before starting",
    )

    inject = sub.add_parser(
        "inject", parents=[common], help="Send a burst of synthetic faults"
    )
    inject.add_argument("--fault", choices=FAULT_TYPES, required=True)
    inject.add_argument("--count", type=int, default=10, help=f"1 to {MAX_BURST}")
    inject.add_argument("--asset-id", default=None, help="Hit one asset only")
    inject.add_argument("--interval", type=float, default=0.2)
    inject.add_argument("--seed", type=int, default=None, help="Repeatable results")
    return parser


def connect_with_retry(settings: MqttSettings, attempts: int = 10, delay: float = 3.0):
    """Connect to the broker, retrying a few times while it starts up."""
    for attempt in range(1, attempts + 1):
        try:
            return MqttPublisher(settings)
        except OSError as exc:
            LOGGER.warning(
                "Broker not reachable (attempt %s/%s): %s", attempt, attempts, exc
            )
            time.sleep(delay)
    raise ConnectionError(
        f"Could not reach MQTT broker at {settings.host}:{settings.port}"
    )


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(
        level=os.getenv("LOG_LEVEL", "INFO"),
        format="%(asctime)s %(levelname)s %(message)s",
    )
    args = build_parser().parse_args(argv)

    stop = {"requested": False}

    def request_stop(signum, frame):
        stop["requested"] = True

    signal.signal(signal.SIGINT, request_stop)
    signal.signal(signal.SIGTERM, request_stop)

    publisher = None
    publish: PublishFn
    if args.dry_run:
        publish = lambda topic, payload: print(topic, payload)
    else:
        settings = MqttSettings.from_env()
        if args.command == "inject":
            # A different client id, otherwise the broker disconnects the running simulator.
            settings = replace(
                settings, client_id=f"{settings.client_id}-cli-{os.getpid()}"
            )
        publisher = connect_with_retry(settings)
        publish = publisher.publish

    try:
        if args.command == "run":
            if args.interval < 0:
                raise ValueError("--interval must be 0 or more")
            if getattr(args, "wait_services", False) and not args.dry_run:
                from src.healthcheck import wait_for_services
                db_host = os.getenv("POSTGRES_HOST", "localhost")
                db_port = int(os.getenv("POSTGRES_PORT", "5432"))
                wait_for_services(settings.host, settings.port, db_host, db_port, timeout_s=15.0)
            LOGGER.info("Replaying %s", args.csv)
            touch_heartbeat()  # lets the container healthcheck pass right away
            sent = replay(
                args.csv,
                with_heartbeat(publish),
                interval_s=args.interval,
                loop=not args.once,
                limit=args.limit,
                should_stop=lambda: stop["requested"],
            )
            LOGGER.info("Stopped after %s messages", sent)
        else:
            readings = pick_readings(args.csv, args.count, args.asset_id)
            inject_burst(
                readings,
                publish,
                args.fault,
                args.count,
                interval_s=args.interval,
                rng=make_rng(args.seed),
            )
    except (ValueError, ConnectionError, FileNotFoundError) as exc:
        LOGGER.error("%s", exc)
        return 1
    finally:
        if publisher is not None:
            publisher.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
