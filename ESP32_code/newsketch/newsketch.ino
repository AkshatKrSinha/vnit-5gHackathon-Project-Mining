/*
  OmniRod Final MQTT Client
  - MPU-9250 (Kris Winer Library), ADS1115, and HX711 sensors.
  - CRITICAL FIX: Magnetometer and sensor fusion (Roll, Pitch, Yaw) are disabled
    to prevent I2C bus crashes and ensure stability.
  - Publishes a core JSON payload at 10Hz via MQTT.
*/

// Core Libraries
#include <Wire.h>
#include <WiFi.h>
#include <PubSubClient.h>
#include <ArduinoJson.h>

// Sensor Libraries
#include "MPU9250.h"       // The CORRECT, verified MPU-9250 library
#include "ADS1X15.h"       // Your existing ADS1115 library

// --- Network Configuration ---
const char* ssid = "stark";
const char* password = "stark1234";
const char* mqttBroker = "192.168.137.1"; // << IMPORTANT: Use your laptop's current IP
const int mqttPort = 1883;
const char* mqttTopic = "omnirod/data";

// --- Client Objects ---
WiFiClient espClient;
PubSubClient client(espClient);
MPU9250 myIMU(MPU9250_ADDRESS_AD0, Wire);
ADS1115 ads(0x48);

// --- Global Variables ---
unsigned long payloadCounter = 0;
const int DATA_PIN = 25;
const int CLOCK_PIN = 23;
long hx711_offset = 0;
float hx711_scale = 420.0;
unsigned long lastTime = 0;
unsigned long timerDelay = 100; // 100ms for 10Hz

// Potentiometer & Soil Moisture Configuration
const float SLIDER_LENGTH_MM = 30.0;
const float MAX_ADC_VALUE_POT1 = 18804.0;
const float MAX_ADC_VALUE_POT2 = 26330.0;
const float MIN_SOIL_MOISTURE_ADC = 23540.0;
const float MAX_SOIL_MOISTURE_ADC = 11532.0;

// --- INCLINOMETER VARIABLES (NEW) ---
float currentPitch = 0.0;
float currentRoll = 0.0;
unsigned long lastUpdateMicros = 0;
// Complementary filter constants
const float GYRO_WEIGHT = 0.98; // How much to trust the gyro (0 to 1)
const float ACCEL_WEIGHT = 1.0 - GYRO_WEIGHT; // How much to trust the accelerometer

// Function declarations
void setupSensors();
void setupWiFi();
void setupMQTT();
void readAndPublishData();
void reconnect();
boolean is_ready();
long read_hx711();
void tare();
// --- NEW: Inclination Calculation Function ---
void calculateInclination();

void setup() {
  Serial.begin(115200);
  while (!Serial);
  delay(1000);
  Serial.println("--- Initializing Final OmniRod MQTT Client (Magnetometer Disabled) ---");

  setupSensors();
  setupWiFi();
  setupMQTT();

  // --- NEW: Initialize lastUpdateMicros for delta time calculation ---
  lastUpdateMicros = micros();

  Serial.println("\n✅ All systems ready. Starting data transmission...");
}

void loop() {
  if (!client.connected()) {
    reconnect();
  }
  client.loop();

  if ((millis() - lastTime) >= timerDelay) {
    lastTime = millis();
    readAndPublishData();
  }
}

