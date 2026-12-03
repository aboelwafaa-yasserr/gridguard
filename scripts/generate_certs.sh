#!/usr/bin/env bash
set -euo pipefail

export PATH="/usr/bin:$PATH"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
CERT_DIR="${CERT_DIR:-${REPO_ROOT}/deployments/emqx/certs}"

mkdir -p "${CERT_DIR}"
cd "${CERT_DIR}"

openssl genrsa -out ca.key 4096
openssl req -x509 -new -nodes -key ca.key -sha256 -days 3650 \
-subj "/C=EG/ST=Cairo/L=Cairo/O=GridGuard/OU=IoT-CA/CN=GridGuard-MQTT-CA" \
-out ca.crt

cat > server.ext <<'EOF'
authorityKeyIdentifier=keyid,issuer
basicConstraints=CA:FALSE
keyUsage = digitalSignature, nonRepudiation, keyEncipherment, dataEncipherment
extendedKeyUsage = serverAuth
subjectAltName = @alt_names

[alt_names]
DNS.1 = localhost
DNS.2 = emqx
IP.1 = 127.0.0.1
EOF

openssl genrsa -out server.key 2048
openssl req -new -key server.key \
-subj "/C=EG/ST=Cairo/L=Cairo/O=GridGuard/OU=Broker/CN=localhost" \
-out server.csr
openssl x509 -req -in server.csr -CA ca.crt -CAkey ca.key -CAcreateserial \
-out server.crt -days 825 -sha256 -extfile server.ext

cat > client.ext <<'EOF'
authorityKeyIdentifier=keyid,issuer
basicConstraints=CA:FALSE
keyUsage = digitalSignature, keyEncipherment
extendedKeyUsage = clientAuth
subjectAltName = @alt_names

[alt_names]
DNS.1 = gridguard-client
EOF

openssl genrsa -out client.key 2048
openssl req -new -key client.key \
-subj "/C=EG/ST=Cairo/L=Cairo/O=GridGuard/OU=Devices/CN=gridguard-client" \
-out client.csr
openssl x509 -req -in client.csr -CA ca.crt -CAkey ca.key -CAcreateserial \
-out client.crt -days 825 -sha256 -extfile client.ext

rm -f server.csr server.ext client.csr client.ext ca.srl
chmod 600 ca.key server.key client.key || true
chmod 644 ca.crt server.crt client.crt || true

echo "[INFO] Certificates generated in ${CERT_DIR}"
ls -la "${CERT_DIR}"