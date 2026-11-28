# GridGuard ESP32 IoT Firmware

Firmware toolchain and embedded client for smart grid edge devices and sensors (Sprint 2 - Lane 6 & 7).

## 1. Hardware Architecture & Sensors
* **Microcontroller:** ESP32 DevKit V1 (Tensilica Xtensa Dual-Core 32-bit LX6)
* **Power & Energy Metering:** PZEM-004T v3.0 (AC 80-260V, 0-100A Current Transformer)
  * Serial Communication: Hardware UART2 (RX2: GPIO 16, TX2: GPIO 17)
  * Measures: Voltage (RMS), Current (RMS), Active Power, Frequency, Power Factor.
* **Temperature Monitoring:** Dallas DS18B20 1-Wire Digital Probe (GPIO 4)
  * Measures: Substation Transformer Top Oil Temperature.
* **Network & Security:** Wi-Fi (802.11 b/g/n) with MQTT over TCP/TLS to EMQX Broker.

---

## 2. PlatformIO Build Toolchain Configuration
The project is configured for compilation and flashing using **PlatformIO Core**:

```bash
# 1. Install PlatformIO CLI (if not already installed)
pip install platformio

# 2. Build / Compile firmware for ESP32
cd iot-firmware
pio run

# 3. Flash to connected ESP32 board
pio run --target upload

# 4. Open Serial Monitor at 115200 baud
pio device monitor -b 115200
```

---

## 3. Telemetry MQTT Topic Specification
The firmware transmits structured JSON payloads conforming to the GridGuard topic namespace:
```text
grid/substations/sub-north/feeders/feeder-dhaka/assets/ast-trf-001/telemetry
```

Sample JSON Telemetry:
```json
{
  "asset_id": "ast-trf-001",
  "asset_type": "Transformer",
  "region": "North",
  "city": "Dhaka",
  "voltage_rms": 224.5,
  "temperature_c": 55.4,
  "load_percent": 68.2,
  "frequency_hz": 50.0,
  "power_factor": 0.98,
  "health_score": 92.5,
  "failure_probability": 0.05,
  "synthetic_fault": null
}
```
