"""
AI-Powered Urban Traffic Management and Mobility Optimization System
Main Flask application — entry point: python app.py

Student Prototype — all demo/synthetic data is clearly labelled.
"""

import os
import io
import csv
import json
import traceback
from datetime import datetime
from flask import (
    Flask, render_template, request, jsonify,
    send_file, redirect, url_for, flash
)
from werkzeug.utils import secure_filename

# ── local modules ──────────────────────────────────────────────────────────────
from database import (
    init_db, insert_traffic_reading, insert_prediction,
    insert_signal_timing, insert_video_analysis,
    get_recent_readings, get_traffic_stats, get_hourly_trend,
    get_all_signal_timings, get_all_predictions, get_all_video_analyses,
)
from ml_models import (
    predict_congestion, predict_traffic_volume,
    get_model_metrics, models_exist, CONGESTION_COLORS
)
from signal_optimizer import optimize_signals, run_demo_optimization, generate_scenario_demand
from vehicle_detection import analyze_video, generate_demo_analysis
from traffic_analytics import (
    get_dashboard_data, get_demo_data, get_report_data, export_csv_data
)

# ── Flask setup ────────────────────────────────────────────────────────────────
app = Flask(__name__)
app.secret_key = 'traffic_mgmt_secret_2024'
app.config['MAX_CONTENT_LENGTH'] = 200 * 1024 * 1024  # 200 MB

# ── Jinja2 custom filters ──────────────────────────────────────────────────────
@app.template_filter('congBadge')
def cong_badge_filter(level):
    colors = {'Low':'#28a745','Moderate':'#ffc107','High':'#fd7e14','Severe':'#dc3545'}
    c = colors.get(level, '#6c757d')
    return f'<span class="badge rounded-pill" style="background:{c}">{level or "—"}</span>'

UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), 'static', 'uploads')
PROCESSED_FOLDER = os.path.join(os.path.dirname(__file__), 'static', 'processed')
ALLOWED_EXTENSIONS = {'mp4', 'avi', 'mov', 'mkv', 'webm', 'jpg', 'jpeg', 'png'}

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


# ══════════════════════════════════════════════════════════════════════════════
#  PAGE ROUTES
# ══════════════════════════════════════════════════════════════════════════════

@app.route('/')
def index():
    return redirect(url_for('dashboard'))


@app.route('/dashboard')
def dashboard():
    try:
        data = get_dashboard_data()
        metrics = get_model_metrics()
        return render_template('dashboard.html', data=data, metrics=metrics,
                               models_ready=models_exist())
    except Exception as e:
        app.logger.error(traceback.format_exc())
        return render_template('dashboard.html', data={}, metrics={},
                               models_ready=False, error=str(e))


@app.route('/detection')
def detection():
    videos = get_all_video_analyses(limit=10)
    return render_template('detection.html', videos=videos)


@app.route('/prediction')
def prediction():
    recent = get_recent_readings(limit=20)
    predictions = get_all_predictions(limit=20)
    metrics = get_model_metrics()
    return render_template('prediction.html', recent=recent,
                           predictions=predictions, metrics=metrics,
                           models_ready=models_exist())


@app.route('/signals')
def signals():
    history = get_all_signal_timings(limit=20)
    return render_template('signals.html', history=history)


@app.route('/reports')
def reports():
    data = get_report_data(limit=200)
    return render_template('reports.html', data=data)


@app.route('/demo')
def demo():
    return render_template('demo.html')


# ══════════════════════════════════════════════════════════════════════════════
#  REST API — TRAFFIC
# ══════════════════════════════════════════════════════════════════════════════

@app.route('/api/traffic/current', methods=['GET'])
def api_traffic_current():
    """GET latest traffic reading."""
    recent = get_recent_readings(limit=1)
    if recent:
        return jsonify({'status': 'ok', 'data': recent[0]})
    return jsonify({'status': 'ok', 'data': {}})


@app.route('/api/traffic/history', methods=['GET'])
def api_traffic_history():
    """GET recent traffic readings."""
    limit = min(int(request.args.get('limit', 50)), 500)
    location = request.args.get('location')
    rows = get_recent_readings(limit=limit, location=location)
    return jsonify({'status': 'ok', 'count': len(rows), 'data': rows})


@app.route('/api/traffic/stats', methods=['GET'])
def api_traffic_stats():
    """GET aggregate stats."""
    stats = get_traffic_stats()
    return jsonify({'status': 'ok', 'data': stats})


