# AI-Powered Urban Traffic Management and Mobility Optimization System

> **Student Final-Year Mini Project** — All demo/synthetic data is clearly labelled.
> Signal recommendations are simulated and NOT connected to real-world infrastructure.

---

## Features

| Module | Description |
|--------|-------------|
| Dashboard | Live KPIs, 24-hr trend, congestion distribution, 15/30-min forecast |
| Vehicle Detection | YOLO v8n + OpenCV fallback, frame-by-frame counting, vehicle type breakdown |
| Traffic Prediction | Random Forest congestion classifier (Low/Moderate/High/Severe) + volume forecasting |
| Signal Optimization | Webster's formula, proportional, demand-based — 15–90 s green time bounds |
| Signal Simulation | Animated 4-way intersection simulation with countdown timers |
| Demo Mode | 5 synthetic scenarios: Low, Moderate, High, Severe, Peak-Hour |
| Reports & Charts | Chart.js visualizations, CSV/JSON export, print-ready report |
| SQLite History | All readings, predictions, signal timings and video analyses persisted |

---

## Architecture

```
traffic_system/
├── app.py                  # Flask application + REST APIs
├── database.py             # SQLite schema & helpers
├── ml_models.py            # Random Forest classifier & predictor
├── vehicle_detection.py    # YOLO / OpenCV vehicle detection
├── signal_optimizer.py     # Webster + demand-based signal timing
├── traffic_analytics.py    # Dashboard & report aggregation
├── generate_data.py        # Synthetic data generator + model trainer
├── requirements.txt
├── data/
│   ├── traffic.db          # SQLite database (auto-created)
│   └── traffic_data.csv    # Synthetic dataset (auto-created)
├── models/
│   ├── congestion_classifier.pkl
│   ├── traffic_predictor_15.pkl
│   ├── traffic_predictor_30.pkl
│   ├── label_encoder.pkl
│   └── model_metrics.pkl
├── static/
│   ├── css/style.css
│   ├── js/main.js | detection.js | prediction.js | signals.js | demo.js
│   ├── uploads/            # Uploaded videos/images
│   └── processed/          # YOLO-annotated output
└── templates/
    ├── base.html
    ├── dashboard.html
    ├── detection.html
    ├── prediction.html
    ├── signals.html
    ├── reports.html
    └── demo.html
```

---

## Installation & Setup

### 1. Create virtual environment

```bash
python -m venv venv
# Windows:
venv\Scripts\activate
# Linux/macOS:
source venv/bin/activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

> **YOLO note:** `ultralytics` downloads `yolov8n.pt` (~6 MB) automatically on first run.
> If you don't need real video analysis, the system uses OpenCV fallback + demo mode.

### 3. Generate synthetic data and train models

```bash
python generate_data.py
```

This will:
- Generate ~1.7 million synthetic records (60 days × 10 locations × 5-min intervals)
- Train Random Forest congestion classifier and traffic predictors
- Save models to `models/`
- Seed the SQLite database with 3,000 sample records

### 4. Run the application

```bash
python app.py
```

Open: **http://127.0.0.1:5000**

---

## REST API Reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/traffic/current` | Latest traffic reading |
| GET | `/api/traffic/history` | Recent readings (limit, location params) |
| GET | `/api/traffic/stats` | Aggregate statistics |
| GET | `/api/traffic/hourly` | Hourly trend data |
| POST | `/api/traffic/submit` | Submit new reading |
| POST | `/api/prediction/congestion` | Classify congestion |
| POST | `/api/prediction/volume` | Forecast 15/30-min volume |
| GET | `/api/prediction/metrics` | Model evaluation metrics |
| POST | `/api/video/upload` | Upload video for YOLO detection |
| GET | `/api/video/demo` | Synthetic detection demo |
| POST | `/api/signals/optimize` | Compute optimal signal timings |
| GET | `/api/signals/demo` | Demo signal optimization |
| GET | `/api/demo/<scenario>` | Full demo scenario data |
| GET | `/api/export/csv` | Download traffic history CSV |
| GET | `/api/export/json` | Download traffic history JSON |

---

## Algorithms

### Congestion Classification
- **Model:** `RandomForestClassifier` (200 trees, balanced class weights)
- **Features:** total vehicles, vehicle types, avg speed, density, hour, is_peak, is_weekend, weather, time_of_day
- **Labels:** Low / Moderate / High / Severe

### Traffic Volume Prediction
- **Model:** `RandomForestRegressor` (150 trees) — separate models for 15-min and 30-min horizons
- **Approach:** Temporal shift on sorted time-series data

### Signal Optimization
- **Webster's Formula:** `C_opt = (1.5L + 5) / (1 − Y)` where L = total lost time, Y = sum of critical flow ratios
- **Proportional:** Green time proportional to lane demand
- **Demand-based:** Priority weighting for high-demand directions
- **Constraints:** 15 ≤ green ≤ 90 seconds per direction

---

## Limitations

1. All detection, prediction and signal data in demo mode is **synthetic** — not real-world measurements.
2. YOLO vehicle tracking does not implement multi-object tracking (MOT) across frames.
3. Speed estimation is approximated from density, not measured directly.
4. Signal optimization is a recommendation system — not connected to real infrastructure.
5. The ML model is trained on synthetic data and may not generalise to real-world traffic patterns.

## Future Scope

- Integration with real traffic sensor APIs
- Multi-camera CCTV feed processing
- Deep learning-based speed estimation (optical flow)
- Adaptive real-time signal control (Q-learning / RL)
- Mobile app for field data collection
- Multi-intersection coordinated signal timing (green wave)
- Cloud deployment with live data dashboard

---

## Technology Stack

- **Backend:** Python 3.10+, Flask 3.0
- **ML:** scikit-learn (Random Forest), NumPy, Pandas
- **Computer Vision:** OpenCV, Ultralytics YOLOv8
- **Database:** SQLite3
- **Frontend:** Bootstrap 5, Chart.js 4, Bootstrap Icons
- **Storage:** Local filesystem (uploads, processed videos, models)
