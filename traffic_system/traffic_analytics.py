"""
Traffic Analytics module for AI Traffic Management System.
- Computes summary statistics for dashboard
- Generates chart data (hourly trend, congestion distribution, vehicle composition)
- Demo scenario generator for all 5 modes
- CSV export helpers
NOTE: Demo/synthetic data is clearly labelled.
"""

import random
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List

from database import (
    get_recent_readings, get_traffic_stats, get_hourly_trend,
    get_all_signal_timings, get_all_predictions, get_all_video_analyses,
    export_readings_to_dict
)
from ml_models import predict_congestion, predict_traffic_volume, CONGESTION_COLORS

DEMO_SCENARIOS = {
    'low': {
        'label': 'Low Traffic',
        'total_vehicles': 28, 'cars': 18, 'buses': 3, 'trucks': 2, 'motorcycles': 5,
        'avg_speed': 55.0, 'density': 0.23, 'congestion_level': 'Low',
        'weather': 'Clear', 'is_weekend': 0,
    },
    'moderate': {
        'label': 'Moderate Traffic',
        'total_vehicles': 72, 'cars': 45, 'buses': 8, 'trucks': 6, 'motorcycles': 13,
        'avg_speed': 38.0, 'density': 0.60, 'congestion_level': 'Moderate',
        'weather': 'Cloudy', 'is_weekend': 0,
    },
    'high': {
        'label': 'High Traffic',
        'total_vehicles': 118, 'cars': 72, 'buses': 14, 'trucks': 11, 'motorcycles': 21,
        'avg_speed': 21.0, 'density': 0.78, 'congestion_level': 'High',
        'weather': 'Clear', 'is_weekend': 0,
    },
    'severe': {
        'label': 'Severe Congestion',
        'total_vehicles': 168, 'cars': 102, 'buses': 20, 'trucks': 17, 'motorcycles': 29,
        'avg_speed': 8.0, 'density': 0.95, 'congestion_level': 'Severe',
        'weather': 'Rain', 'is_weekend': 0,
    },
    'peak': {
        'label': 'Peak Hour',
        'total_vehicles': 185, 'cars': 110, 'buses': 22, 'trucks': 18, 'motorcycles': 35,
        'avg_speed': 11.0, 'density': 0.97, 'congestion_level': 'Severe',
        'weather': 'Clear', 'is_weekend': 0,
    },
}


# ─── Dashboard data ───────────────────────────────────────────────────────────

def get_dashboard_data() -> Dict:
    """Aggregate all data needed for the main dashboard."""
    stats = get_traffic_stats()
    recent = get_recent_readings(limit=10)
    hourly = get_hourly_trend()

    # Latest reading for live panel
    latest = recent[0] if recent else _default_reading()

    # Prediction based on latest reading
    prediction = predict_traffic_volume(latest)
    congestion = predict_congestion(latest)

    # Chart datasets
    hourly_labels = [f"{int(r['hour']):02d}:00" for r in hourly]
    hourly_vehicles = [round(r['avg_v'] or 0, 1) for r in hourly]
    hourly_speed = [round(r['avg_s'] or 0, 1) for r in hourly]
    hourly_density = [round(r['avg_d'] or 0, 3) for r in hourly]

    cong_dist = stats.get('congestion_distribution', {})

    return {
        'stats': stats,
        'latest': latest,
        'prediction': prediction,
        'congestion': congestion,
        'chart': {
            'hourly_labels': hourly_labels,
            'hourly_vehicles': hourly_vehicles,
            'hourly_speed': hourly_speed,
            'hourly_density': hourly_density,
        },
        'congestion_distribution': {
            'labels': list(cong_dist.keys()),
            'values': list(cong_dist.values()),
            'colors': [CONGESTION_COLORS.get(k, '#6c757d') for k in cong_dist.keys()],
        },
        'recent_readings': recent[:5],
        'generated_at': datetime.now().isoformat(),
    }


# ─── Demo mode ────────────────────────────────────────────────────────────────

