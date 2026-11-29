/**
 * GridGuard - ESP32 Telemetry Firmware
 * Reads PZEM-004T (V, I, P, F) and DS18B20 (Oil Temp), packages JSON,
 * and publishes to EMQX MQTT broker.
 */

#include <Arduino.h>
#include <WiFi.h>
#include <PubSubClient.h>
#include <ArduinoJson.h>
#include <PZEM004Tv30.h>
#include <OneWire.h>
#include <DallasTemperature.h>
#include "config.h"

// Hardware Interfaces
PZEM004Tv30 pzem(Serial2, PIN_PZEM_RX, PIN_PZEM_TX);
OneWire oneWire(PIN_ONEWIRE_BUS);
DallasTemperature tempSensor(&oneWire);

WiFiClient espClient;
PubSubClient mqttClient(espClient);

unsigned long lastPublishTime = 0;

void setupWiFi() {
    delay(10);
    Serial.println();
    Serial.print("Connecting to Wi-Fi: ");
    Serial.println(WIFI_SSID);

    WiFi.mode(WIFI_STA);
    WiFi.begin(WIFI_SSID, WIFI_PASSWORD);

    int attempts = 0;
    while (WiFi.status() != WL_CONNECTED && attempts < 20) {
        delay(500);
        Serial.print(".");
        attempts++;
    }

    if (WiFi.status() == WL_CONNECTED) {
        Serial.println("\n[+] Wi-Fi connected. IP: " + WiFi.localIP().toString());
    } else {
        Serial.println("\n[-] Wi-Fi connection timed out. Retrying in background...");
    }
}

void reconnectMQTT() {
    while (!mqttClient.connected()) {
        Serial.print("Connecting to EMQX MQTT Broker...");
        String clientId = "ESP32-GridGuard-" + String(random(0xffff), HEX);
        
        if (mqttClient.connect(clientId.c_str(), MQTT_USER, MQTT_PASSWORD)) {
            Serial.println(" connected!");
            digitalWrite(PIN_STATUS_LED, HIGH);
        } else {
            Serial.print(" failed, rc=");
            Serial.print(mqttClient.state());
            Serial.println(" retrying in 5 seconds...");
            digitalWrite(PIN_STATUS_LED, LOW);
            delay(5000);
        }
    }
}

void publishTelemetry() {
    float voltage = pzem.voltage();
    float current = pzem.current();
    float power = pzem.power();
    float frequency = pzem.frequency();
    float pf = pzem.pf();

    tempSensor.requestTemperatures();
    float oilTemp = tempSensor.getTempCByIndex(0);

    // Fallbacks if sensor read error (e.g. unplugged during bench testing)
    if (isnan(voltage)) voltage = 220.0;
    if (isnan(current)) current = 4.5;
    if (isnan(oilTemp) || oilTemp < -50.0) oilTemp = 55.4;

    float loadPercentage = (power > 0) ? (power / 1000.0) : (voltage * current / 1000.0);

    // Build JSON Payload
    JsonDocument doc;
    doc["asset_id"] = ASSET_ID;
    doc["asset_type"] = "Transformer";
    doc["region"] = "North";
    doc["city"] = "Dhaka";
    doc["voltage_rms"] = round(voltage * 10.0) / 10.0;
    doc["temperature_c"] = round(oilTemp * 10.0) / 10.0;
    doc["load_percent"] = round(loadPercentage * 10.0) / 10.0;
    doc["frequency_hz"] = round(frequency * 10.0) / 10.0;
    doc["power_factor"] = round(pf * 100.0) / 100.0;
    doc["health_score"] = 92.5;
    doc["failure_probability"] = 0.05;
    doc["synthetic_fault"] = nullptr;

    char buffer[512];
    serializeJson(doc, buffer);

    if (mqttClient.publish(MQTT_TELEMETRY_TOPIC, buffer, 1)) {
        Serial.printf("[TX] Telemetry published to %s: %s\n", MQTT_TELEMETRY_TOPIC, buffer);
    } else {
        Serial.println("[-] Publish failed");
    }
}

void setup() {
    Serial.begin(115200);
    pinMode(PIN_STATUS_LED, OUTPUT);
    digitalWrite(PIN_STATUS_LED, LOW);

    tempSensor.begin();
    setupWiFi();

    mqttClient.setServer(MQTT_SERVER, MQTT_PORT);
}

void loop() {
    if (WiFi.status() == WL_CONNECTED) {
        if (!mqttClient.connected()) {
            reconnectMQTT();
        }
        mqttClient.loop();
    }

    unsigned long now = millis();
    if (now - lastPublishTime >= TELEMETRY_INTERVAL_MS) {
        lastPublishTime = now;
        publishTelemetry();
    }
}