@app.route('/api/traffic/hourly', methods=['GET'])
def api_traffic_hourly():
    """GET hourly trend data for charts."""
    location = request.args.get('location')
    rows = get_hourly_trend(location=location)
    return jsonify({'status': 'ok', 'data': rows})


@app.route('/api/traffic/submit', methods=['POST'])
def api_traffic_submit():
    """POST a new traffic reading (sensor / manual entry)."""
    data = request.get_json(force=True) or {}
    data.setdefault('timestamp', datetime.now().isoformat())
    data.setdefault('source', 'api')

    # Run ML prediction and attach
    cong = predict_congestion(data)
    data['congestion_level'] = cong['congestion_level']
    data['congestion_score'] = {'Low': 1, 'Moderate': 2, 'High': 3, 'Severe': 4}.get(
        cong['congestion_level'], 1)

    row_id = insert_traffic_reading(data)
    return jsonify({'status': 'ok', 'id': row_id, 'congestion': cong})


# ══════════════════════════════════════════════════════════════════════════════
#  REST API — PREDICTION
# ══════════════════════════════════════════════════════════════════════════════

@app.route('/api/prediction/congestion', methods=['POST'])
def api_predict_congestion():
    """POST traffic data → congestion classification."""
    data = request.get_json(force=True) or {}
    result = predict_congestion(data)
    # Persist
    insert_prediction({
        'timestamp': datetime.now().isoformat(),
        'location': data.get('location', 'API'),
        'horizon_minutes': 0,
        'predicted_vehicles': data.get('total_vehicles', 0),
        'predicted_congestion': result['congestion_level'],
        'confidence': result['confidence'],
    })
    return jsonify({'status': 'ok', 'data': result})


@app.route('/api/prediction/volume', methods=['POST'])
def api_predict_volume():
    """POST traffic data → 15/30-min volume forecast."""
    data = request.get_json(force=True) or {}
    result = predict_traffic_volume(data)
    # Persist 15-min prediction
    insert_prediction({
        'timestamp': datetime.now().isoformat(),
        'location': data.get('location', 'API'),
        'horizon_minutes': 15,
        'predicted_vehicles': result['predicted_15min'],
        'predicted_congestion': result['congestion_15min'],
        'confidence': 0.80,
    })
    return jsonify({'status': 'ok', 'data': result})


@app.route('/api/prediction/metrics', methods=['GET'])
def api_model_metrics():
    """GET ML model evaluation metrics."""
    metrics = get_model_metrics()
    return jsonify({'status': 'ok', 'data': metrics})


# ══════════════════════════════════════════════════════════════════════════════
#  REST API — VIDEO ANALYSIS
# ══════════════════════════════════════════════════════════════════════════════

@app.route('/api/video/upload', methods=['POST'])
def api_video_upload():
    """POST multipart video/image → vehicle detection results."""
    if 'file' not in request.files:
        return jsonify({'status': 'error', 'message': 'No file part'}), 400

    f = request.files['file']
    if f.filename == '':
        return jsonify({'status': 'error', 'message': 'No file selected'}), 400

    if not allowed_file(f.filename):
        return jsonify({'status': 'error',
                        'message': 'File type not allowed. Use mp4/avi/mov/jpg/png'}), 400

    filename = secure_filename(f.filename)
    ts = datetime.now().strftime('%Y%m%d_%H%M%S')
    filename = f"{ts}_{filename}"
    filepath = os.path.join(UPLOAD_FOLDER, filename)
    f.save(filepath)

    result = analyze_video(filepath)

    if 'error' in result:
        return jsonify({'status': 'error', 'message': result['error']}), 500

    # Congestion prediction from detection result
    cong = predict_congestion(result)
    result['congestion_level'] = cong['congestion_level']

    # Persist
    vid_id = insert_video_analysis({
        **result,
        'filename': filename,
        'timestamp': datetime.now().isoformat(),
    })

    # Also save as a traffic reading
    insert_traffic_reading({
        **result,
        'timestamp': datetime.now().isoformat(),
        'location': 'Video Analysis',
        'source': 'video',
    })

    return jsonify({'status': 'ok', 'id': vid_id, 'data': result,
                    'congestion': cong})


@app.route('/api/video/demo', methods=['GET'])
def api_video_demo():
    """GET synthetic vehicle detection result for demo."""
    scenario = request.args.get('scenario', 'moderate')
    result = generate_demo_analysis(scenario)
    cong = predict_congestion(result)
    result['congestion_level'] = cong['congestion_level']
    insert_video_analysis({
        **result, 'filename': f'demo_{scenario}.mp4',
        'timestamp': datetime.now().isoformat(),
    })
    return jsonify({'status': 'ok', 'data': result, 'congestion': cong})