def get_demo_data(scenario: str = 'moderate') -> Dict:
    """
    Return synthetic demo data for the given scenario.
    SYNTHETIC/DEMO DATA — not real measurements.
    """
    base = DEMO_SCENARIOS.get(scenario.lower(), DEMO_SCENARIOS['moderate']).copy()
    # Add noise for realism
    base['total_vehicles'] += random.randint(-5, 5)
    base['avg_speed'] = round(base['avg_speed'] + random.uniform(-3, 3), 1)
    base['density'] = round(min(1.0, base['density'] + random.uniform(-0.03, 0.03)), 4)
    base['timestamp'] = datetime.now().isoformat()
    base['location'] = 'Demo Junction'
    base['weather'] = base.get('weather', 'Clear')
    base['time_of_day'] = _time_of_day(datetime.now().hour)
    base['source'] = 'demo'

    prediction = predict_traffic_volume(base)
    congestion = predict_congestion(base)

    # Synthetic hourly trend for this scenario
    hourly = _synthetic_hourly(scenario)

    return {
        'scenario': scenario,
        'label': base['label'],
        'reading': base,
        'prediction': prediction,
        'congestion': congestion,
        'hourly': hourly,
        'note': 'SYNTHETIC/DEMO data — not real traffic measurements',
        'generated_at': datetime.now().isoformat(),
    }


def _synthetic_hourly(scenario: str) -> List[Dict]:
    """Generate a synthetic 24-hour profile for a scenario."""
    mult = {'low': 0.4, 'moderate': 0.8, 'high': 1.2, 'severe': 1.6, 'peak': 1.7}
    m = mult.get(scenario, 1.0)
    base_hourly = [8, 5, 4, 4, 6, 12, 28, 65, 80, 55, 42, 50,
                   58, 55, 48, 52, 60, 78, 85, 70, 50, 35, 22, 14]
    return [
        {
            'hour': f"{h:02d}:00",
            'vehicles': max(1, int(base_hourly[h] * m * random.uniform(0.9, 1.1))),
            'speed': round(60 - base_hourly[h] * m * 0.3 + random.uniform(-3, 3), 1),
        }
        for h in range(24)
    ]


# ─── Reports ──────────────────────────────────────────────────────────────────

def get_report_data(limit: int = 100) -> Dict:
    """Aggregate data for the reports page."""
    readings = get_recent_readings(limit=limit)
    predictions = get_all_predictions(limit=50)
    signals = get_all_signal_timings(limit=50)
    videos = get_all_video_analyses(limit=20)
    stats = get_traffic_stats()
    hourly = get_hourly_trend()

    # Vehicle composition totals
    total_cars = sum(r.get('cars', 0) for r in readings)
    total_buses = sum(r.get('buses', 0) for r in readings)
    total_trucks = sum(r.get('trucks', 0) for r in readings)
    total_motos = sum(r.get('motorcycles', 0) for r in readings)

    return {
        'stats': stats,
        'readings': readings,
        'predictions': predictions,
        'signals': signals,
        'videos': videos,
        'hourly': hourly,
        'vehicle_composition': {
            'labels': ['Cars', 'Buses', 'Trucks', 'Motorcycles'],
            'values': [total_cars, total_buses, total_trucks, total_motos],
            'colors': ['#4e73df', '#1cc88a', '#36b9cc', '#f6c23e'],
        },
        'generated_at': datetime.now().isoformat(),
    }


def export_csv_data(limit: int = 1000) -> List[Dict]:
    """Return list of dicts for CSV export."""
    return export_readings_to_dict(limit=limit)


# ─── Helpers ──────────────────────────────────────────────────────────────────

def _default_reading() -> Dict:
    return {
        'total_vehicles': 50, 'cars': 32, 'buses': 6, 'trucks': 4, 'motorcycles': 8,
        'avg_speed': 40.0, 'density': 0.42, 'congestion_level': 'Moderate',
        'weather': 'Clear', 'is_weekend': 0,
        'timestamp': datetime.now().isoformat(), 'location': 'Main Junction',
    }


def _time_of_day(hour: int) -> str:
    if 4 <= hour < 7:   return 'Early Morning'
    if 7 <= hour < 12:  return 'Morning'
    if 12 <= hour < 14: return 'Midday'
    if 14 <= hour < 17: return 'Afternoon'
    if 17 <= hour < 21: return 'Evening'
    if 21 <= hour < 24: return 'Night'
    return 'Late Night'
