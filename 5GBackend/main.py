import os
import json
import paho.mqtt.client as mqtt
from dotenv import load_dotenv
from pydantic import BaseModel, ValidationError
from typing import Optional
from datetime import datetime

# We use the SYNCHRONOUS client, which is perfect for this listener script
from influxdb_client import InfluxDBClient, Point
from influxdb_client.client.write_api import SYNCHRONOUS

# --- Configuration Loading ---
dotenv_path = os.path.join(os.path.dirname(__file__), '.env')
if os.path.exists(dotenv_path):
    load_dotenv(dotenv_path)
else:
    print("❌ Critical Error: .env file not found.")
    exit()

# --- InfluxDB & MQTT Configuration ---
INFLUX_URL = os.getenv("INFLUX_URL")
INFLUX_TOKEN = os.getenv("INFLUX_TOKEN")
INFLUX_ORG = os.getenv("INFLUX_ORG")
INFLUX_BUCKET = os.getenv("INFLUX_BUCKET")

if not all([INFLUX_URL, INFLUX_TOKEN, INFLUX_ORG, INFLUX_BUCKET]):
    print("❌ Critical Error: InfluxDB environment variables failed to load from .env.")
    exit()

MQTT_BROKER_IP = "127.0.0.1"  # Assumes the broker is running on the same machine
MQTT_PORT = 1883
MQTT_TOPIC = "omnirod/data"

# --- Get Test ID from User ---
try:
    TEST_ID_TAG = input("➡️ Please enter the Test ID for this session (or press Ctrl+C to exit): ")
    if not TEST_ID_TAG:
        print("❌ Error: Test ID cannot be empty. Exiting.")
        exit()
except KeyboardInterrupt:
    print("\n\n👋 Server startup cancelled by user. Exiting.")
    exit()

print(f"✅ Starting MQTT client for Test ID: '{TEST_ID_TAG}'")
print("-" * 50)

# --- Client Initializations ---
influx_client = InfluxDBClient(url=INFLUX_URL, token=INFLUX_TOKEN, org=INFLUX_ORG)
write_api = influx_client.write_api(write_options=SYNCHRONOUS)
payload_counter = 0
print("✅ InfluxDB client configured.")

# --- PYDANTIC MODELS (MODIFIED) ---
class Accelerometer(BaseModel):
    x: float
    y: float
    z: float

class Gyroscope(BaseModel):
    x: float
    y: float
    z: float

class Inclination(BaseModel):
    pitch_deg: float
    roll_deg: float

class MPU9250(BaseModel):
    accelerometer: Accelerometer
    gyroscope: Gyroscope
    inclination: Inclination

class ADS1115(BaseModel):
    adc0_raw: int
    adc1_raw: int
    adc2_raw: int
    slider1_displacement_mm: float
    slider2_displacement_mm: float
    soil_moisture_percent: Optional[float] = None

class HX711(BaseModel):
    raw_value: int
    weight_g: float

class SensorData(BaseModel):
    mpu9250: MPU9250
    ads1115: ADS1115
    hx711: HX711
    timestamp: int
    device_id: str

# --- MQTT Callback Functions ---
def on_connect(client, userdata, flags, rc, properties=None):
    if rc == 0:
        print(f"✅ Connected to MQTT Broker at {MQTT_BROKER_IP}!")
        client.subscribe(MQTT_TOPIC)
        print(f"👂 Subscribed to topic: '{MQTT_TOPIC}'")
    else:
        print(f"❌ Failed to connect to MQTT Broker, return code {rc}\n")

def on_message(client, userdata, msg):
    global payload_counter
    payload_counter += 1

    try:
        payload_str = msg.payload.decode("utf-8")
        data_dict = json.loads(payload_str)
        data = SensorData.model_validate(data_dict)
        
        current_time = datetime.now().strftime('%H:%M:%S')
        print(f"📥 Payload #{payload_counter} received at {current_time} from '{data.device_id}' | Pitch: {data.mpu9250.inclination.pitch_deg:.2f}°, Roll: {data.mpu9250.inclination.roll_deg:.2f}°")

        point = (
            Point("slope_test")
            .tag("device_id", data.device_id)
            .tag("test_id", TEST_ID_TAG)
            .field("accel_x", data.mpu9250.accelerometer.x)
            .field("accel_y", data.mpu9250.accelerometer.y)
            .field("accel_z", data.mpu9250.accelerometer.z)
            .field("gyro_x", data.mpu9250.gyroscope.x)
            .field("gyro_y", data.mpu9250.gyroscope.y)
            .field("gyro_z", data.mpu9250.gyroscope.z)
            .field("pitch", data.mpu9250.inclination.pitch_deg)
            .field("roll", data.mpu9250.inclination.roll_deg)
            .field("displacement_1", data.ads1115.slider1_displacement_mm)
            .field("displacement_2", data.ads1115.slider2_displacement_mm)
            .field("weight", data.hx711.weight_g)
        )
        soil_moisture_value = data.ads1115.soil_moisture_percent if data.ads1115.soil_moisture_percent is not None else 0.0
        point = point.field("soil_moisture_percent", soil_moisture_value)

        write_api.write(bucket=INFLUX_BUCKET, org=INFLUX_ORG, record=point)

    except json.JSONDecodeError:
        print(f"⚠️ Warning: Received a malformed JSON message.")
    except ValidationError as e:
        print(f"Validation Error: The received data does not match the Pydantic model.")
        print(e)
    except Exception as e:
        print(f"An unexpected error occurred: {e}")

# --- Main Execution Block ---
if __name__ == "__main__":
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, "omnirod-backend-subscriber")
    client.on_connect = on_connect
    client.on_message = on_message

    try:
        client.connect(MQTT_BROKER_IP, MQTT_PORT, 60)
    except Exception as e:
        print(f"❌ Could not connect to MQTT Broker: {e}")
        print("Please ensure the Docker container is running and accessible.")
        exit()

    # --- MODIFIED: Added clean exit logic ---
    try:
        print("\n🚀 Server is running. Press Ctrl+C to exit.")
        client.loop_forever()
    except KeyboardInterrupt:
        print("\n\n🔌 Keyboard interrupt received. Shutting down gracefully...")
        client.disconnect()
        influx_client.close()
        print("✅ MQTT and InfluxDB clients disconnected. Goodbye!")