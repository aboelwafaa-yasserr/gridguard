"""Tests for the IoT telemetry simulator, fault injector and container setup.

Run from the repository root:
    python -m pytest tests/test_iot_simulator.py -v
"""

import json
import subprocess
import sys
import time
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
SIM_DIR = REPO_ROOT / "iot-simulator"
REAL_CSV = REPO_ROOT / "data" / "raw" / "Smart_Grid_Asset_Management_50000.csv"
if not REAL_CSV.exists():
    _fallback = REPO_ROOT / "ai-service" / "data" / "raw" / "Smart_Grid_Asset_Management_50000.csv"
    if _fallback.exists():
        REAL_CSV = _fallback

CSV_HEADER = (
    "Asset_ID,Asset_Type,Region,City,Temperature,Load_Percentage,"
    "Health_Score,Failure_Probability"
)


def _load_modules():
    """Import the simulator modules without clashing with other `src` packages."""

    def is_src(name):
        return name == "src" or name.startswith("src.")

    saved = {n: m for n, m in sys.modules.items() if is_src(n)}
    for name in saved:
        del sys.modules[name]
    sys.path.insert(0, str(SIM_DIR))
    try:
        from src import fault_injector, healthcheck, simulator
    finally:
        sys.path.remove(str(SIM_DIR))
        for name in [n for n in sys.modules if is_src(n)]:
            del sys.modules[name]
        sys.modules.update(saved)
    return simulator, fault_injector, healthcheck


simulator, fault_injector, healthcheck = _load_modules()


def make_csv(tmp_path, rows=3, bom=False, header=CSV_HEADER):
    lines = [header]
    for i in range(1, rows + 1):
        lines.append(f"A{i:06d},Cable,North,Dhaka,{40 + i},{60 + i},{80 - i},0.{i}")
    path = tmp_path / "grid.csv"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8-sig" if bom else "utf-8")
    return path


def run_cli(*args):
    return subprocess.run(
        [sys.executable, "-m", "src.main", *args],
        check=False,
        cwd=SIM_DIR,
        capture_output=True,
        text=True,
        timeout=60,
    )


SAMPLE_READING = {
    "asset_id": "A000001",
    "asset_type": "Cable",
    "region": "North",
    "city": "Dhaka",
    "temperature_c": 45.0,
    "load_percent": 65.0,
    "health_score": 70.0,
    "failure_probability": 0.2,
    "synthetic_fault": None,
    "timestamp": "2026-01-01T00:00:00+00:00",
}


# ---------------------------------------------------------------- simulator


def test_slugify_makes_safe_topic_levels():
    assert simulator.slugify("Cox's Bazar") == "cox-s-bazar"
    assert simulator.slugify("  ") == "unknown"


def test_build_topic_matches_sprint1_namespace():
    topic = simulator.build_topic("North", "Dhaka", "A000001")
    assert topic == (
        "grid/substations/sub-north/feeders/feeder-dhaka/assets/a000001/telemetry"
    )
    parts = topic.split("/")
    assert len(parts) == 8
    assert parts[0] == "grid" and parts[-1] == "telemetry"


def test_row_to_reading_converts_numbers():
    row = {
        "Asset_ID": "A1",
        "Asset_Type": "Meter",
        "Region": "East",
        "City": "Sylhet",
        "Temperature": "50",
        "Load_Percentage": "75",
        "Health_Score": "90",
        "Failure_Probability": "0.1",
    }
    reading = simulator.row_to_reading(row)
    assert reading["temperature_c"] == 50.0
    assert reading["load_percent"] == 75.0
    assert reading["synthetic_fault"] is None


def test_row_to_reading_skips_bad_rows():
    row = {
        "Asset_ID": "A1",
        "Asset_Type": "Meter",
        "Region": "East",
        "City": "Sylhet",
        "Temperature": "not-a-number",
        "Load_Percentage": "75",
        "Health_Score": "90",
        "Failure_Probability": "0.1",
    }
    assert simulator.row_to_reading(row) is None