@app.route('/api/video/history', methods=['GET'])
def api_video_history():
    rows = get_all_video_analyses(limit=20)
    return jsonify({'status': 'ok', 'data': rows})


# ══════════════════════════════════════════════════════════════════════════════
#  REST API — SIGNAL OPTIMIZATION
# ══════════════════════════════════════════════════════════════════════════════

@app.route('/api/signals/optimize', methods=['POST'])
def api_signals_optimize():
    """POST demand data → optimized signal timings."""
    data = request.get_json(force=True) or {}
    demand = {
        'north': int(data.get('north', 50)),
        'south': int(data.get('south', 50)),
        'east':  int(data.get('east', 50)),
        'west':  int(data.get('west', 50)),
    }
    method = data.get('method', 'webster')
    cycle  = int(data.get('cycle', 120))

    result = optimize_signals(demand, method=method, target_cycle=cycle)

    # Persist
    insert_signal_timing({
        'timestamp': result['timestamp'],
        'intersection': data.get('intersection', 'Main Junction'),
        'north_green': result['green_times']['north'],
        'south_green': result['green_times']['south'],
        'east_green':  result['green_times']['east'],
        'west_green':  result['green_times']['west'],
        'north_vehicles': demand['north'],
        'south_vehicles': demand['south'],
        'east_vehicles':  demand['east'],
        'west_vehicles':  demand['west'],
        'optimization_method': method,
        'total_cycle': result['cycle_time'],
    })

    return jsonify({'status': 'ok', 'data': result})


@app.route('/api/signals/demo', methods=['GET'])
def api_signals_demo():
    """GET demo signal optimization for a scenario."""
    scenario = request.args.get('scenario', 'moderate')
    result = run_demo_optimization(scenario)
    return jsonify({'status': 'ok', 'data': result})


@app.route('/api/signals/history', methods=['GET'])
def api_signals_history():
    rows = get_all_signal_timings(limit=20)
    return jsonify({'status': 'ok', 'data': rows})


# ══════════════════════════════════════════════════════════════════════════════
#  REST API — DEMO MODE
# ══════════════════════════════════════════════════════════════════════════════

@app.route('/api/demo/<scenario>', methods=['GET'])
def api_demo_scenario(scenario):
    """GET full synthetic demo data for a scenario."""
    valid = ['low', 'moderate', 'high', 'severe', 'peak']
    if scenario not in valid:
        return jsonify({'status': 'error',
                        'message': f'Invalid scenario. Choose: {valid}'}), 400
    data = get_demo_data(scenario)
    # Also run signal optimization for demo
    from signal_optimizer import generate_scenario_demand
    demand = generate_scenario_demand(scenario)
    sig = optimize_signals(demand, method='webster')
    data['signals'] = sig
    return jsonify({'status': 'ok', 'data': data})


# ══════════════════════════════════════════════════════════════════════════════
#  REST API — REPORTS & EXPORT
# ══════════════════════════════════════════════════════════════════════════════

@app.route('/api/reports/summary', methods=['GET'])
def api_reports_summary():
    data = get_report_data(limit=200)
    return jsonify({'status': 'ok', 'data': {
        'stats': data['stats'],
        'vehicle_composition': data['vehicle_composition'],
        'generated_at': data['generated_at'],
    }})


@app.route('/api/export/csv', methods=['GET'])
def api_export_csv():
    """GET traffic history as CSV download."""
    limit = min(int(request.args.get('limit', 1000)), 5000)
    rows = export_csv_data(limit=limit)
    if not rows:
        return jsonify({'status': 'error', 'message': 'No data to export'}), 404

    si = io.StringIO()
    writer = csv.DictWriter(si, fieldnames=rows[0].keys())
    writer.writeheader()
    writer.writerows(rows)

    output = io.BytesIO(si.getvalue().encode('utf-8'))
    output.seek(0)
    filename = f"traffic_data_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
    return send_file(output, mimetype='text/csv',
                     as_attachment=True, download_name=filename)


@app.route('/api/export/json', methods=['GET'])
def api_export_json():
    """GET traffic history as JSON download."""
    limit = min(int(request.args.get('limit', 500)), 2000)
    rows = export_csv_data(limit=limit)
    output = io.BytesIO(json.dumps(rows, indent=2).encode('utf-8'))
    output.seek(0)
    filename = f"traffic_data_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    return send_file(output, mimetype='application/json',
                     as_attachment=True, download_name=filename)


