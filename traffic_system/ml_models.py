"""
ML Models module for AI Traffic Management System.
- Random Forest congestion classifier (Low/Moderate/High/Severe)
- Random Forest traffic volume predictor (15/30 min horizons)
- Model persistence (save/load from models/ directory)
- Evaluation metrics: accuracy, precision, recall, F1, confusion matrix
"""

import os
import pickle
import numpy as np
import pandas as pd
from datetime import datetime

from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    confusion_matrix, classification_report
)

MODELS_DIR = os.path.join(os.path.dirname(__file__), 'models')
CONGESTION_MODEL_PATH = os.path.join(MODELS_DIR, 'congestion_classifier.pkl')
PREDICTION_MODEL_15_PATH = os.path.join(MODELS_DIR, 'traffic_predictor_15.pkl')
PREDICTION_MODEL_30_PATH = os.path.join(MODELS_DIR, 'traffic_predictor_30.pkl')
LABEL_ENCODER_PATH = os.path.join(MODELS_DIR, 'label_encoder.pkl')
METRICS_PATH = os.path.join(MODELS_DIR, 'model_metrics.pkl')

CONGESTION_LABELS = ['Low', 'Moderate', 'High', 'Severe']
CONGESTION_COLORS = {
    'Low': '#28a745',
    'Moderate': '#ffc107',
    'High': '#fd7e14',
    'Severe': '#dc3545',
}


# ─── Feature Engineering ──────────────────────────────────────────────────────

def build_features(record: dict) -> np.ndarray:
    """Convert a traffic record dict into a feature vector."""
    hour = _extract_hour(record.get('timestamp', datetime.now().isoformat()))
    is_peak = 1 if (7 <= hour <= 9 or 17 <= hour <= 20) else 0
    weather_map = {'Clear': 0, 'Cloudy': 1, 'Rain': 2, 'Fog': 3, 'Storm': 4}
    tod_map = {'Early Morning': 0, 'Morning': 1, 'Midday': 2,
               'Afternoon': 3, 'Evening': 4, 'Night': 5, 'Late Night': 6}

    features = [
        record.get('total_vehicles', 0),
        record.get('cars', 0),
        record.get('buses', 0),
        record.get('trucks', 0),
        record.get('motorcycles', 0),
        record.get('avg_speed', 0.0),
        record.get('density', 0.0),
        hour,
        is_peak,
        record.get('is_weekend', 0),
        weather_map.get(record.get('weather', 'Clear'), 0),
        tod_map.get(record.get('time_of_day', 'Morning'), 1),
    ]
    return np.array(features, dtype=float)


def build_feature_matrix(df: pd.DataFrame) -> np.ndarray:
    """Build feature matrix from a DataFrame."""
    records = df.to_dict('records')
    return np.array([build_features(r) for r in records])


def _extract_hour(ts: str) -> int:
    try:
        return datetime.fromisoformat(ts).hour
    except Exception:
        return 12


# ─── Train Congestion Classifier ──────────────────────────────────────────────