def test_read_readings_handles_utf8_bom(tmp_path):
    readings = list(simulator.read_readings(make_csv(tmp_path, rows=3, bom=True)))
    assert [r["asset_id"] for r in readings] == ["A000001", "A000002", "A000003"]


def test_read_readings_rejects_missing_columns(tmp_path):
    path = make_csv(tmp_path, header="Asset_ID,Asset_Type")
    with pytest.raises(ValueError, match="missing required columns"):
        list(simulator.read_readings(path))


def test_replay_loops_over_the_csv(tmp_path):
    csv_path = make_csv(tmp_path, rows=3)
    sent = []
    count = simulator.replay(
        csv_path, lambda t, p: sent.append(t), limit=7, sleep=lambda s: None
    )
    assert count == 7 and len(sent) == 7


def test_replay_once_stops_at_end_of_file(tmp_path):
    csv_path = make_csv(tmp_path, rows=3)
    count = simulator.replay(
        csv_path, lambda t, p: None, loop=False, sleep=lambda s: None
    )
    assert count == 3


def test_replay_does_not_loop_forever_on_empty_csv(tmp_path):
    csv_path = make_csv(tmp_path, rows=0)
    with pytest.raises(ValueError, match="No valid rows"):
        simulator.replay(csv_path, lambda t, p: None, sleep=lambda s: None)


def test_replay_honours_stop_request(tmp_path):
    csv_path = make_csv(tmp_path, rows=3)
    state = {"n": 0}

    def publish(topic, payload):
        state["n"] += 1

    count = simulator.replay(
        csv_path, publish, sleep=lambda s: None, should_stop=lambda: state["n"] >= 2
    )
    assert count == 2


def test_published_payload_is_valid_json(tmp_path):
    messages = []
    simulator.replay(
        make_csv(tmp_path, rows=1),
        lambda t, p: messages.append((t, p)),
        limit=1,
        sleep=lambda s: None,
    )
    topic, payload = messages[0]
    data = json.loads(payload)
    assert topic.endswith("/telemetry")
    assert data["asset_id"] == "A000001"
    assert data["synthetic_fault"] is None


def test_mqtt_settings_read_environment(monkeypatch):
    monkeypatch.setenv("MQTT_HOST", "emqx")
    monkeypatch.setenv("MQTT_PORT", "1884")
    monkeypatch.setenv("MQTT_USERNAME", "sim")
    settings = simulator.MqttSettings.from_env()
    assert (settings.host, settings.port, settings.username) == ("emqx", 1884, "sim")


# ----------------------------------------------------------- fault injector


@pytest.mark.parametrize("fault_type", fault_injector.FAULT_TYPES)
def test_apply_fault_marks_and_changes_reading(fault_type):
    original = dict(SAMPLE_READING)
    faulty = fault_injector.apply_fault(
        original, fault_type, fault_injector.make_rng(1)
    )
    assert original == SAMPLE_READING  # input is not modified
    assert faulty["synthetic_fault"] == fault_type
    assert faulty != SAMPLE_READING


def test_overheat_is_hot():
    faulty = fault_injector.apply_fault(
        SAMPLE_READING, "overheat", fault_injector.make_rng(1)
    )
    assert 85.0 <= faulty["temperature_c"] <= 120.0


def test_overload_is_above_100_percent():
    faulty = fault_injector.apply_fault(
        SAMPLE_READING, "overload", fault_injector.make_rng(1)
    )
    assert faulty["load_percent"] > 100.0


def test_degradation_is_unhealthy():
    faulty = fault_injector.apply_fault(
        SAMPLE_READING, "degradation", fault_injector.make_rng(1)
    )
    assert faulty["health_score"] <= 20.0
    assert faulty["failure_probability"] >= 0.8


def test_unknown_fault_type_is_rejected():
    with pytest.raises(ValueError, match="Unknown fault type"):
        fault_injector.apply_fault(
            SAMPLE_READING, "lightning", fault_injector.make_rng()
        )


