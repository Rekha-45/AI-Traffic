"""
Database module for AI Traffic Management System.
Handles SQLite schema creation, insertions, and queries.
"""

import sqlite3
import os
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(__file__), 'data', 'traffic.db')


def get_connection():
    """Return a SQLite connection with row factory."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Create all tables if they don't exist."""
    conn = get_connection()
    cur = conn.cursor()

    # Traffic readings table
    cur.execute('''
        CREATE TABLE IF NOT EXISTS traffic_readings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            location TEXT NOT NULL,
            total_vehicles INTEGER DEFAULT 0,
            cars INTEGER DEFAULT 0,
            buses INTEGER DEFAULT 0,
            trucks INTEGER DEFAULT 0,
            motorcycles INTEGER DEFAULT 0,
            avg_speed REAL DEFAULT 0.0,
            density REAL DEFAULT 0.0,
            congestion_level TEXT DEFAULT 'Low',
            congestion_score INTEGER DEFAULT 1,
            weather TEXT DEFAULT 'Clear',
            time_of_day TEXT DEFAULT 'Morning',
            is_weekend INTEGER DEFAULT 0,
            source TEXT DEFAULT 'sensor'
        )
    ''')

    # Predictions table
    cur.execute('''
        CREATE TABLE IF NOT EXISTS predictions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            location TEXT NOT NULL,
            horizon_minutes INTEGER DEFAULT 15,
            predicted_vehicles INTEGER DEFAULT 0,
            predicted_congestion TEXT DEFAULT 'Low',
            confidence REAL DEFAULT 0.0,
            actual_vehicles INTEGER DEFAULT NULL
        )
    ''')

    # Signal timings table
    cur.execute('''
        CREATE TABLE IF NOT EXISTS signal_timings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            intersection TEXT NOT NULL,
            north_green INTEGER DEFAULT 30,
            south_green INTEGER DEFAULT 30,
            east_green INTEGER DEFAULT 30,
            west_green INTEGER DEFAULT 30,
            north_vehicles INTEGER DEFAULT 0,
            south_vehicles INTEGER DEFAULT 0,
            east_vehicles INTEGER DEFAULT 0,
            west_vehicles INTEGER DEFAULT 0,
            optimization_method TEXT DEFAULT 'proportional',
            total_cycle INTEGER DEFAULT 120
        )
    ''')

    # Video analysis table
    cur.execute('''
        CREATE TABLE IF NOT EXISTS video_analysis (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            filename TEXT NOT NULL,
            total_vehicles INTEGER DEFAULT 0,
            cars INTEGER DEFAULT 0,
            buses INTEGER DEFAULT 0,
            trucks INTEGER DEFAULT 0,
            motorcycles INTEGER DEFAULT 0,
            avg_speed REAL DEFAULT 0.0,
            density REAL DEFAULT 0.0,
            congestion_level TEXT DEFAULT 'Low',
            processed_filename TEXT DEFAULT '',
            duration_seconds REAL DEFAULT 0.0,
            fps REAL DEFAULT 0.0
        )
    ''')

    conn.commit()
    conn.close()
    print(f"[DB] Database initialized at {DB_PATH}")


def insert_traffic_reading(data: dict) -> int:
    """Insert a traffic reading record and return its ID."""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute('''
        INSERT INTO traffic_readings
        (timestamp, location, total_vehicles, cars, buses, trucks, motorcycles,
         avg_speed, density, congestion_level, congestion_score, weather,
         time_of_day, is_weekend, source)
        VALUES (:timestamp, :location, :total_vehicles, :cars, :buses, :trucks,
                :motorcycles, :avg_speed, :density, :congestion_level,
                :congestion_score, :weather, :time_of_day, :is_weekend, :source)
    ''', {
        'timestamp': data.get('timestamp', datetime.now().isoformat()),
        'location': data.get('location', 'Main Junction'),
        'total_vehicles': data.get('total_vehicles', 0),
        'cars': data.get('cars', 0),
        'buses': data.get('buses', 0),
        'trucks': data.get('trucks', 0),
        'motorcycles': data.get('motorcycles', 0),
        'avg_speed': data.get('avg_speed', 0.0),
        'density': data.get('density', 0.0),
        'congestion_level': data.get('congestion_level', 'Low'),
        'congestion_score': data.get('congestion_score', 1),
        'weather': data.get('weather', 'Clear'),
        'time_of_day': data.get('time_of_day', 'Morning'),
        'is_weekend': data.get('is_weekend', 0),
        'source': data.get('source', 'sensor'),
    })
    row_id = cur.lastrowid
    conn.commit()
    conn.close()
    return row_id


def insert_prediction(data: dict) -> int:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute('''
        INSERT INTO predictions
        (timestamp, location, horizon_minutes, predicted_vehicles,
         predicted_congestion, confidence)
        VALUES (:timestamp, :location, :horizon_minutes, :predicted_vehicles,
                :predicted_congestion, :confidence)
    ''', {
        'timestamp': data.get('timestamp', datetime.now().isoformat()),
        'location': data.get('location', 'Main Junction'),
        'horizon_minutes': data.get('horizon_minutes', 15),
        'predicted_vehicles': data.get('predicted_vehicles', 0),
        'predicted_congestion': data.get('predicted_congestion', 'Low'),
        'confidence': data.get('confidence', 0.0),
    })
    row_id = cur.lastrowid
    conn.commit()
    conn.close()
    return row_id