def train_congestion_classifier(df: pd.DataFrame) -> dict:
    """
    Train a Random Forest classifier to predict congestion level.
    Returns evaluation metrics dict.
    """
    X = build_feature_matrix(df)
    y = df['congestion_level'].values

    le = LabelEncoder()
    le.fit(CONGESTION_LABELS)
    y_enc = le.transform(y)

    X_train, X_test, y_train, y_test = train_test_split(
        X, y_enc, test_size=0.2, random_state=42, stratify=y_enc
    )

    clf = RandomForestClassifier(
        n_estimators=200,
        max_depth=15,
        min_samples_split=4,
        min_samples_leaf=2,
        random_state=42,
        n_jobs=-1,
        class_weight='balanced',
    )
    clf.fit(X_train, y_train)

    y_pred = clf.predict(X_test)
    labels_present = sorted(set(y_test.tolist() + y_pred.tolist()))
    label_names = [CONGESTION_LABELS[i] for i in labels_present]

    acc = accuracy_score(y_test, y_pred)
    prec = precision_score(y_test, y_pred, average='weighted', zero_division=0)
    rec = recall_score(y_test, y_pred, average='weighted', zero_division=0)
    f1 = f1_score(y_test, y_pred, average='weighted', zero_division=0)
    cm = confusion_matrix(y_test, y_pred, labels=labels_present).tolist()
    report = classification_report(
        y_test, y_pred, target_names=label_names, output_dict=True, zero_division=0
    )

    metrics = {
        'accuracy': round(acc, 4),
        'precision': round(prec, 4),
        'recall': round(rec, 4),
        'f1_score': round(f1, 4),
        'confusion_matrix': cm,
        'confusion_matrix_labels': label_names,
        'classification_report': report,
        'trained_at': datetime.now().isoformat(),
        'n_samples': len(df),
        'n_features': X.shape[1],
    }

    # Save
    os.makedirs(MODELS_DIR, exist_ok=True)
    with open(CONGESTION_MODEL_PATH, 'wb') as f:
        pickle.dump(clf, f)
    with open(LABEL_ENCODER_PATH, 'wb') as f:
        pickle.dump(le, f)
    with open(METRICS_PATH, 'wb') as f:
        pickle.dump(metrics, f)

    print(f"[ML] Congestion classifier trained. Accuracy={acc:.4f}")
    return metrics


# ─── Train Traffic Predictor ──────────────────────────────────────────────────

