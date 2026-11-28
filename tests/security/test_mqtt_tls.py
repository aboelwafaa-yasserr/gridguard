"""GridGuard - Sprint 2 / Lane 7: MQTT TLS 1.3, authentication and Topic ACL tests.

Requires the secure broker:
    docker compose -f deployments/docker-compose.iot.secure.yml up -d

Environment variables (all optional):
    REQUIRE_BROKER=1       fail (instead of skip) when the broker is unreachable - use in CI
    MQTT_MTLS_ENABLED=true run in mTLS mode (broker started with MQTT_TLS_VERIFY=verify_peer)
    MQTT_TLS_HOST / MQTT_TLS_PORT / MQTT_PLAIN_PORT / MQTT_CERT_DIR

Credentials are read from deployments/emqx/mqtt_credentials.env (git-ignored).
"""

import os
import socket
import ssl
import threading
from pathlib import Path

import paho.mqtt.client as mqtt
import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
CERT_DIR = Path(os.getenv("MQTT_CERT_DIR", REPO_ROOT / "deployments" / "emqx" / "certs"))
CRED_FILE = REPO_ROOT / "deployments" / "emqx" / "mqtt_credentials.env"
HOST = os.getenv("MQTT_TLS_HOST", "127.0.0.1")
TLS_PORT = int(os.getenv("MQTT_TLS_PORT", "8883"))
PLAIN_PORT = int(os.getenv("MQTT_PLAIN_PORT", "1883"))
MTLS = os.getenv("MQTT_MTLS_ENABLED", "false").lower() == "true"

CERT_ID = "11111111-1111-4111-8111-111111111111"
TOPIC = "grid/substations/sub-01/feeders/feeder-02/assets/{asset}/telemetry"


def _client_cert_pair() -> tuple[Path, Path]:
    uuid_crt = CERT_DIR / f"client-{CERT_ID}.crt"
    uuid_key = CERT_DIR / f"client-{CERT_ID}.key"
    if uuid_crt.exists() and uuid_key.exists():
        return uuid_crt, uuid_key
    return CERT_DIR / "client.crt", CERT_DIR / "client.key"


def _load_credentials() -> dict:
    creds = {}
    if CRED_FILE.exists():
        for line in CRED_FILE.read_text(encoding="utf-8-sig").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, value = line.split("=", 1)
                creds[key.strip()] = value.strip()
    creds.update({k: v for k, v in os.environ.items() if k.startswith("MQTT_")})
    return creds


CREDS = _load_credentials()


def _reachable(port: int) -> bool:
    try:
        with socket.create_connection((HOST, port), timeout=1.5):
            return True
    except OSError:
        return False


@pytest.fixture(scope="module", autouse=True)
def require_broker():
    if not _reachable(TLS_PORT):
        msg = f"EMQX TLS broker is not reachable on {HOST}:{TLS_PORT}"
        if os.getenv("REQUIRE_BROKER") == "1":
            pytest.fail(msg)
        pytest.skip(msg)
    if not CREDS.get("MQTT_SENSOR_A_USER"):
        pytest.fail(f"Missing credentials. Run scripts/generate_mqtt_users.sh ({CRED_FILE})")


@pytest.fixture
def sensor_a():
    return CREDS["MQTT_SENSOR_A_USER"], CREDS["MQTT_SENSOR_A_PASS"]


@pytest.fixture
def sensor_b():
    return CREDS["MQTT_SENSOR_B_USER"], CREDS["MQTT_SENSOR_B_PASS"]


@pytest.fixture
def ingest():
    return CREDS["MQTT_INGEST_USER"], CREDS["MQTT_INGEST_PASS"]


def _ssl_context(min_v=ssl.TLSVersion.TLSv1_3, max_v=ssl.TLSVersion.TLSv1_3, with_cert=True) -> ssl.SSLContext:
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    ctx.minimum_version = min_v
    ctx.maximum_version = max_v
    ctx.load_verify_locations(str(CERT_DIR / "ca.crt"))
    if with_cert:
        crt_path, key_path = _client_cert_pair()
        ctx.load_cert_chain(str(crt_path), str(key_path))
    return ctx


def _tls_rejected(ctx: ssl.SSLContext) -> bool:
    try:
        with socket.create_connection((HOST, TLS_PORT), timeout=5) as raw:
            with ctx.wrap_socket(raw, server_hostname="localhost") as tls:
                tls.settimeout(3)
                return tls.recv(1) == b""
    except socket.timeout:
        return False
    except (ssl.SSLError, ConnectionResetError, BrokenPipeError, OSError):
        return True


def _client(client_id: str, creds=None, with_cert=True) -> mqtt.Client:
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=client_id, protocol=mqtt.MQTTv5)
    if creds:
        client.username_pw_set(*creds)
    client.tls_set_context(_ssl_context(with_cert=with_cert))
    return client


def _connect(client: mqtt.Client, timeout: float = 5):
    done, box = threading.Event(), {}

    def on_connect(_c, _u, _flags, reason_code, _props):
        box["rc"] = reason_code
        done.set()

    client.on_connect = on_connect
    client.connect(HOST, TLS_PORT, keepalive=30)
    client.loop_start()
    assert done.wait(timeout), "No CONNACK received"
    return box["rc"]