void setupSensors() {
  Serial.println("Initializing sensors...");
  Wire.begin();
  delay(100); // <-- ADD THIS LINE
  delay(1000);

  // --- MPU-9250 (IMU) Initialization ---
  byte c = myIMU.readByte(MPU9250_ADDRESS_AD0, WHO_AM_I_MPU9250);
  Serial.print("IMU WHO_AM_I is: 0x");
  Serial.println(c, HEX);

  if (c == 0x75 || c == 0x71) {
    Serial.printf("SUCCESS: IMU (ID: 0x%X) is online!\n", c);
    // --- CRITICAL FIX: ONLY initialize the core MPU, NOT the magnetometer ---
    myIMU.initMPU9250(); 
    Serial.println("MPU Core (Accel/Gyro) initialized.");
    myIMU.getAres();
    myIMU.getGres();
  } else {
    Serial.println("FAILURE: Could not connect to IMU. Halting.");
    while (1);
  }

  // --- ADS1115 (ADC) Initialization ---
  if (ads.begin() && ads.isConnected()) {
    ads.setGain(1); ads.setDataRate(4); ads.setMode(0);
    Serial.println("SUCCESS: ADS1115 is online!");
  } else {
    Serial.println("FAILURE: Could not connect to ADS1115. Halting.");
    while (1);
  }

  // --- HX711 (Load Cell) Initialization ---
  pinMode(CLOCK_PIN, OUTPUT); pinMode(DATA_PIN, INPUT);
  digitalWrite(CLOCK_PIN, LOW);
  tare();
  Serial.println("SUCCESS: HX711 is online!");
}

void setupWiFi() {
  Serial.print("Connecting to WiFi");
  WiFi.begin(ssid, password);
  while (WiFi.status() != WL_CONNECTED) { delay(500); Serial.print("."); }
  Serial.println("\nConnected!");
  Serial.print("IP address: "); Serial.println(WiFi.localIP());
}

void setupMQTT() {
  client.setServer(mqttBroker, mqttPort);
}

void readAndPublishData() {
  payloadCounter++;
  DynamicJsonDocument doc(1024); // Increased size slightly to accommodate new fields

  // --- MPU9250 Data ---
  if (myIMU.readByte(MPU9250_ADDRESS_AD0, INT_STATUS) & 0x01) {
    myIMU.readAccelData(myIMU.accelCount);
    myIMU.ax = (float)myIMU.accelCount[0] * myIMU.aRes;
    myIMU.ay = (float)myIMU.accelCount[1] * myIMU.aRes;
    myIMU.az = (float)myIMU.accelCount[2] * myIMU.aRes;

    myIMU.readGyroData(myIMU.gyroCount);
    myIMU.gx = (float)myIMU.gyroCount[0] * myIMU.gRes;
    myIMU.gy = (float)myIMU.gyroCount[1] * myIMU.gRes;
    myIMU.gz = (float)myIMU.gyroCount[2] * myIMU.gRes;

    // --- NEW: Calculate Inclination here after reading raw MPU data ---
    calculateInclination();
  }
  JsonObject mpu = doc.createNestedObject("mpu9250");
  JsonObject accel = mpu.createNestedObject("accelerometer");
  accel["x"] = myIMU.ax; accel["y"] = myIMU.ay; accel["z"] = myIMU.az;
  JsonObject gyro = mpu.createNestedObject("gyroscope");
  gyro["x"] = myIMU.gx; gyro["y"] = myIMU.gy; gyro["z"] = myIMU.gz;
  
  // --- NEW: Add inclination data to JSON payload ---
  JsonObject inclination = mpu.createNestedObject("inclination");
  inclination["pitch_deg"] = currentPitch;
  inclination["roll_deg"] = currentRoll;
  // Yaw is not included due to disabled magnetometer and drift issues with gyro-only calculation
  // inclination["yaw_deg"] = currentYaw; // If you ever add magnetometer or other reference

  // --- ADS1115 Data ---
  JsonObject ads_data = doc.createNestedObject("ads1115");
  int16_t adc0 = ads.readADC(0); int16_t adc1 = ads.readADC(1); int16_t adc2 = ads.readADC(2);
  ads_data["adc0_raw"] = adc0; ads_data["adc1_raw"] = adc1; ads_data["adc2_raw"] = adc2;
  ads_data["slider1_displacement_mm"] = (adc0 / MAX_ADC_VALUE_POT1) * SLIDER_LENGTH_MM;
  float smp = ((float)adc1 - MIN_SOIL_MOISTURE_ADC) / (MAX_SOIL_MOISTURE_ADC - MIN_SOIL_MOISTURE_ADC) * 100.0;
  if (smp < 0) smp = 0; if (smp > 100) smp = 100;
  ads_data["soil_moisture_percent"] = smp;
  ads_data["slider2_displacement_mm"] = (adc2 / MAX_ADC_VALUE_POT2) * SLIDER_LENGTH_MM;
  
  // --- HX711 Data ---
  JsonObject hx711 = doc.createNestedObject("hx711");
  long raw_hx = 0; float weight_g = 0.0;
  if (is_ready()) { raw_hx = read_hx711(); weight_g = (raw_hx - hx711_offset) / hx711_scale; }
  hx711["raw_value"] = raw_hx; hx711["weight_g"] = weight_g;
  
  // --- Metadata ---
  doc["timestamp"] = millis();
  doc["device_id"] = "ESP32_OMNIROD_001";
  
  char jsonBuffer[768]; // Increased buffer size to accommodate new inclination data
  size_t n = serializeJson(doc, jsonBuffer);

  if (client.publish(mqttTopic, jsonBuffer, n)) {
    // This print can be commented out for maximum speed if needed
    // Serial.printf("Payload #%lu published.\n", payloadCounter);
  } else {
    Serial.printf("Payload #%lu failed to publish.\n", payloadCounter);
  }
}

