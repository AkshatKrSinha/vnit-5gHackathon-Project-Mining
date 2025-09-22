**Commands for starting Backend and MQTT**



**FOR ACTUAL BACKEND:**



(Background)

docker run -d --name influxdb -p 8086:8086 -v ./influxdb\_data:/var/lib/influxdb2 -e DOCKER\_INFLUXDB\_INIT\_MODE=setup -e DOCKER\_INFLUXDB\_INIT\_USERNAME=akshat -e DOCKER\_INFLUXDB\_INIT\_PASSWORD=hackathon -e DOCKER\_INFLUXDB\_INIT\_ORG=5GHackathonVNIT -e DOCKER\_INFLUXDB\_INIT\_BUCKET=5GHackathonVNIT -e DOCKER\_INFLUXDB\_INIT\_ADMIN\_TOKEN=SuperSecretHackathonToken influxdb:latest



(Foreground)

docker run --name influxdb -p 8086:8086 -v ./influxdb\_data:/var/lib/influxdb2 -e DOCKER\_INFLUXDB\_INIT\_MODE=setup -e DOCKER\_INFLUXDB\_INIT\_USERNAME=akshat -e DOCKER\_INFLUXDB\_INIT\_PASSWORD=hackathon -e DOCKER\_INFLUXDB\_INIT\_ORG=5GHackathonVNIT -e DOCKER\_INFLUXDB\_INIT\_BUCKET=5GHackathonVNIT -e DOCKER\_INFLUXDB\_INIT\_ADMIN\_TOKEN=SuperSecretHackathonToken influxdb:latest





(background with cors)

docker run -d --name influxdb -p 8086:8086 -v ./influxdb\_data:/var/lib/influxdb2 -e DOCKER\_INFLUXDB\_INIT\_MODE=setup -e DOCKER\_INFLUXDB\_INIT\_USERNAME=akshat -e DOCKER\_INFLUXDB\_INIT\_PASSWORD=hackathon -e DOCKER\_INFLUXDB\_INIT\_ORG=5GHackathonVNIT -e DOCKER\_INFLUXDB\_INIT\_BUCKET=5GHackathonVNIT -e DOCKER\_INFLUXDB\_INIT\_ADMIN\_TOKEN=SuperSecretHackathonToken -e INFLUXD\_HTTP\_CORS\_ALLOWED\_ORIGINS='\*' influxdb:latest







USERNAME=akshat

PASSWORD=hackathon

ORG=5GHackathonVNIT

BUCKET=5GHackathonVNIT

ADMIN\_TOKEN=SuperSecretHackathonToken







**FOR MQTT MOSQUITTO BROKER:**

docker run -d --name mqtt-broker -p 1883:1883 -v ./mosquitto.conf:/mosquitto/config/mosquitto.conf eclipse-mosquitto





**FOR ML\_TESTING: (NOT NEEDED FOR PROJECT)**



docker run -d --name influxdb-test-ML -p 8087:8086 -v ./influxdb\_test\_data:/var/lib/influxdb2 -e DOCKER\_INFLUXDB\_INIT\_MODE=setup -e DOCKER\_INFLUXDB\_INIT\_USERNAME=akshat\_test -e DOCKER\_INFLUXDB\_INIT\_PASSWORD=hackathon -e DOCKER\_INFLUXDB\_INIT\_ORG=ML\_Test\_Org -e DOCKER\_INFLUXDB\_INIT\_BUCKET=Dummy\_Data\_Bucket -e DOCKER\_INFLUXDB\_INIT\_ADMIN\_TOKEN=SuperSecretTestToken123 -e INFLUXD\_HTTP\_CORS\_ALLOWED\_ORIGINS='\*' influxdb:latest



**FOR GRAFANA: (NOT NEEDED FOR PROJECT YET)**
docker run -d -p 3000:3000 --name=omnirod-grafana grafana/grafana-oss

