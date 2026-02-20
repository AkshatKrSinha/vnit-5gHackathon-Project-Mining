# Real-Time Slope Stability Monitoring and Failure-Prediction

This is an end-to-end IoT solution designed to monitor structural integrity and predict slope failures in mining environments. By combining high-frequency sensor fusion at the edge with XGBoost predictive modeling, the system provides early warning alerts for "Critical" states before structural failure occurs. Made specifically over a week for a hackathon, this contains code compatible with a specific lab-simulated environment closely mimicking the real physical conditions of a mine-dump slope. 

## System Architecture
- **Edge Node:** ESP32-based hardware capturing 9-axis motion, 16-bit analog displacement, soil moisture, and load data.
- **Data Pipeline:** Real-time 10Hz data streaming via MQTT (Mosquitto) to an InfluxDB Time Series Database.
- **Backend:** Python-based ingestion engine with Pydantic data validation and session-based testing tags.
- **Analytics:** XGBoost classifier (Stable, Warning, and Critical states).

## Tech Stack
- **Hardware:** ESP32, MPU-9250 (IMU), ADS1115 (ADC), HX711 (Load Cell)
- **Languages:** C++, Python
- **Infrastructure:** Docker, InfluxDB, MQTT (Mosquitto)
- **ML/DS:** XGBoost, Scikit-learn, Pandas, Matplotlib

## Project Structure
- `/ESP32_code`: Firmware for the sensor node, featuring a custom Complementary Filter for orientation stability.
- `/5GBackend`: Python ingestion script and environment configuration.
- `/XGBoost`: Machine learning pipeline including label engineering for pre-failure "Critical" states.
- (remaining files are ancillary in nature, made specifically to streamline the entire lab-testing process)