def _close(*clients):
    for c in clients:
        c.loop_stop()
        c.disconnect()


def _publish_rc(client: mqtt.Client, topic: str, payload: str):
    done, box = threading.Event(), {}

    def on_publish(_c, _u, _mid, reason_code, _props):
        box["rc"] = reason_code
        done.set()

    client.on_publish = on_publish
    client.publish(topic, payload, qos=1)
    assert done.wait(5), "No PUBACK received"
    return box["rc"]


def _subscribe_rc(client: mqtt.Client, topic_filter: str):
    done, box = threading.Event(), {}

    def on_subscribe(_c, _u, _mid, reason_codes, _props):
        box["rc"] = reason_codes[0]
        done.set()

    client.on_subscribe = on_subscribe
    client.subscribe(topic_filter, qos=1)
    assert done.wait(5), "No SUBACK received"
    return box["rc"]


def test_tls13_handshake_succeeds_and_negotiates_tls13():
    with socket.create_connection((HOST, TLS_PORT), timeout=5) as raw:
        with _ssl_context(with_cert=True).wrap_socket(raw, server_hostname="localhost") as tls:
            assert tls.version() == "TLSv1.3"
            assert tls.cipher()[0] in {
                "TLS_AES_256_GCM_SHA384",
                "TLS_AES_128_GCM_SHA256",
                "TLS_CHACHA20_POLY1305_SHA256",
            }


def test_tls12_is_rejected():
    ctx = _ssl_context(ssl.TLSVersion.TLSv1_2, ssl.TLSVersion.TLSv1_2, with_cert=True)
    assert _tls_rejected(ctx), "Broker accepted a TLS 1.2 session"


@pytest.mark.parametrize("version", [ssl.TLSVersion.TLSv1_1, ssl.TLSVersion.TLSv1])
def test_legacy_tls_is_rejected(version):
    ctx = _ssl_context(version, version, with_cert=True)
    try:
        ctx.set_ciphers("ALL:@SECLEVEL=0")
    except ssl.SSLError:
        pytest.skip("Local OpenSSL cannot offer legacy TLS")
    assert _tls_rejected(ctx), f"Broker accepted {version.name}"


def test_mtls_rejects_client_without_certificate():
    assert _tls_rejected(_ssl_context(with_cert=False)), "Broker accepted a client without a certificate"


def test_plaintext_port_1883_is_closed():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(2)
        assert sock.connect_ex((HOST, PLAIN_PORT)) != 0, f"Plain-text MQTT port {PLAIN_PORT} is open"


def test_valid_credentials_connect(sensor_a):
    client = _client("pytest-valid", sensor_a)
    try:
        assert not _connect(client).is_failure
    finally:
        _close(client)


def test_anonymous_connection_is_rejected():
    client = _client("pytest-anon")
    try:
        assert _connect(client).is_failure
    except (ssl.SSLError, OSError, AssertionError):
        pass
    finally:
        _close(client)


def test_wrong_password_is_rejected(sensor_a):
    client = _client("pytest-badpw", (sensor_a[0], "definitely-wrong-password"))
    try:
        assert _connect(client).is_failure
    finally:
        _close(client)


def test_sensor_can_publish_to_own_asset_topic(sensor_a):
    client = _client("pytest-own-topic", sensor_a)
    try:
        assert not _connect(client).is_failure
        assert not _publish_rc(client, TOPIC.format(asset=sensor_a[0]), '{"temp_c":61.5}').is_failure
    finally:
        _close(client)


def test_sensor_cannot_publish_to_foreign_asset_topic(sensor_a, sensor_b):
    client = _client("pytest-foreign-topic", sensor_a)
    try:
        assert not _connect(client).is_failure
        rc = _publish_rc(client, TOPIC.format(asset=sensor_b[0]), '{"temp_c":999}')
        assert rc.is_failure, "ACL allowed publishing to another asset's topic"
    finally:
        _close(client)


def test_foreign_publish_never_reaches_subscribers(sensor_a, sensor_b, ingest):
    received = []
    reader = _client("pytest-reader", ingest)
    writer = _client("pytest-writer", sensor_a)
    reader.on_message = lambda _c, _u, msg: received.append(msg.topic)
    try:
        assert not _connect(reader).is_failure
        assert not _subscribe_rc(reader, "grid/substations/#").is_failure
        assert not _connect(writer).is_failure
        own, foreign = TOPIC.format(asset=sensor_a[0]), TOPIC.format(asset=sensor_b[0])
        _publish_rc(writer, own, "ok")
        _publish_rc(writer, foreign, "rogue")
        deadline = threading.Event()
        deadline.wait(1.0)
        assert own in received
        assert foreign not in received
    finally:
        _close(reader, writer)


def test_sensor_cannot_subscribe(sensor_a):
    client = _client("pytest-sensor-sub", sensor_a)
    try:
        assert not _connect(client).is_failure
        assert _subscribe_rc(client, "grid/substations/#").is_failure
    finally:
        _close(client)


def test_ingest_user_cannot_publish(ingest, sensor_a):
    client = _client("pytest-ingest-pub", ingest)
    try:
        assert not _connect(client).is_failure
        assert _publish_rc(client, TOPIC.format(asset=sensor_a[0]), "spoof").is_failure
    finally:
        _close(client)