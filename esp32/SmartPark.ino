#include <WiFi.h>
#include <HTTPClient.h>

// Configure these values locally. Do not commit Wi-Fi credentials.
const char* ssid = "YOUR_WIFI_SSID";
const char* password = "YOUR_WIFI_PASSWORD";
const char* SERVER_URL = "http://YOUR_LAPTOP_IP:8000";

const int TRIG[2] = {18, 21};
const int ECHO[2] = {19, 22};
const int SPACE_ID[2] = {1, 2};
const float THRESHOLD_CM[2] = {15.0, 15.0};

int stableState[2] = {-1, -1};
int candidateState[2] = {-1, -1};
int consecutiveReadings[2] = {0, 0};
int lastSentState[2] = {-1, -1};

float measureDistance(int trigPin, int echoPin) {
  digitalWrite(trigPin, LOW);
  delayMicroseconds(2);
  digitalWrite(trigPin, HIGH);
  delayMicroseconds(10);
  digitalWrite(trigPin, LOW);

  unsigned long duration = pulseIn(echoPin, HIGH, 30000);
  if (duration == 0) return -1;

  return duration * 0.0343 / 2.0;
}

bool sendOccupancy(int spaceId, bool occupied) {
  if (WiFi.status() != WL_CONNECTED) {
    Serial.println("Wi-Fi disconnected");
    return false;
  }

  HTTPClient http;
  String url = String(SERVER_URL) + "/spaces/" + String(spaceId) + "/occupancy";

  http.begin(url);
  http.setTimeout(3000);
  http.addHeader("Content-Type", "application/json");

  String payload = occupied
    ? "{\"is_occupied\":true}"
    : "{\"is_occupied\":false}";

  int responseCode = http.POST(payload);
  Serial.printf("Space %d HTTP response: %d\n", spaceId, responseCode);
  http.end();

  return responseCode >= 200 && responseCode < 300;
}

void setup() {
  Serial.begin(115200);

  for (int i = 0; i < 2; i++) {
    pinMode(TRIG[i], OUTPUT);
    pinMode(ECHO[i], INPUT);
    digitalWrite(TRIG[i], LOW);
  }

  WiFi.begin(ssid, password);

  Serial.print("Connecting to Wi-Fi");
  unsigned long start = millis();

  while (WiFi.status() != WL_CONNECTED &&
         millis() - start < 15000) {
    delay(500);
    Serial.print(".");
  }

  Serial.println();
  if (WiFi.status() == WL_CONNECTED) {
    Serial.println("Wi-Fi connected!");
    Serial.print("ESP32 IP: ");
    Serial.println(WiFi.localIP());
  } else {
    Serial.println("Wi-Fi connection failed");
  }
}

void loop() {
  if (WiFi.status() != WL_CONNECTED) {
    WiFi.reconnect();
  }

  for (int i = 0; i < 2; i++) {
    float distance = measureDistance(TRIG[i], ECHO[i]);
    int observed;

    if (distance < 0) {
      observed = 0;
      Serial.printf("A%d: No echo - Available\n", SPACE_ID[i]);
    } else {
      observed = distance < THRESHOLD_CM[i] ? 1 : 0;
      Serial.printf(
        "A%d: %.1f cm - %s\n",
        SPACE_ID[i],
        distance,
        observed ? "Occupied" : "Available"
      );
    }

    if (candidateState[i] == observed) {
      consecutiveReadings[i]++;
    } else {
      candidateState[i] = observed;
      consecutiveReadings[i] = 1;
    }

    if (consecutiveReadings[i] >= 3) {
      stableState[i] = observed;
    }

    if (stableState[i] != -1 &&
        stableState[i] != lastSentState[i]) {
      bool success = sendOccupancy(
        SPACE_ID[i],
        stableState[i] == 1
      );

      if (success) {
        lastSentState[i] = stableState[i];
        Serial.printf("A%d: Backend updated successfully\n", SPACE_ID[i]);
      } else {
        Serial.printf("A%d: HTTP update failed - will retry\n", SPACE_ID[i]);
      }
    }

    delay(70);
  }

  delay(500);
}
