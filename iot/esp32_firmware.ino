/*
 * ═══════════════════════════════════════════════════════════
 * AgriAI — ESP32 IoT Firmware (USB Serial Mode)
 * Sensors: DHT11, Soil Moisture, pH, Relay (Pump)
 * 
 * ★ ALWAYS prints sensor data to USB Serial
 * ★ No WiFi required — works over USB cable only
 * ★ Optionally POSTs to Flask server if WiFi is available
 * ★ Reads serial commands for pump control (PUMP_ON / PUMP_OFF)
 * ═══════════════════════════════════════════════════════════
 *
 * WIRING:
 *   DHT11 Data    → GPIO 4
 *   Soil Moisture → GPIO 34 (ADC)
 *   pH Sensor     → GPIO 35 (ADC)
 *   Relay (Pump)  → GPIO 26
 *
 * SETUP:
 *   1. Upload to ESP32 via Arduino IDE (one time only)
 *   2. After flashing, just connect USB and run Python backend
 *   3. No Arduino IDE needed during demo!
 *
 * OPTIONAL WiFi (only needed for HTTP mode):
 *   Change WIFI_SSID, WIFI_PASS, SERVER_URL below
 */

#include <WiFi.h>
#include <HTTPClient.h>
#include <ArduinoJson.h>
#include <DHT.h>

// ══════════════════════════════════════
// ⚙️ CONFIGURATION — CHANGE THESE
// ══════════════════════════════════════

const char* WIFI_SSID     = "YOUR_WIFI_SSID";      // ← Your WiFi name (optional)
const char* WIFI_PASS     = "YOUR_WIFI_PASSWORD";   // ← Your WiFi password (optional)
const char* SERVER_URL    = "http://192.168.1.100:5000";  // ← Your PC IP + port (optional)

// Set to false to skip WiFi entirely (USB-only mode)
const bool USE_WIFI = false;

// ══════════════════════════════════════
// PIN DEFINITIONS
// ══════════════════════════════════════

#define DHTPIN          4       // DHT11 data pin
#define DHTTYPE         DHT11
#define SOIL_MOISTURE   34      // Analog pin for soil moisture
#define PH_SENSOR       35      // Analog pin for pH sensor
#define RELAY_PIN       26      // Digital pin for relay/pump

// ══════════════════════════════════════
// TIMING
// ══════════════════════════════════════

#define SEND_INTERVAL   5000    // Send data every 5 seconds (ms)

// ══════════════════════════════════════
// GLOBALS
// ══════════════════════════════════════

DHT dht(DHTPIN, DHTTYPE);
unsigned long lastSend = 0;
bool pumpState = false;

void setup() {
    Serial.begin(115200);
    Serial.println("\n[AgriAI] ESP32 IoT Starting...");
    Serial.println("[AgriAI] Mode: USB Serial");

    // Pin setup
    pinMode(RELAY_PIN, OUTPUT);
    digitalWrite(RELAY_PIN, LOW);  // Pump OFF initially

    // DHT sensor
    dht.begin();

    // WiFi (optional)
    if (USE_WIFI) {
        WiFi.begin(WIFI_SSID, WIFI_PASS);
        Serial.print("[WiFi] Connecting");
        int attempts = 0;
        while (WiFi.status() != WL_CONNECTED && attempts < 20) {
            delay(500);
            Serial.print(".");
            attempts++;
        }

        if (WiFi.status() == WL_CONNECTED) {
            Serial.println("\n[WiFi] Connected!");
            Serial.print("[WiFi] IP: ");
            Serial.println(WiFi.localIP());
        } else {
            Serial.println("\n[WiFi] Not connected — USB-only mode active");
        }
    } else {
        Serial.println("[WiFi] Skipped — USB-only mode");
    }

    Serial.println("[AgriAI] Ready! Sending sensor data via Serial...\n");
}

float readSoilMoisture() {
    int rawValue = analogRead(SOIL_MOISTURE);
    // Convert: 4095 = dry (0%), 0 = wet (100%)
    float moisture = 100.0 - ((rawValue / 4095.0) * 100.0);
    return constrain(moisture, 0, 100);
}

