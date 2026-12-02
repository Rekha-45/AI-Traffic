"""
Data generator and model trainer for AI Traffic Management System.
- Generates synthetic traffic dataset (clearly labelled as SYNTHETIC/DEMO data)
- Trains Random Forest congestion classifier and traffic predictors
- Populates SQLite database with seed data
- Run: python generate_data.py

NOTE: All data produced by this script is SYNTHETIC / DEMO data created for
student prototype purposes. It does NOT represent real-world traffic measurements.
"""

import os
import sys
import random
import numpy as np
import pandas as pd
from datetime import datetime, timedelta

# Make sure project root is on path
sys.path.insert(0, os.path.dirname(__file__))

from database import init_db, insert_traffic_reading, get_connection
from ml_models import train_congestion_classifier, train_traffic_predictor

random.seed(42)
np.random.seed(42)

LOCATIONS = [
    'Main Junction', 'North Gate', 'South Gate', 'East Crossing', 'West Avenue',
    'City Center', 'Market Road', 'Highway Toll', 'Bus Terminal', 'Ring Road'
]
WEATHERS = ['Clear', 'Cloudy', 'Rain', 'Fog']
WEATHER_WEIGHTS = [0.55, 0.25, 0.15, 0.05]


def time_of_day(hour: int) -> str:
    if 4 <= hour < 7:   return 'Early Morning'
    if 7 <= hour < 12:  return 'Morning'
    if 12 <= hour < 14: return 'Midday'
    if 14 <= hour < 17: return 'Afternoon'
    if 17 <= hour < 21: return 'Evening'
    if 21 <= hour < 24: return 'Night'
    return 'Late Night'


def generate_vehicle_counts(hour: int, is_weekend: int, weather: str,
                             base_mult: float = 1.0) -> dict:
    """Generate realistic vehicle counts based on time patterns."""
    # Base traffic by hour (vehicles per 5-min window)
    hourly_base = {
        0: 8, 1: 5, 2: 4, 3: 4, 4: 6, 5: 12,
        6: 28, 7: 65, 8: 80, 9: 55, 10: 42, 11: 50,
        12: 58, 13: 55, 14: 48, 15: 52, 16: 60,
        17: 78, 18: 85, 19: 70, 20: 50, 21: 35, 22: 22, 23: 14,
    }
    base = hourly_base.get(hour, 30) * base_mult

    if is_weekend:
        if 7 <= hour <= 9:  base *= 0.6
        if 11 <= hour <= 15: base *= 1.2

    weather_factor = {'Clear': 1.0, 'Cloudy': 0.95, 'Rain': 0.75, 'Fog': 0.65}
    base *= weather_factor.get(weather, 1.0)

    noise = np.random.normal(1.0, 0.12)
    total = max(2, int(base * noise))

    # Vehicle type distribution
    car_ratio = random.uniform(0.55, 0.70)
    bus_ratio = random.uniform(0.05, 0.12)
    truck_ratio = random.uniform(0.04, 0.10)
    moto_ratio = 1.0 - car_ratio - bus_ratio - truck_ratio

    cars = max(1, int(total * car_ratio))
    buses = max(0, int(total * bus_ratio))
    trucks = max(0, int(total * truck_ratio))
    motorcycles = max(0, total - cars - buses - trucks)

    return {
        'total_vehicles': total,
        'cars': cars,
        'buses': buses,
        'trucks': trucks,
        'motorcycles': motorcycles,
    }


def generate_speed_density(total_vehicles: int, hour: int, weather: str) -> dict:
    """Compute avg_speed and density from vehicle count."""
    road_capacity = 120  # vehicles per 5-min window considered full
    density = min(1.0, total_vehicles / road_capacity)

    # Speed decreases with density
    base_speed = 60  # km/h free flow
    if density < 0.3:   speed = base_speed * random.uniform(0.85, 1.0)
    elif density < 0.5: speed = base_speed * random.uniform(0.65, 0.85)
    elif density < 0.7: speed = base_speed * random.uniform(0.40, 0.65)
    elif density < 0.85: speed = base_speed * random.uniform(0.20, 0.40)
    else:               speed = base_speed * random.uniform(0.08, 0.20)

    weather_speed = {'Clear': 1.0, 'Cloudy': 0.95, 'Rain': 0.80, 'Fog': 0.70}
    speed *= weather_speed.get(weather, 1.0)
    speed = max(3.0, round(speed + np.random.normal(0, 2), 1))

    return {'avg_speed': speed, 'density': round(density, 4)}