def test_same_seed_gives_same_fault():
    first = fault_injector.apply_fault(
        SAMPLE_READING, "overheat", fault_injector.make_rng(7)
    )
    second = fault_injector.apply_fault(
        SAMPLE_READING, "overheat", fault_injector.make_rng(7)
    )
    assert first["temperature_c"] == second["temperature_c"]


def test_inject_burst_sends_exact_count(tmp_path):
    csv_path = make_csv(tmp_path, rows=10)
    sent = []
    count = fault_injector.inject_burst(
        fault_injector.pick_readings(csv_path, 4),
        lambda t, p: sent.append(json.loads(p)),
        "overheat",
        4,
        interval_s=0,
        sleep=lambda s: None,
    )
    assert count == 4
    assert all(m["synthetic_fault"] == "overheat" for m in sent)


@pytest.mark.parametrize("bad_count", [0, -1, fault_injector.MAX_BURST + 1])
def test_inject_burst_rejects_bad_counts(bad_count):
    with pytest.raises(ValueError, match="count must be between"):
        fault_injector.inject_burst(
            [SAMPLE_READING], lambda t, p: None, "overheat", bad_count
        )


def test_pick_readings_can_target_one_asset(tmp_path):
    csv_path = make_csv(tmp_path, rows=5)
    picked = list(fault_injector.pick_readings(csv_path, 3, asset_id="A000002"))
    assert len(picked) == 3
    assert {r["asset_id"] for r in picked} == {"A000002"}


def test_pick_readings_unknown_asset_is_an_error(tmp_path):
    csv_path = make_csv(tmp_path, rows=2)
    with pytest.raises(ValueError, match="not found"):
        list(fault_injector.pick_readings(csv_path, 3, asset_id="NOPE"))


# -------------------------------------------------------------- healthcheck


def test_healthcheck_fails_when_heartbeat_is_missing(tmp_path):
    assert healthcheck.is_healthy(tmp_path / "missing") is False


def test_healthcheck_passes_with_fresh_heartbeat(tmp_path):
    path = tmp_path / "heartbeat"
    healthcheck.touch_heartbeat(path)
    assert healthcheck.is_healthy(path, max_age=60) is True


def test_healthcheck_fails_with_old_heartbeat(tmp_path):
    path = tmp_path / "heartbeat"
    healthcheck.touch_heartbeat(path)
    assert (
        healthcheck.is_healthy(path, max_age=60, now=lambda: time.time() + 600) is False
    )


def test_with_heartbeat_touches_file_while_publishing(tmp_path):
    path = tmp_path / "heartbeat"
    wrapped = healthcheck.with_heartbeat(lambda t, p: None, path=path)
    assert not path.exists()
    wrapped("topic", "payload")
    assert path.exists()


# ---------------------------------------------------------------------- CLI


def test_cli_run_dry_run_prints_messages(tmp_path):
    csv_path = make_csv(tmp_path, rows=3)
    result = run_cli(
        "run", "--dry-run", "--limit", "2", "--interval", "0", "--csv", str(csv_path)
    )
    assert result.returncode == 0, result.stderr
    topics = [line for line in result.stdout.splitlines() if line.startswith("grid/")]
    assert len(topics) == 2


def test_cli_inject_dry_run_marks_faults(tmp_path):
    csv_path = make_csv(tmp_path, rows=3)
    result = run_cli(
        "inject",
        "--fault",
        "overload",
        "--count",
        "2",
        "--interval",
        "0",
        "--dry-run",
        "--csv",
        str(csv_path),
    )
    assert result.returncode == 0, result.stderr
    lines = [line for line in result.stdout.splitlines() if line.startswith("grid/")]
    assert len(lines) == 2
    assert all('"synthetic_fault": "overload"' in line for line in lines)


def test_cli_rejects_too_large_burst(tmp_path):
    csv_path = make_csv(tmp_path, rows=3)
    result = run_cli(
        "inject",
        "--fault",
        "overheat",
        "--count",
        "5000",
        "--dry-run",
        "--csv",
        str(csv_path),
    )
    assert result.returncode == 1
    assert "count must be between" in result.stderr


