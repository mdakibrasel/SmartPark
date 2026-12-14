# SmartPark

**IoT-based parking occupancy prototype for Smart City Services and Applications**

SmartPark connects ultrasonic parking sensors to an ESP32, sends occupancy updates over HTTP, stores state and transitions in SQLite, and presents the result through a lightweight browser dashboard.

![SmartPark ESP32 and ultrasonic sensor hardware prototype](docs/smartpark-hardware.jpg)

## Project status

- Two ultrasonic sensors are demonstrated in the supplied hardware setup.
- The backend is implemented and supports three predefined parking spaces.
- The ESP32 sketch measures distance, confirms changes with consecutive readings, and posts occupancy updates.
- The dashboard displays current occupancy, occupancy count, occupancy rate, and recent transitions.
- Sensor-to-frontend communication is HTTP through FastAPI; the browser does not connect directly to the ESP32.
- This is a course prototype, not a production parking system.

## Architecture

```text
Ultrasonic Sensors -> ESP32 Processing -> FastAPI Backend -> SQLite -> Frontend
```

![SmartPark system architecture](docs/smartpark-architecture.svg)

The ESP32 measures each parking space and sends only confirmed state changes:

```text
POST /spaces/{id}/occupancy
{"is_occupied": true}
```

FastAPI persists the latest state and stores state-transition history. The frontend requests the API and refreshes every five seconds.

## Frontend

- Displays the current occupancy of every parking space
- Displays available and occupied counts
- Displays the occupancy rate
- Displays recent occupancy transitions
- Provides manual demonstration controls for sending occupancy updates

## Backend

- Provides an HTTP API
- Acts as the interface between ESP32 devices and the frontend
- Stores timestamps when spaces become occupied or available
- Records only confirmed state changes in occupancy history
- Keeps the frontend independent from ESP32 network details

## HTTP API

| Method | Endpoint | Responsibility |
|---|---|---|
| POST | `/spaces/{id}/occupancy` | Receive an occupancy update |
| GET | `/spaces` | Retrieve all current parking states |
| GET | `/spaces/{id}` | Retrieve an individual parking space |
| GET | `/spaces/{id}/history` | Retrieve historical occupancy transitions |
| GET | `/health` | Check whether the API is responding |

Example:

```powershell
Invoke-RestMethod -Method Post `
  -Uri "http://127.0.0.1:8000/spaces/1/occupancy" `
  -ContentType "application/json" `
  -Body '{"is_occupied":true}'
```

## Run locally

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
uvicorn main:app --reload
```

Open:

- Dashboard: http://127.0.0.1:8000/dashboard/
- Interactive API: http://127.0.0.1:8000/docs

Run tests:

```powershell
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

## ESP32 setup

The supplied sketch is in `esp32/SmartPark.ino`.

1. Configure `ssid`, `password`, and `SERVER_URL` locally.
2. Connect the ultrasonic sensor trigger pins to GPIO 18 and 21.
3. Connect echo pins to GPIO 19 and 22.
4. Start FastAPI on a laptop connected to the same LAN.
5. Run Uvicorn on `0.0.0.0` and allow the local network through the firewall.

Do not publish Wi-Fi credentials or LAN IP addresses. The checked-in sketch uses placeholders.

## Database

SQLite stores:

- Current parking-space state
- Sensor labels
- UTC timestamps for the latest state change
- Occupancy transition history

## Future work

- Parking-duration tracking
- Historical utilization statistics
- Sensor connectivity monitoring
- Device authentication and HTTPS
- Configurable space registration
- MQTT or message-broker support

## Scope and limitations

- This repository demonstrates an HTTP-only local proof of concept.
- It uses fixed sample space IDs.
- The ESP32 demo is intended for a trusted development network.
- The source does not claim full physical-deployment validation, a large-scale sensor deployment, or production security.