# ══════════════════════════════════════════════════════════════════════════════
#  REST API — HEALTH / LIVE DATA FEED
# ══════════════════════════════════════════════════════════════════════════════

@app.route('/api/health', methods=['GET'])
def api_health():
    """Lightweight health + freshness check for the status badge."""
    from database import get_connection
    try:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("SELECT timestamp FROM traffic_readings ORDER BY timestamp DESC LIMIT 1")
        row = cur.fetchone()
        conn.close()
        last_ts = row['timestamp'] if row else None
        stale = False
        if last_ts:
            from datetime import timezone
            delta = (datetime.now() - datetime.fromisoformat(last_ts)).total_seconds()
            stale = delta > 600   # >10 minutes = stale
        return jsonify({
            'status': 'ok',
            'db_online': True,
            'models_ready': models_exist(),
            'last_reading': last_ts,
            'stale': stale,
        })
    except Exception as e:
        return jsonify({'status': 'error', 'db_online': False, 'message': str(e)}), 500


@app.route('/api/dashboard/live', methods=['GET'])
def api_dashboard_live():
    """Single endpoint that returns everything the dashboard needs for a live refresh."""
    try:
        from traffic_analytics import get_dashboard_data
        data = get_dashboard_data()
        return jsonify({'status': 'ok', 'data': data})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500


@app.route('/api/reports/charts', methods=['GET'])
def api_reports_charts():
    """Return chart data + stats for the reports page live refresh."""
    from traffic_analytics import get_report_data
    try:
        location = request.args.get('location')
        data = get_report_data(limit=200)
        hourly = get_hourly_trend(location=location)
        return jsonify({'status': 'ok',
                        'stats': data['stats'],
                        'hourly': hourly,
                        'vehicle_composition': data['vehicle_composition'],
                        'generated_at': data['generated_at']})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500


@app.route('/api/reports/table', methods=['GET'])
def api_reports_table():
    """Paginated, filterable traffic history for the reports table."""
    limit    = min(int(request.args.get('limit', 50)), 500)
    offset   = int(request.args.get('offset', 0))
    location = request.args.get('location')
    level    = request.args.get('level')

    from database import get_connection
    conn = get_connection()
    cur  = conn.cursor()
    conditions, params = [], []
    if location:
        conditions.append("location = ?"); params.append(location)
    if level:
        conditions.append("congestion_level = ?"); params.append(level)
    where = ("WHERE " + " AND ".join(conditions)) if conditions else ""
    cur.execute(f"SELECT * FROM traffic_readings {where} ORDER BY timestamp DESC LIMIT ? OFFSET ?",
                params + [limit, offset])
    rows = [dict(r) for r in cur.fetchall()]
    cur.execute(f"SELECT COUNT(*) as cnt FROM traffic_readings {where}", params)
    total = cur.fetchone()['cnt']
    conn.close()
    return jsonify({'status': 'ok', 'data': rows, 'total': total,
                    'limit': limit, 'offset': offset})


@app.route('/api/locations', methods=['GET'])
def api_locations():
    """Return distinct location names for filter dropdowns."""
    from database import get_connection
    conn = get_connection()
    cur  = conn.cursor()
    cur.execute("SELECT DISTINCT location FROM traffic_readings ORDER BY location")
    locs = [r['location'] for r in cur.fetchall()]
    conn.close()
    return jsonify({'status': 'ok', 'data': locs})


# ══════════════════════════════════════════════════════════════════════════════
#  STARTUP
# ══════════════════════════════════════════════════════════════════════════════

def startup():
    """Initialise DB and auto-train models if not present."""
    init_db()
    if not models_exist():
        print("[APP] Models not found — running quick training with mini dataset...")
        try:
            from generate_data import generate_dataset, seed_database
            from ml_models import train_congestion_classifier, train_traffic_predictor
            df = generate_dataset(n_days=7)   # quick 7-day dataset on first run
            train_congestion_classifier(df)
            train_traffic_predictor(df)
            seed_database(df, sample_size=500)
            print("[APP] Quick training complete.")
        except Exception as e:
            print(f"[APP] Auto-training failed (run generate_data.py manually): {e}")
    else:
        print("[APP] Models found — skipping training.")


if __name__ == '__main__':
    startup()
    print("\n" + "=" * 55)
    print("  AI Traffic Management System")
    print("  http://127.0.0.1:5000")
    print("=" * 55 + "\n")
    app.run(debug=True, host='0.0.0.0', port=5000)
