#include <WiFi.h>
#include <HTTPClient.h>
#include <ArduinoJson.h>

// --- Configuration ---
#define WIFI_SSID     "YOUR_WIFI_SSID"
#define WIFI_PASS     "YOUR_WIFI_PASSWORD"
#define SERVER_URL    "http://192.168.1.100:5000/api/reading"
#define MAINS_VOLTAGE 230.0   // Change to 120.0 for US
#define CT_RATIO      30.0    // SCT-013-030: 30A input / 1V output
#define ADC_COUNTS    4096    // ESP32 ADC is 12-bit
#define ADC_VREF      3.3     // ESP32 ADC reference voltage
#define ADC_PIN       34      // GPIO34 (ADC1_CH6, input-only pin)
#define SAMPLE_COUNT  1000    // Samples per measurement
#define SEND_INTERVAL 5000    // Post every 5 seconds

unsigned long lastSend = 0;

float readCurrentRMS() {
    long sumSq = 0;
    int bias = ADC_COUNTS / 2; // Midpoint from voltage divider

    for (int i = 0; i < SAMPLE_COUNT; i++) {
        int raw = analogRead(ADC_PIN);
        int centered = raw - bias;
        sumSq += (long)centered * centered;
        delayMicroseconds(200); // ~5kHz sample rate, covers 50/60Hz well
    }

    float meanSq = (float)sumSq / SAMPLE_COUNT;
    float rmsADC = sqrt(meanSq);

    // Convert ADC counts to voltage, then to current via CT ratio
    float rmsVoltage = (rmsADC / ADC_COUNTS) * ADC_VREF;
    float rmsCurrent = rmsVoltage * CT_RATIO; // 1V output = 30A

    return rmsCurrent;
}

void connectWiFi() {
    WiFi.begin(WIFI_SSID, WIFI_PASS);
    while (WiFi.status() != WL_CONNECTED) { delay(500); }
    Serial.printf("WiFi connected, IP: %s\n", WiFi.localIP().toString().c_str());
}

void setup() {
    Serial.begin(115200);
    connectWiFi();
}

void loop() {
    if (millis() - lastSend < SEND_INTERVAL) return;
    lastSend = millis();

    float amps = readCurrentRMS();
    float watts = amps * MAINS_VOLTAGE;

    // Filter noise: if below 0.05A, treat as zero
    if (amps < 0.05) { amps = 0; watts = 0; }

    Serial.printf("Current: %.2f A, Power: %.1f W\n", amps, watts);

    if (WiFi.status() != WL_CONNECTED) { connectWiFi(); }

    HTTPClient http;
    http.begin(SERVER_URL);
    http.addHeader("Content-Type", "application/json");

    JsonDocument doc;
    doc["amps"] = round(amps * 100.0) / 100.0;
    doc["watts"] = round(watts * 10.0) / 10.0;
    doc["voltage"] = MAINS_VOLTAGE;

    char buf[128];
    serializeJson(doc, buf);

    int code = http.POST(buf);
    if (code != 200) {
        Serial.printf("POST failed: %d\n", code);
    }
    http.end();
}