def insert_signal_timing(data: dict) -> int:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute('''
        INSERT INTO signal_timings
        (timestamp, intersection, north_green, south_green, east_green, west_green,
         north_vehicles, south_vehicles, east_vehicles, west_vehicles,
         optimization_method, total_cycle)
        VALUES (:timestamp, :intersection, :north_green, :south_green, :east_green,
                :west_green, :north_vehicles, :south_vehicles, :east_vehicles,
                :west_vehicles, :optimization_method, :total_cycle)
    ''', {
        'timestamp': data.get('timestamp', datetime.now().isoformat()),
        'intersection': data.get('intersection', 'Main Junction'),
        'north_green': data.get('north_green', 30),
        'south_green': data.get('south_green', 30),
        'east_green': data.get('east_green', 30),
        'west_green': data.get('west_green', 30),
        'north_vehicles': data.get('north_vehicles', 0),
        'south_vehicles': data.get('south_vehicles', 0),
        'east_vehicles': data.get('east_vehicles', 0),
        'west_vehicles': data.get('west_vehicles', 0),
        'optimization_method': data.get('optimization_method', 'proportional'),
        'total_cycle': data.get('total_cycle', 120),
    })
    row_id = cur.lastrowid
    conn.commit()
    conn.close()
    return row_id


def insert_video_analysis(data: dict) -> int:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute('''
        INSERT INTO video_analysis
        (timestamp, filename, total_vehicles, cars, buses, trucks, motorcycles,
         avg_speed, density, congestion_level, processed_filename,
         duration_seconds, fps)
        VALUES (:timestamp, :filename, :total_vehicles, :cars, :buses, :trucks,
                :motorcycles, :avg_speed, :density, :congestion_level,
                :processed_filename, :duration_seconds, :fps)
    ''', {
        'timestamp': data.get('timestamp', datetime.now().isoformat()),
        'filename': data.get('filename', ''),
        'total_vehicles': data.get('total_vehicles', 0),
        'cars': data.get('cars', 0),
        'buses': data.get('buses', 0),
        'trucks': data.get('trucks', 0),
        'motorcycles': data.get('motorcycles', 0),
        'avg_speed': data.get('avg_speed', 0.0),
        'density': data.get('density', 0.0),
        'congestion_level': data.get('congestion_level', 'Low'),
        'processed_filename': data.get('processed_filename', ''),
        'duration_seconds': data.get('duration_seconds', 0.0),
        'fps': data.get('fps', 0.0),
    })
    row_id = cur.lastrowid
    conn.commit()
    conn.close()
    return row_id


def get_recent_readings(limit: int = 50, location: str = None) -> list:
    conn = get_connection()
    cur = conn.cursor()
    if location:
        cur.execute(
            'SELECT * FROM traffic_readings WHERE location=? ORDER BY timestamp DESC LIMIT ?',
            (location, limit)
        )
    else:
        cur.execute(
            'SELECT * FROM traffic_readings ORDER BY timestamp DESC LIMIT ?',
            (limit,)
        )
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows


def get_traffic_stats() -> dict:
    """Return aggregate stats for the dashboard."""
    conn = get_connection()
    cur = conn.cursor()

    cur.execute('SELECT COUNT(*) as cnt FROM traffic_readings')
    total_records = cur.fetchone()['cnt']

    cur.execute('''
        SELECT AVG(total_vehicles) as avg_v, AVG(avg_speed) as avg_s,
               AVG(density) as avg_d, MAX(total_vehicles) as max_v
        FROM traffic_readings
    ''')
    row = dict(cur.fetchone())

    cur.execute('''
        SELECT congestion_level, COUNT(*) as cnt
        FROM traffic_readings GROUP BY congestion_level
    ''')
    congestion_dist = {r['congestion_level']: r['cnt'] for r in cur.fetchall()}

    cur.execute('''
        SELECT location, AVG(total_vehicles) as avg_v
        FROM traffic_readings GROUP BY location
    ''')
    by_location = [dict(r) for r in cur.fetchall()]

    conn.close()
    return {
        'total_records': total_records,
        'avg_vehicles': round(row.get('avg_v') or 0, 1),
        'avg_speed': round(row.get('avg_s') or 0, 1),
        'avg_density': round(row.get('avg_d') or 0, 1),
        'max_vehicles': row.get('max_v') or 0,
        'congestion_distribution': congestion_dist,
        'by_location': by_location,
    }


def get_hourly_trend(location: str = None, days: int = 1) -> list:
    """Return vehicle counts grouped by hour for charts."""
    conn = get_connection()
    cur = conn.cursor()
    if location:
        cur.execute('''
            SELECT strftime('%H', timestamp) as hour,
                   AVG(total_vehicles) as avg_v,
                   AVG(avg_speed) as avg_s,
                   AVG(density) as avg_d
            FROM traffic_readings
            WHERE location=?
            GROUP BY hour ORDER BY hour
        ''', (location,))
    else:
        cur.execute('''
            SELECT strftime('%H', timestamp) as hour,
                   AVG(total_vehicles) as avg_v,
                   AVG(avg_speed) as avg_s,
                   AVG(density) as avg_d
            FROM traffic_readings
            GROUP BY hour ORDER BY hour
        ''')
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows


def get_all_signal_timings(limit: int = 20) -> list:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute('SELECT * FROM signal_timings ORDER BY timestamp DESC LIMIT ?', (limit,))
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows


def get_all_predictions(limit: int = 20) -> list:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute('SELECT * FROM predictions ORDER BY timestamp DESC LIMIT ?', (limit,))
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows


def get_all_video_analyses(limit: int = 20) -> list:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute('SELECT * FROM video_analysis ORDER BY timestamp DESC LIMIT ?', (limit,))
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows


def export_readings_to_dict(limit: int = 1000) -> list:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute('SELECT * FROM traffic_readings ORDER BY timestamp DESC LIMIT ?', (limit,))
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows


if __name__ == '__main__':
    init_db()
    print("[DB] Tables ready.")
