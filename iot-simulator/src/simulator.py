"""Smart grid telemetry simulator.

Replays rows of the smart grid CSV dataset as MQTT telemetry messages.

Design notes:
* The CSV is streamed row by row and nothing is accumulated in memory, so the
  process stays flat during long (24h) soak tests.
* No secrets live in this file. Broker credentials come from environment
  variables (see MqttSettings.from_env).
* ``replay`` only needs a ``publish(topic, payload)`` function, so it can be
  tested without a real broker.
"""

from __future__ import annotations

import csv
import json
import logging
import os
import re
import time
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

LOGGER = logging.getLogger("iot-simulator")

# Same topic namespace used by the Sprint 1 MQTT baseline tests.
TOPIC_TEMPLATE = (
    "grid/substations/{sub_id}/feeders/{feeder_id}/assets/{asset_id}/telemetry"
)

REQUIRED_COLUMNS = (
    "Asset_ID",
    "Asset_Type",
    "Region",
    "City",
    "Temperature",
    "Load_Percentage",
    "Health_Score",
    "Failure_Probability",
)

# A publish function takes (topic, json_payload).
PublishFn = Callable[[str, str], None]


def slugify(value: str) -> str:
    """Turn any text into a safe MQTT topic level (lowercase, a-z, 0-9, dash)."""
    slug = re.sub(r"[^a-z0-9]+", "-", value.strip().lower()).strip("-")
    return slug or "unknown"


def build_topic(region: str, city: str, asset_id: str) -> str:
    """Build the MQTT topic for one asset.

    Region becomes the substation and city becomes the feeder.
    """
    return TOPIC_TEMPLATE.format(
        sub_id=f"sub-{slugify(region)}",
        feeder_id=f"feeder-{slugify(city)}",
        asset_id=slugify(asset_id),
    )


def row_to_reading(row: dict[str, str]) -> dict | None:
    """Convert one CSV row to a telemetry reading. Returns None if the row is bad."""
    try:
        return {
            "asset_id": row["Asset_ID"].strip(),
            "asset_type": row["Asset_Type"].strip(),
            "region": row["Region"].strip(),
            "city": row["City"].strip(),
            "temperature_c": float(row["Temperature"]),
            "load_percent": float(row["Load_Percentage"]),
            "health_score": float(row["Health_Score"]),
            "failure_probability": float(row["Failure_Probability"]),
            "synthetic_fault": None,
            "timestamp": datetime.now(UTC).isoformat(),
        }
    except (KeyError, ValueError, AttributeError) as exc:
        LOGGER.warning("Skipping bad CSV row: %s", exc)
        return None


def read_readings(csv_path: str | Path) -> Iterator[dict]:
    """Stream readings from the CSV file one at a time."""
    with open(csv_path, newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        missing = [c for c in REQUIRED_COLUMNS if c not in (reader.fieldnames or [])]
        if missing:
            raise ValueError(f"CSV is missing required columns: {missing}")
        for row in reader:
            reading = row_to_reading(row)
            if reading is not None:
                yield reading


def publish_reading(reading: dict, publish: PublishFn) -> str:
    """Publish one reading and return the topic it was sent to."""
    topic = build_topic(reading["region"], reading["city"], reading["asset_id"])
    publish(topic, json.dumps(reading))
    return topic


def replay(
    csv_path: str | Path,
    publish: PublishFn,
    interval_s: float = 1.0,
    loop: bool = True,
    limit: int | None = None,
    should_stop: Callable[[], bool] = lambda: False,
    sleep: Callable[[float], None] = time.sleep,
) -> int:
    """Replay the CSV as telemetry. Returns how many messages were published."""
    sent = 0
    while True:
        sent_this_pass = 0
        for reading in read_readings(csv_path):
            if should_stop() or (limit is not None and sent >= limit):
                return sent
            publish_reading(reading, publish)
            sent += 1
            sent_this_pass += 1
            sleep(interval_s)
        if sent_this_pass == 0:
            raise ValueError(f"No valid rows found in {csv_path}")
        if not loop:
            return sent


@dataclass(frozen=True)
class MqttSettings:
    """Broker connection settings, read from environment variables."""

    host: str = "localhost"
    port: int = 1883
    username: str = ""
    password: str = ""
    client_id: str = "gridguard-iot-simulator"

    @classmethod
    def from_env(cls) -> MqttSettings:
        return cls(
            host=os.getenv("MQTT_HOST", "localhost"),
            port=int(os.getenv("MQTT_PORT", "1883")),
            username=os.getenv("MQTT_USERNAME", ""),
            password=os.getenv("MQTT_PASSWORD", ""),
            client_id=os.getenv("MQTT_CLIENT_ID", "gridguard-iot-simulator"),
        )


class MqttPublisher:
    """Thin wrapper around paho-mqtt (v2 API). QoS 1 because the broker caps QoS at 1."""

    def __init__(self, settings: MqttSettings) -> None:
        import paho.mqtt.client as mqtt  # imported here so tests need no paho

        self._client = mqtt.Client(
            callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
            client_id=settings.client_id,
        )
        if settings.username:
            self._client.username_pw_set(settings.username, settings.password)
        # Bounded queues: if the broker is down we drop messages instead of
        # growing memory forever.
        self._client.max_inflight_messages_set(20)
        self._client.max_queued_messages_set(1000)
        self._client.reconnect_delay_set(min_delay=1, max_delay=30)
        self._client.connect(settings.host, settings.port, keepalive=30)
        self._client.loop_start()

    def publish(self, topic: str, payload: str) -> None:
        info = self._client.publish(topic, payload, qos=1)
        if info.rc != 0:
            LOGGER.warning("Publish failed (rc=%s) for topic %s", info.rc, topic)

    def close(self) -> None:
        self._client.loop_stop()
        self._client.disconnect()
