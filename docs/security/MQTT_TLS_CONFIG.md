# MQTT Telemetry Security Specification: TLS 1.3, mTLS & Topic ACL

**Sprint 2 / Lane 7:** IoT & Communication Security  
**Role:** Student 6: Cybersecurity Engineer 2 (IoT & Network Security)  
**Target Platform:** EMQX Broker 5.8.x  
**Security Standards:** TLS 1.3 (RFC 8446), NIST SP 800-52r2, OWASP IoT Top 10  

---

## 1. Overview & Objectives

In the GridGuard smart grid architecture, thousands of IoT sensor nodes transmit critical electrical telemetry (voltage, current, power factor, transformer oil temperature, vibration) over MQTT. Securing this communication channel is vital to prevent eavesdropping, telemetry spoofing, replay attacks, and cross-asset tampering.

This specification details the hardened security configuration for the EMQX 5.8.x telemetry broker:
1. **Mandatory TLS 1.3:** Encryption on standard secure port `8883`. Legacy SSL/TLS (1.0, 1.1, 1.2) and unencrypted port `1883` are strictly disabled.
2. **Mutual TLS (mTLS):** Client certificate authentication ensuring only cryptographically verified hardware devices can initiate a TLS handshake.
3. **Role-Based Authentication:** Disabling anonymous connections; requiring bcrypt-hashed credentials loaded from a secure bootstrap database.
4. **Strict Topic Access Control (ACL):** Fine-grained, dynamic authorization restricting sensor nodes to publish exclusively to their assigned asset topic (`${username}` substitution), coupled with a **Default Deny** rule.

---

## 2. Deliverables Summary

| Deliverable File | Role & Function |
|---|---|
| `deployments/emqx/emqx.conf` | Core EMQX 5.8.x broker configuration enforcing TLS 1.3, disabling plaintext/dashboard listeners, and configuring auth/ACL backends. |
| `deployments/emqx/acl.conf` | Fine-grained Topic Access Control rules with dynamic `${username}` binding and default deny fallback. |
| `deployments/docker-compose.iot.secure.yml` | Production-ready Docker Compose orchestrating the secure EMQX broker with TLS certificates and volume mounts. |
| `scripts/generate_certs.sh` | Automated OpenSSL PKI script generating Root CA, SAN server certificate, and client certificate pairs. |
| `scripts/generate_mqtt_users.sh` | Automated credential generator bootstrapping EMQX user database and test environments. |
| `tests/security/test_mqtt_tls.py` | Automated security test suite (14 test cases) verifying TLS 1.3 negotiation, protocol rejection, and ACL boundaries. |
| `docs/security/MQTT_TLS_CONFIG.md` | Comprehensive architectural and operational documentation. |

---

## 3. Network Architecture & Port Strategy

```
  +-------------------------------------------------------------------------+
  |                          GridGuard Network                              |
  |                                                                         |
  |   +-------------------+                     +-----------------------+   |
  |   |  IoT Sensor Node  |                     |  Backend Ingest Node  |   |
  |   | (Asset UUID Cert) |                     |   (gridguard-ingest)  |   |
  |   +---------+---------+                     +-----------+-----------+   |
  |             |                                           |               |
  |             | TLS 1.3 (Port 8883)                       |               |
  |             | mTLS + Username/Password                  |               |
  |             v                                           v               |
  |   +-----------------------------------------------------------------+   |
  |   |                       EMQX Broker 5.8.x                         |   |
  |   |                                                                 |   |
  |   |   [Listener 8883: SSL/TLS 1.3 Only]                             |   |
  |   |   - Cipher: TLS_AES_256_GCM_SHA384                              |   |
  |   |   - Client Verification: verify_peer (mTLS)                     |   |
  |   |                                                                 |   |
  |   |   [Listener 1883: Plaintext TCP] ---> DISABLED (enable = false) |   |
  |   |   [Listener 8083/8084: WS/WSS]   ---> DISABLED (enable = false) |   |
  |   |   [Dashboard 18083: HTTP]        ---> DISABLED (bind = 0)       |   |
  |   +-----------------------------------------------------------------+   |
  +-------------------------------------------------------------------------+
```

### Listeners Configuration:
* **Port 8883 (SSL/TLS):** The single exposed ingress listener. Configured with `verify = verify_peer` and `fail_if_no_peer_cert = true` for hardware mutual authentication.
* **Port 1883 (TCP Plaintext):** Explicitly disabled (`enable = false`) to guarantee that unencrypted MQTT traffic cannot traverse any network interface.
* **Ports 8083 / 8084 (WebSocket / WSS):** Disabled (`enable = false`) to eliminate web-based exposure.
* **Port 18083 (HTTP Dashboard):** Bound to `0` (`listeners.http.bind = 0`) to prevent unauthenticated access or credential brute-forcing against the web console.

---

## 4. Public Key Infrastructure (PKI) & Certificates

Certificates are generated via `scripts/generate_certs.sh` with strict X.509 v3 extensions:

