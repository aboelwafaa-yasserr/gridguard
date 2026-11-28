# GridGuard MQTT Security: TLS 1.3, Authentication & Topic ACL

Sprint 2 / Lane 7 - EMQX 5.8.x

- TLS 1.3 only on port 8883; TLS 1.0/1.1/1.2 refused
- Port 1883, WebSocket, and dashboard disabled
- Mandatory username/password auth and Topic ACL with default deny
- Optional mTLS via MQTT_TLS_VERIFY=verify_peer
- Automated test suite: tests/security/test_mqtt_tls.py