def train_traffic_predictor(df: pd.DataFrame) -> dict:
    """
    Train Random Forest regressors for 15-min and 30-min vehicle count prediction.
    """
    df = df.sort_values('timestamp').reset_index(drop=True)
    X = build_feature_matrix(df)

    # Shift targets: predict next 15-min and 30-min windows
    # We approximate using row offsets (assuming 5-min intervals → 3 rows = 15 min)
    shift_15 = max(1, len(df) // 100)
    shift_30 = max(2, len(df) // 50)

    y15 = df['total_vehicles'].shift(-shift_15).fillna(df['total_vehicles']).values
    y30 = df['total_vehicles'].shift(-shift_30).fillna(df['total_vehicles']).values

    X_tr, X_te, y15_tr, y15_te = train_test_split(X, y15, test_size=0.2, random_state=42)
    _, _, y30_tr, y30_te = train_test_split(X, y30, test_size=0.2, random_state=42)

    reg15 = RandomForestRegressor(n_estimators=150, max_depth=12, random_state=42, n_jobs=-1)
    reg15.fit(X_tr, y15_tr)

    reg30 = RandomForestRegressor(n_estimators=150, max_depth=12, random_state=42, n_jobs=-1)
    reg30.fit(X_tr, y30_tr)

    pred15 = reg15.predict(X_te)
    pred30 = reg30.predict(X_te)

    from sklearn.metrics import mean_absolute_error, r2_score
    metrics = {
        'mae_15': round(mean_absolute_error(y15_te, pred15), 2),
        'r2_15': round(r2_score(y15_te, pred15), 4),
        'mae_30': round(mean_absolute_error(y30_te, pred30), 2),
        'r2_30': round(r2_score(y30_te, pred30), 4),
        'trained_at': datetime.now().isoformat(),
    }

    with open(PREDICTION_MODEL_15_PATH, 'wb') as f:
        pickle.dump(reg15, f)
    with open(PREDICTION_MODEL_30_PATH, 'wb') as f:
        pickle.dump(reg30, f)

    print(f"[ML] Traffic predictors trained. MAE-15={metrics['mae_15']}, MAE-30={metrics['mae_30']}")
    return metrics


# ─── Inference ────────────────────────────────────────────────────────────────

def load_congestion_model():
    if not os.path.exists(CONGESTION_MODEL_PATH):
        return None, None
    with open(CONGESTION_MODEL_PATH, 'rb') as f:
        clf = pickle.load(f)
    with open(LABEL_ENCODER_PATH, 'rb') as f:
        le = pickle.load(f)
    return clf, le


def load_prediction_models():
    reg15, reg30 = None, None
    if os.path.exists(PREDICTION_MODEL_15_PATH):
        with open(PREDICTION_MODEL_15_PATH, 'rb') as f:
            reg15 = pickle.load(f)
    if os.path.exists(PREDICTION_MODEL_30_PATH):
        with open(PREDICTION_MODEL_30_PATH, 'rb') as f:
            reg30 = pickle.load(f)
    return reg15, reg30


def predict_congestion(record: dict) -> dict:
    """Predict congestion level for a single traffic record."""
    clf, le = load_congestion_model()
    if clf is None:
        return _rule_based_congestion(record)

    features = build_features(record).reshape(1, -1)
    pred_enc = clf.predict(features)[0]
    proba = clf.predict_proba(features)[0]
    label = le.inverse_transform([pred_enc])[0]
    confidence = float(np.max(proba))

    return {
        'congestion_level': label,
        'confidence': round(confidence, 4),
        'color': CONGESTION_COLORS.get(label, '#6c757d'),
        'probabilities': {
            le.inverse_transform([i])[0]: round(float(p), 4)
            for i, p in enumerate(proba)
        },
        'method': 'random_forest',
    }


def predict_traffic_volume(record: dict) -> dict:
    """Predict traffic volume for 15 and 30 minutes ahead."""
    reg15, reg30 = load_prediction_models()
    features = build_features(record).reshape(1, -1)
    current = record.get('total_vehicles', 50)

    if reg15 is not None:
        p15 = max(0, int(reg15.predict(features)[0]))
    else:
        p15 = _rule_based_forecast(current, 15)

    if reg30 is not None:
        p30 = max(0, int(reg30.predict(features)[0]))
    else:
        p30 = _rule_based_forecast(current, 30)

    c15 = _volume_to_congestion(p15)
    c30 = _volume_to_congestion(p30)

    return {
        'current_vehicles': current,
        'predicted_15min': p15,
        'predicted_30min': p30,
        'congestion_15min': c15,
        'congestion_30min': c30,
        'color_15min': CONGESTION_COLORS.get(c15, '#6c757d'),
        'color_30min': CONGESTION_COLORS.get(c30, '#6c757d'),
        'method': 'random_forest' if reg15 else 'rule_based',
    }


def get_model_metrics() -> dict:
    if os.path.exists(METRICS_PATH):
        with open(METRICS_PATH, 'rb') as f:
            return pickle.load(f)
    return {}


def models_exist() -> bool:
    return (
        os.path.exists(CONGESTION_MODEL_PATH) and
        os.path.exists(PREDICTION_MODEL_15_PATH)
    )


# ─── Rule-based fallbacks ─────────────────────────────────────────────────────

def _rule_based_congestion(record: dict) -> dict:
    density = record.get('density', 0.0)
    speed = record.get('avg_speed', 50.0)
    vehicles = record.get('total_vehicles', 0)

    score = 0
    if density > 0.8 or vehicles > 150: score += 3
    elif density > 0.6 or vehicles > 100: score += 2
    elif density > 0.4 or vehicles > 60: score += 1

    if speed < 15: score += 2
    elif speed < 25: score += 1

    hour = _extract_hour(record.get('timestamp', ''))
    if 7 <= hour <= 9 or 17 <= hour <= 20: score += 1

    if score >= 5: level = 'Severe'
    elif score >= 3: level = 'High'
    elif score >= 1: level = 'Moderate'
    else: level = 'Low'

    return {
        'congestion_level': level,
        'confidence': 0.75,
        'color': CONGESTION_COLORS[level],
        'probabilities': {},
        'method': 'rule_based',
    }


def _rule_based_forecast(current: int, minutes: int) -> int:
    hour = datetime.now().hour
    factor = 1.0
    if 7 <= hour <= 9: factor = 1.2
    elif 17 <= hour <= 20: factor = 1.15
    elif 23 <= hour or hour <= 5: factor = 0.7
    noise = np.random.normal(0, current * 0.05)
    return max(0, int(current * factor + noise))


def _volume_to_congestion(vehicles: int) -> str:
    if vehicles >= 150: return 'Severe'
    if vehicles >= 100: return 'High'
    if vehicles >= 60: return 'Moderate'
    return 'Low'