def label_congestion(total_vehicles: int, density: float, speed: float,
                     hour: int, weather: str) -> tuple:
    """Rule-based congestion labelling for training data."""
    score = 0

    if density >= 0.85 or total_vehicles >= 150: score += 4
    elif density >= 0.65 or total_vehicles >= 110: score += 3
    elif density >= 0.45 or total_vehicles >= 75: score += 2
    elif density >= 0.25 or total_vehicles >= 45: score += 1

    if speed < 12:  score += 3
    elif speed < 22: score += 2
    elif speed < 32: score += 1

    if 7 <= hour <= 9 or 17 <= hour <= 20: score += 1
    if weather in ('Rain', 'Fog'): score += 1

    if score >= 7:  level, cs = 'Severe', 4
    elif score >= 5: level, cs = 'High', 3
    elif score >= 3: level, cs = 'Moderate', 2
    else:            level, cs = 'Low', 1

    return level, cs


def generate_dataset(n_days: int = 60) -> pd.DataFrame:
    """
    Generate synthetic traffic dataset for n_days.
    Data is generated every 5 minutes across 10 locations.
    SYNTHETIC DATA — not real measurements.
    """
    records = []
    start = datetime.now() - timedelta(days=n_days)
    loc_multipliers = {loc: random.uniform(0.6, 1.5) for loc in LOCATIONS}

    current = start
    while current <= datetime.now():
        hour = current.hour
        is_weekend = int(current.weekday() >= 5)
        weather = random.choices(WEATHERS, weights=WEATHER_WEIGHTS)[0]

        for location in LOCATIONS:
            mult = loc_multipliers[location]
            counts = generate_vehicle_counts(hour, is_weekend, weather, mult)
            sd = generate_speed_density(counts['total_vehicles'], hour, weather)
            level, cs = label_congestion(
                counts['total_vehicles'], sd['density'], sd['avg_speed'], hour, weather
            )
            records.append({
                'timestamp': current.isoformat(),
                'location': location,
                'total_vehicles': counts['total_vehicles'],
                'cars': counts['cars'],
                'buses': counts['buses'],
                'trucks': counts['trucks'],
                'motorcycles': counts['motorcycles'],
                'avg_speed': sd['avg_speed'],
                'density': sd['density'],
                'congestion_level': level,
                'congestion_score': cs,
                'weather': weather,
                'time_of_day': time_of_day(hour),
                'is_weekend': is_weekend,
                'source': 'synthetic',
            })

        current += timedelta(minutes=5)

    df = pd.DataFrame(records)
    print(f"[DATA] Generated {len(df):,} synthetic records over {n_days} days.")
    return df


def save_dataset_csv(df: pd.DataFrame):
    path = os.path.join(os.path.dirname(__file__), 'data', 'traffic_data.csv')
    df.to_csv(path, index=False)
    print(f"[DATA] Dataset saved → {path}")


def seed_database(df: pd.DataFrame, sample_size: int = 2000):
    """Insert a sample of synthetic records into SQLite for demo."""
    sample = df.sample(min(sample_size, len(df)), random_state=42)
    sample = sample.sort_values('timestamp')
    for _, row in sample.iterrows():
        insert_traffic_reading(row.to_dict())
    print(f"[DB] Seeded {len(sample)} records into SQLite.")


def main():
    print("=" * 60)
    print("  AI Traffic System — Data Generator & Model Trainer")
    print("  NOTE: All data is SYNTHETIC/DEMO — not real traffic data")
    print("=" * 60)

    # 1. Init DB
    print("\n[1/4] Initialising database...")
    init_db()

    # 2. Generate dataset
    print("\n[2/4] Generating synthetic dataset (60 days × 10 locations × 5-min intervals)...")
    df = generate_dataset(n_days=60)
    save_dataset_csv(df)

    # 3. Train models
    print("\n[3/4] Training ML models...")
    clf_metrics = train_congestion_classifier(df)
    print(f"      Congestion classifier — Accuracy: {clf_metrics['accuracy']:.4f}, "
          f"F1: {clf_metrics['f1_score']:.4f}")

    pred_metrics = train_traffic_predictor(df)
    print(f"      Traffic predictor — MAE-15: {pred_metrics['mae_15']}, "
          f"R²-15: {pred_metrics['r2_15']}")

    # 4. Seed DB
    print("\n[4/4] Seeding SQLite database with sample records...")
    seed_database(df, sample_size=3000)

    print("\n" + "=" * 60)
    print("  Setup complete! Run: python app.py")
    print("=" * 60)


if __name__ == '__main__':
    main()
