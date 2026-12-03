#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
EMQX_DIR="${REPO_ROOT}/deployments/emqx"
AUTH_FILE="${EMQX_DIR}/auth_bootstrap.csv"
CRED_FILE="${EMQX_DIR}/mqtt_credentials.env"

mkdir -p "${EMQX_DIR}"

gen_pass() {
  if command -v openssl >/dev/null 2>&1; then
    openssl rand -hex 16
  else
    head -c 16 /dev/urandom | xxd -p
  fi
}

SENSOR_A_USER="11111111-1111-4111-8111-111111111111"
SENSOR_A_PASS="$(gen_pass)"
SENSOR_B_USER="22222222-2222-4222-8222-222222222222"
SENSOR_B_PASS="$(gen_pass)"
INGEST_USER="gridguard-ingest"
INGEST_PASS="$(gen_pass)"

# 1) EMQX bootstrap file (plain format: username,password)
cat > "${AUTH_FILE}" <<EOF
${SENSOR_A_USER},${SENSOR_A_PASS}
${SENSOR_B_USER},${SENSOR_B_PASS}
${INGEST_USER},${INGEST_PASS}
EOF

# 2) Test environment file consumed by test_mqtt_tls.py
cat > "${CRED_FILE}" <<EOF
# GridGuard MQTT Test Credentials (Auto-generated - do not commit)
MQTT_SENSOR_A_USER=${SENSOR_A_USER}
MQTT_SENSOR_A_PASS=${SENSOR_A_PASS}
MQTT_SENSOR_B_USER=${SENSOR_B_USER}
MQTT_SENSOR_B_PASS=${SENSOR_B_PASS}
MQTT_INGEST_USER=${INGEST_USER}
MQTT_INGEST_PASS=${INGEST_PASS}
EOF

chmod 600 "${AUTH_FILE}" "${CRED_FILE}" || true

echo "[INFO] Generated credentials:"
echo "  - Bootstrap file: ${AUTH_FILE}"
echo "  - Credentials env: ${CRED_FILE}"