```
  +--------------------------------------------------------------------+
  |                     Root Certificate Authority                      |
  |                   CN = GridGuard-MQTT-CA (4096-bit)                |
  +-------------------+----------------------------+-------------------+
                      |                            |
       Signs (SHA-256)|              Signs (SHA-256)|
                      v                            v
  +-------------------------------+    +-------------------------------+
  |       Server Certificate      |    |       Client Certificate      |
  |       CN = localhost          |    |       CN = gridguard-client   |
  |  extendedKeyUsage = serverAuth|    |  extendedKeyUsage = clientAuth|
  |  SAN = localhost, emqx, 127.0.0.1  |  SAN = gridguard-client       |
  +-------------------------------+    +-------------------------------+
```

### Modern Cipher Suites (TLS 1.3 Only):
Per RFC 8446 and NIST guidance, the broker negotiates only authenticated encryption with associated data (AEAD) ciphers:
* `TLS_AES_256_GCM_SHA384`
* `TLS_CHACHA20_POLY1305_SHA256`
* `TLS_AES_128_GCM_SHA256`

---

## 5. Topic Namespace & Access Control (ACL) Rules

### Canonical Telemetry Topic Structure:
All smart grid telemetry follows the standardized multi-tier topic hierarchy:
```text
grid/substations/{substation_id}/feeders/{feeder_id}/assets/{asset_id}/telemetry
```

### ACL Configuration (`deployments/emqx/acl.conf`):
EMQX evaluates ACL rules top-to-bottom; the first match determines the decision:

```erlang
%% Rule 1: Ingestion worker can subscribe to all telemetry topics, but never publish
{allow, {user, "gridguard-ingest"}, subscribe, ["grid/substations/#"]}.
{deny,  {user, "gridguard-ingest"}, publish,   ["#"]}.

%% Rule 2: Sensor nodes can publish only to the exact asset UUID matching their username
{allow, all, publish, ["grid/substations/+/feeders/+/assets/${username}/telemetry"]}.

%% Rule 3: Fail-Closed Default Deny
{deny, all}.
```

### Threat Mitigation:
* **Foreign Asset Spoofing:** A sensor authenticated as `11111111-1111-4111-8111-111111111111` attempting to publish to `.../assets/22222222-2222-4222-8222-222222222222/telemetry` will not match Rule 2, falls through to Rule 3, and is silently dropped / denied.
* **Eavesdropping Prevention:** Sensor nodes cannot subscribe to telemetry (`test_sensor_cannot_subscribe`).
* **Ingest Isolation:** The ingestion service cannot be coerced into publishing synthetic telemetry (`test_ingest_user_cannot_publish`).

---

## 6. Execution & Deployment Guide

### Step 1: Generate PKI Certificates
```bash
bash scripts/generate_certs.sh
```
This produces `ca.crt`, `ca.key`, `server.crt`, `server.key`, `client.crt`, and `client.key` in `deployments/emqx/certs/`.

### Step 2: Generate User Database & Test Credentials
```bash
bash scripts/generate_mqtt_users.sh
```
This generates `auth_bootstrap.csv` for EMQX and `mqtt_credentials.env` for testing.

### Step 3: Launch the Secure Broker
```bash
docker compose -f deployments/docker-compose.iot.secure.yml up -d
```

### Step 4: Run the Automated Security Test Suite
```bash
pytest tests/security/test_mqtt_tls.py -v
```

---

## 7. Security Test Suite Breakdown

The automated test suite in `tests/security/test_mqtt_tls.py` validates 14 discrete security scenarios:

1. `test_tls13_handshake_succeeds_and_negotiates_tls13`: Verifies TLS 1.3 handshake and AEAD cipher negotiation.
2. `test_tls12_is_rejected`: Confirms TLS 1.2 handshakes are rejected.
3. `test_legacy_tls_is_rejected[TLS 1.1]`: Confirms TLS 1.1 handshakes are rejected.
4. `test_legacy_tls_is_rejected[TLS 1.0]`: Confirms TLS 1.0 handshakes are rejected.
5. `test_mtls_rejects_client_without_certificate`: Asserts mTLS denies connections lacking client certificates.
6. `test_plaintext_port_1883_is_closed`: Asserts TCP port 1883 is closed and rejects connections.
7. `test_valid_credentials_connect`: Asserts valid username/password with client cert connects successfully.
8. `test_anonymous_connection_is_rejected`: Asserts anonymous connections are rejected.
9. `test_wrong_password_is_rejected`: Asserts invalid passwords result in connection refusal.
10. `test_sensor_can_publish_to_own_asset_topic`: Confirms sensor publishes to its assigned asset UUID topic.
11. `test_sensor_cannot_publish_to_foreign_asset_topic`: Confirms ACL blocks publishing to foreign asset topics.
12. `test_foreign_publish_never_reaches_subscribers`: Confirms unauthorized telemetry is dropped before reaching subscribers.
13. `test_sensor_cannot_subscribe`: Confirms sensor accounts cannot eavesdrop on grid topics.
14. `test_ingest_user_cannot_publish`: Confirms backend ingest accounts have read-only privileges.