def test_cli_rejects_unknown_fault(tmp_path):
    result = run_cli("inject", "--fault", "lightning", "--dry-run")
    assert result.returncode != 0


# --------------------------------------------- container and CI configuration


def test_dockerfile_runs_as_non_root_user():
    lines = [
        line.strip()
        for line in (SIM_DIR / "Dockerfile").read_text(encoding="utf-8").splitlines()
    ]
    user_lines = [line for line in lines if line.upper().startswith("USER ")]
    assert user_lines, "Dockerfile must set a USER"
    assert user_lines[-1] == "USER appuser"


def test_dockerfile_uses_python_312():
    text = (SIM_DIR / "Dockerfile").read_text(encoding="utf-8")
    assert "FROM python:3.12" in text


def test_compose_waits_for_healthy_emqx_and_database():
    yaml = pytest.importorskip("yaml")
    compose = yaml.safe_load(
        (REPO_ROOT / "docker-compose.simulator.yml").read_text(encoding="utf-8")
    )
    service = compose["services"]["iot-simulator"]
    for dependency in ("emqx", "postgres"):
        assert service["depends_on"][dependency]["condition"] == "service_healthy"
    assert "healthcheck" in service


def test_dev_compose_defines_healthchecks_for_dependencies():
    yaml = pytest.importorskip("yaml")
    compose = yaml.safe_load(
        (REPO_ROOT / "docker-compose.dev.yml").read_text(encoding="utf-8")
    )
    for name in ("emqx", "postgres"):
        assert "healthcheck" in compose["services"][name]


def test_bandit_workflow_fails_on_high_severity():
    text = (REPO_ROOT / ".github" / "workflows" / "sast_bandit.yml").read_text(
        encoding="utf-8"
    )
    assert "bandit" in text
    assert "-lll" in text  # High severity only
    assert "-ii" in text  # Medium and High confidence


def test_bandit_rules_cover_sql_shell_and_weak_crypto():
    text = (REPO_ROOT / "security-tools" / "bandit" / "bandit_baseline.yaml").read_text(
        encoding="utf-8"
    )
    for rule in ("B608", "B602", "B604", "B324"):
        assert rule in text


def test_no_hardcoded_credentials_in_simulator_code():
    for path in (SIM_DIR / "src").glob("*.py"):
        text = path.read_text(encoding="utf-8").lower()
        assert 'password="' not in text and "password='" not in text, path.name


def test_real_dataset_has_expected_columns():
    if not REAL_CSV.exists():
        pytest.skip("Dataset is git-ignored and not present on this machine")
    first_line = REAL_CSV.read_text(encoding="utf-8-sig").splitlines()[0]
    for column in simulator.REQUIRED_COLUMNS:
        assert column in first_line.split(",")


def test_wait_for_services_healthcheck_functions(monkeypatch):
    """Verifies pre-start socket check for EMQX and Database services."""
    monkeypatch.setattr(healthcheck, "check_tcp_port", lambda host, port, timeout=3.0: True)
    assert healthcheck.wait_for_services(timeout_s=1.0) is True

    monkeypatch.setattr(healthcheck, "check_tcp_port", lambda host, port, timeout=3.0: False)
    assert healthcheck.wait_for_services(timeout_s=0.1, retry_delay_s=0.05) is False


def test_esp32_hardware_toolchain_configured():
    """Verifies that the ESP32 PlatformIO hardware build toolchain is authoritatively configured."""
    pio_ini = REPO_ROOT / "iot-firmware" / "platformio.ini"
    assert pio_ini.exists(), "platformio.ini must be present in iot-firmware"
    content = pio_ini.read_text(encoding="utf-8")
    assert "platform = espressif32" in content
    assert "board = esp32dev" in content
    assert "framework = arduino" in content
    assert (REPO_ROOT / "iot-firmware" / "src" / "main.cpp").exists()
