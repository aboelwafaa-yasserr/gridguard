#ifndef CONFIG_H
#define CONFIG_H

// GridGuard ESP32 Hardware Prototype Configuration
// Substation Asset Telemetry & Sensor Definitions

// Wi-Fi Credentials (overridden via environment or provisioning)
#ifndef WIFI_SSID
#define WIFI_SSID "GridGuard-AP"
#define WIFI_PASSWORD "GridGuardSecurePass123"
#endif

// EMQX MQTT Broker Settings
#ifndef MQTT_SERVER
#define MQTT_SERVER "192.168.1.100"
#define MQTT_PORT 1883
#define MQTT_USER "gridguard_esp32"
#define MQTT_PASSWORD "Esp32SecureMqtt2026"
#endif

// Hardware Identification & Scoping
#define SUBSTATION_ID "sub-north"
#define FEEDER_ID "feeder-dhaka"
#define ASSET_ID "ast-trf-001"

// Telemetry MQTT Topic Namespace matching GridGuard standard:
// grid/substations/{sub_id}/feeders/{feeder_id}/assets/{asset_id}/telemetry
#define MQTT_TELEMETRY_TOPIC "grid/substations/" SUBSTATION_ID "/feeders/" FEEDER_ID "/assets/" ASSET_ID "/telemetry"

// Hardware Pin Definitions for ESP32
#define PIN_PZEM_RX 16
#define PIN_PZEM_TX 17
#define PIN_ONEWIRE_BUS 4
#define PIN_STATUS_LED 2

#define TELEMETRY_INTERVAL_MS 1000 // 1 Hz publish rate

#endif // CONFIG_H