void reconnect() {
  while (!client.connected()) {
    Serial.print("Attempting MQTT connection...");
    if (client.connect("esp32-omnirod-client")) { Serial.println("connected");
    } else { Serial.print("failed, rc="); Serial.print(client.state()); Serial.println(" try again in 5 seconds"); delay(5000); }
  }
}

boolean is_ready() { return digitalRead(DATA_PIN) == LOW; }
long read_hx711() { long value = 0; noInterrupts(); for (int i = 0; i < 24; i++) { digitalWrite(CLOCK_PIN, HIGH); delayMicroseconds(1); value = value << 1; digitalWrite(CLOCK_PIN, LOW); delayMicroseconds(1); if (digitalRead(DATA_PIN)) { value++; } } digitalWrite(CLOCK_PIN, HIGH); delayMicroseconds(1); digitalWrite(CLOCK_PIN, LOW); delayMicroseconds(1); interrupts(); if (value & 0x800000) { value |= 0xFF000000; } return value; }
void tare() { long sum = 0; for (int i = 0; i < 20; i++) { while(!is_ready()); sum += read_hx711(); delay(10); } hx711_offset = sum / 20; }


// --- MODIFIED FUNCTION: calculateInclination() ---
void calculateInclination() {
  unsigned long now = micros();
  float dt = (now - lastUpdateMicros) / 1000000.0; // Convert microseconds to seconds
  lastUpdateMicros = now;

  // --- 1. Accelerometer-derived angles ---
  float total_accel = sqrt(myIMU.ax * myIMU.ax + myIMU.ay * myIMU.ay + myIMU.az * myIMU.az);

  float accelPitch = 0.0;
  float accelRoll = 0.0;

  if (total_accel > 0.001) { // Avoid division by zero
    // --- AXES SWAPPED AS PER TEST ---
    accelPitch = atan2(-myIMU.ax, sqrt(myIMU.ay * myIMU.ay + myIMU.az * myIMU.az)) * RAD_TO_DEG;
    accelRoll = atan2(myIMU.ay, sqrt(myIMU.ax * myIMU.ax + myIMU.az * myIMU.az)) * RAD_TO_DEG;
  }
  
  // --- 2. Gyroscope-derived angle change ---
  // --- AXES SWAPPED AS PER TEST ---
  float gyroPitchChange = myIMU.gx * dt; // Gyro X-axis now corresponds to pitch
  float gyroRollChange = myIMU.gy * dt;  // Gyro Y-axis now corresponds to roll
  
  // --- 3. Complementary Filter ---
  // Gyro integration (predict current angle)
  currentPitch += gyroPitchChange;
  currentRoll += gyroRollChange;

  // Correct with accelerometer (long-term stability)
  currentPitch = GYRO_WEIGHT * currentPitch + ACCEL_WEIGHT * accelPitch;
  currentRoll = GYRO_WEIGHT * currentRoll + ACCEL_WEIGHT * accelRoll;
}