float readPH() {
    // ══ pH SENSOR CALIBRATION ══
    // Adjust these two values using known pH buffer solutions:
    //   1. Dip sensor in pH 7 buffer → note the raw ADC value → set PH7_VOLTAGE
    //   2. Dip sensor in pH 4 buffer → note the raw ADC value → set PH4_VOLTAGE
    // If you only have one buffer, adjust PH_OFFSET until the reading matches.
    
    const float PH7_VOLTAGE = 2.50;   // Voltage at pH 7.0 (typically ~2.5V)
    const float PH4_VOLTAGE = 3.04;   // Voltage at pH 4.0 (typically ~3.04V)
    const float PH_SLOPE = (7.0 - 4.0) / (PH7_VOLTAGE - PH4_VOLTAGE);  // negative slope
    const float PH_OFFSET = 0.0;      // Fine-tune offset: add/subtract to shift reading

    // Read and average multiple samples for stability
    long total = 0;
    for (int i = 0; i < 10; i++) {
        total += analogRead(PH_SENSOR);
        delay(10);
    }
    int rawValue = total / 10;
    
    float voltage = rawValue * (3.3 / 4095.0);
    float ph = 7.0 + ((PH7_VOLTAGE - voltage) * PH_SLOPE) + PH_OFFSET;
    
    // Debug: print raw values for calibration
    Serial.printf("[pH CAL] Raw=%d  Voltage=%.3fV  pH=%.2f\n", rawValue, voltage, ph);
    
    return constrain(ph, 0, 14);
}

void checkSerialCommands() {
    // Read commands from Python backend via USB serial
    if (Serial.available() > 0) {
        String cmd = Serial.readStringUntil('\n');
        cmd.trim();
        cmd.toUpperCase();

        if (cmd == "PUMP_ON" || cmd == "ON") {
            if (!pumpState) {
                digitalWrite(RELAY_PIN, HIGH);
                pumpState = true;
                Serial.println("[PUMP] Turned ON by serial command");
            }
        } else if (cmd == "PUMP_OFF" || cmd == "OFF") {
            if (pumpState) {
                digitalWrite(RELAY_PIN, LOW);
                pumpState = false;
                Serial.println("[PUMP] Turned OFF by serial command");
            }
        } else if (cmd == "STATUS") {
            Serial.printf("[STATUS] Pump=%s\n", pumpState ? "ON" : "OFF");
        }
    }
}

void sendSensorData() {
    // ══ Read sensors (ALWAYS, regardless of WiFi) ══
    float temperature = dht.readTemperature();
    float humidity = dht.readHumidity();
    float moisture = readSoilMoisture();
    float ph = readPH();

    // Check for DHT read errors
    if (isnan(temperature)) temperature = 0;
    if (isnan(humidity)) humidity = 0;

    // ══ Print to Serial in BOTH formats ══

    // Format 1: Human-readable text (for debugging)
    Serial.printf("[DATA] Moisture=%.1f%% | Temp=%.1f°C | Humidity=%.1f%% | pH=%.2f\n",
                  moisture, temperature, humidity, ph);

    // Format 2: JSON (for Python backend parsing)
    StaticJsonDocument<256> doc;
    doc["moisture"]    = round(moisture * 10) / 10.0;
    doc["temperature"] = round(temperature * 10) / 10.0;
    doc["humidity"]    = round(humidity * 10) / 10.0;
    doc["ph"]          = round(ph * 100) / 100.0;

    String jsonStr;
    serializeJson(doc, jsonStr);
    Serial.println(jsonStr);

    // ══ Optional: POST to Flask server via WiFi ══
    if (USE_WIFI && WiFi.status() == WL_CONNECTED) {
        HTTPClient http;
        String url = String(SERVER_URL) + "/update";
        http.begin(url);
        http.addHeader("Content-Type", "application/json");

        int httpCode = http.POST(jsonStr);

        if (httpCode == 200) {
            String response = http.getString();

            // Parse server response for pump command
            StaticJsonDocument<512> respDoc;
            DeserializationError err = deserializeJson(respDoc, response);
            if (!err) {
                const char* pumpCmd = respDoc["pump"];
                if (pumpCmd) {
                    if (strcmp(pumpCmd, "ON") == 0 && !pumpState) {
                        digitalWrite(RELAY_PIN, HIGH);
                        pumpState = true;
                        Serial.println("[PUMP] Turned ON by server");
                    } else if (strcmp(pumpCmd, "OFF") == 0 && pumpState) {
                        digitalWrite(RELAY_PIN, LOW);
                        pumpState = false;
                        Serial.println("[PUMP] Turned OFF by server");
                    }
                }
            }
        } else {
            Serial.printf("[HTTP] POST failed, code: %d\n", httpCode);
        }

        http.end();
    }
}

void loop() {
    // Check for serial commands from Python backend
    checkSerialCommands();

    // Send sensor data at interval
    unsigned long now = millis();
    if (now - lastSend >= SEND_INTERVAL) {
        lastSend = now;
        sendSensorData();
    }
    delay(50);
}
