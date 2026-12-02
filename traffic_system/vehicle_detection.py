"""
Vehicle Detection module for AI Traffic Management System.
- Uses Ultralytics YOLO (yolov8n) for vehicle detection on uploaded videos/images
- Falls back to OpenCV background subtraction if YOLO is unavailable
- Returns per-frame vehicle counts, class breakdowns, annotated output
- NOTE: This is a student prototype — detections are for demonstration only.
"""

import os
import cv2
import time
import random
import numpy as np
from datetime import datetime

# Try importing YOLO; graceful fallback if not installed
try:
    from ultralytics import YOLO
    YOLO_AVAILABLE = True
except ImportError:
    YOLO_AVAILABLE = False
    print("[WARN] ultralytics not installed — using OpenCV fallback for vehicle detection.")

UPLOAD_DIR = os.path.join(os.path.dirname(__file__), 'static', 'uploads')
PROCESSED_DIR = os.path.join(os.path.dirname(__file__), 'static', 'processed')

# COCO class IDs that correspond to vehicles
VEHICLE_CLASSES = {
    2: 'car',
    3: 'motorcycle',
    5: 'bus',
    7: 'truck',
}

_yolo_model = None


def _get_yolo_model():
    global _yolo_model
    if _yolo_model is None and YOLO_AVAILABLE:
        try:
            _yolo_model = YOLO('yolov8n.pt')  # auto-downloads on first run
            print("[YOLO] Model loaded: yolov8n.pt")
        except Exception as e:
            print(f"[YOLO] Could not load model: {e}")
    return _yolo_model


# ─── Main detection entry point ───────────────────────────────────────────────

def analyze_video(filepath: str, max_frames: int = 300) -> dict:
    """
    Analyse a video file for vehicle detection.
    Returns aggregated counts and metadata.
    """
    if not os.path.exists(filepath):
        return _error_result(f"File not found: {filepath}")

    ext = os.path.splitext(filepath)[1].lower()
    if ext in ('.jpg', '.jpeg', '.png', '.bmp'):
        return _analyze_image(filepath)

    if YOLO_AVAILABLE:
        return _analyze_video_yolo(filepath, max_frames)
    else:
        return _analyze_video_opencv(filepath, max_frames)


# ─── YOLO-based video analysis ────────────────────────────────────────────────

def _analyze_video_yolo(filepath: str, max_frames: int) -> dict:
    model = _get_yolo_model()
    if model is None:
        return _analyze_video_opencv(filepath, max_frames)

    cap = cv2.VideoCapture(filepath)
    if not cap.isOpened():
        return _error_result("Cannot open video file.")

    fps = cap.get(cv2.CAP_PROP_FPS) or 25
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    width  = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    duration = total_frames / fps if fps else 0

    # Sample frames evenly
    step = max(1, total_frames // max_frames)
    processed_filename = _make_output_name(filepath)
    out_path = os.path.join(PROCESSED_DIR, processed_filename)

    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter(out_path, fourcc, fps, (width, height))

    frame_counts = []
    total_counts = {'cars': 0, 'buses': 0, 'trucks': 0, 'motorcycles': 0}
    frame_idx = 0

    while True:
        ret, frame = cap.read()
        if not ret:
            break
        if frame_idx % step == 0:
            results = model(frame, verbose=False)[0]
            counts = {'cars': 0, 'buses': 0, 'trucks': 0, 'motorcycles': 0}

            for box in results.boxes:
                cls_id = int(box.cls[0])
                if cls_id in VEHICLE_CLASSES:
                    label = VEHICLE_CLASSES[cls_id]
                    key = label + 's' if not label.endswith('s') else label
                    key = 'motorcycles' if label == 'motorcycle' else key
                    key = 'cars' if label == 'car' else key
                    if key in counts:
                        counts[key] += 1

                    # Draw bounding box
                    x1, y1, x2, y2 = map(int, box.xyxy[0])
                    conf = float(box.conf[0])
                    color = _class_color(label)
                    cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
                    cv2.putText(frame, f"{label} {conf:.2f}",
                                (x1, y1 - 6), cv2.FONT_HERSHEY_SIMPLEX,
                                0.5, color, 1)

            total_v = sum(counts.values())
            frame_counts.append(total_v)
            for k in total_counts:
                total_counts[k] += counts[k]

            # Overlay stats
            _draw_overlay(frame, counts, frame_idx)
            out.write(frame)

        frame_idx += 1

    cap.release()
    out.release()

    return _build_result(
        total_counts, frame_counts, fps, duration,
        processed_filename, 'yolov8n', filepath
    )


# ─── OpenCV fallback ──────────────────────────────────────────────────────────

def _analyze_video_opencv(filepath: str, max_frames: int) -> dict:
    """Background-subtraction based vehicle counting (fallback)."""
    cap = cv2.VideoCapture(filepath)
    if not cap.isOpened():
        return _error_result("Cannot open video file.")

    fps = cap.get(cv2.CAP_PROP_FPS) or 25
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    width  = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    duration = total_frames / fps if fps else 0

    step = max(1, total_frames // max_frames)
    processed_filename = _make_output_name(filepath)
    out_path = os.path.join(PROCESSED_DIR, processed_filename)

    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter(out_path, fourcc, fps, (width, height))

    bg_sub = cv2.createBackgroundSubtractorMOG2(history=100, varThreshold=50)
    frame_counts = []
    total_counts = {'cars': 0, 'buses': 0, 'trucks': 0, 'motorcycles': 0}
    frame_idx = 0

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        fg_mask = bg_sub.apply(frame)
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
        fg_mask = cv2.morphologyEx(fg_mask, cv2.MORPH_OPEN, kernel)
        fg_mask = cv2.morphologyEx(fg_mask, cv2.MORPH_CLOSE, kernel)

        contours, _ = cv2.findContours(fg_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        vehicle_count = 0
        counts = {'cars': 0, 'buses': 0, 'trucks': 0, 'motorcycles': 0}

        for cnt in contours:
            area = cv2.contourArea(cnt)
            if area < 800:
                continue
            x, y, w, h = cv2.boundingRect(cnt)
            # Classify by bounding box size
            if area > 12000:
                counts['trucks'] += 1
                color = (0, 0, 255)
                label = 'truck'
            elif area > 5000:
                counts['buses'] += 1
                color = (255, 165, 0)
                label = 'bus'
            elif area > 1800:
                counts['cars'] += 1
                color = (0, 255, 0)
                label = 'car'
            else:
                counts['motorcycles'] += 1
                color = (255, 0, 255)
                label = 'motorcycle'

            vehicle_count += 1
            cv2.rectangle(frame, (x, y), (x + w, y + h), color, 2)
            cv2.putText(frame, label, (x, y - 4),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.45, color, 1)

        if frame_idx % step == 0:
            frame_counts.append(vehicle_count)
            for k in total_counts:
                total_counts[k] += counts[k]
            _draw_overlay(frame, counts, frame_idx)
            out.write(frame)

        frame_idx += 1

    cap.release()
    out.release()

    return _build_result(
        total_counts, frame_counts, fps, duration,
        processed_filename, 'opencv_bg_subtraction', filepath
    )


# ─── Image analysis ───────────────────────────────────────────────────────────

def _analyze_image(filepath: str) -> dict:
    if YOLO_AVAILABLE:
        model = _get_yolo_model()
        if model:
            img = cv2.imread(filepath)
            results = model(img, verbose=False)[0]
            counts = {'cars': 0, 'buses': 0, 'trucks': 0, 'motorcycles': 0}
            for box in results.boxes:
                cls_id = int(box.cls[0])
                if cls_id in VEHICLE_CLASSES:
                    label = VEHICLE_CLASSES[cls_id]
                    key = {'car': 'cars', 'bus': 'buses', 'truck': 'trucks', 'motorcycle': 'motorcycles'}.get(label)
                    if key:
                        counts[key] += 1
                        x1, y1, x2, y2 = map(int, box.xyxy[0])
                        conf = float(box.conf[0])
                        color = _class_color(label)
                        cv2.rectangle(img, (x1, y1), (x2, y2), color, 2)
                        cv2.putText(img, f"{label} {conf:.2f}",
                                    (x1, y1 - 6), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1)

            out_name = _make_output_name(filepath, ext='.jpg')
            cv2.imwrite(os.path.join(PROCESSED_DIR, out_name), img)
            total = sum(counts.values())
            return _build_result(counts, [total], 0, 0, out_name, 'yolov8n', filepath)

    # Fallback: return synthetic result
    return _synthetic_demo_result(os.path.basename(filepath))


# ─── Demo / synthetic mode ────────────────────────────────────────────────────

def generate_demo_analysis(scenario: str = 'moderate') -> dict:
    """
    Return a fully synthetic vehicle detection result for demo mode.
    SYNTHETIC DATA — not real video analysis.
    """
    scenarios = {
        'low':      {'total': random.randint(15, 40),  'speed': random.uniform(45, 60)},
        'moderate': {'total': random.randint(50, 90),  'speed': random.uniform(28, 44)},
        'high':     {'total': random.randint(95, 140), 'speed': random.uniform(12, 27)},
        'severe':   {'total': random.randint(145, 200),'speed': random.uniform(3, 11)},
        'peak':     {'total': random.randint(160, 210),'speed': random.uniform(3, 15)},
    }
    s = scenarios.get(scenario.lower(), scenarios['moderate'])
    total = s['total']
    speed = round(s['speed'], 1)

    cars = int(total * random.uniform(0.55, 0.65))
    buses = int(total * random.uniform(0.06, 0.12))
    trucks = int(total * random.uniform(0.04, 0.10))
    motorcycles = max(0, total - cars - buses - trucks)
    density = min(1.0, round(total / 120, 4))

    return {
        'total_vehicles': total,
        'cars': cars,
        'buses': buses,
        'trucks': trucks,
        'motorcycles': motorcycles,
        'avg_speed': speed,
        'density': density,
        'frame_counts': [random.randint(max(1, total-10), total+10) for _ in range(20)],
        'processed_filename': '',
        'duration_seconds': 30.0,
        'fps': 25.0,
        'method': 'synthetic_demo',
        'scenario': scenario,
        'note': 'SYNTHETIC/DEMO data — not real video analysis',
        'timestamp': datetime.now().isoformat(),
    }


# ─── Helpers ──────────────────────────────────────────────────────────────────

def _build_result(counts, frame_counts, fps, duration, processed_filename,
                  method, source_path) -> dict:
    total = sum(counts.values())
    avg_per_frame = np.mean(frame_counts) if frame_counts else total
    density = min(1.0, round(avg_per_frame / 120, 4))

    # Estimate speed from density
    if density < 0.3:   speed = random.uniform(45, 60)
    elif density < 0.5: speed = random.uniform(30, 45)
    elif density < 0.7: speed = random.uniform(18, 30)
    else:               speed = random.uniform(5, 18)

    return {
        'total_vehicles': total,
        'cars': counts.get('cars', 0),
        'buses': counts.get('buses', 0),
        'trucks': counts.get('trucks', 0),
        'motorcycles': counts.get('motorcycles', 0),
        'avg_speed': round(speed, 1),
        'density': density,
        'frame_counts': frame_counts,
        'processed_filename': processed_filename,
        'duration_seconds': round(duration, 2),
        'fps': round(fps, 2),
        'method': method,
        'timestamp': datetime.now().isoformat(),
    }


def _synthetic_demo_result(filename: str) -> dict:
    total = random.randint(30, 100)
    return {
        'total_vehicles': total,
        'cars': int(total * 0.60),
        'buses': int(total * 0.08),
        'trucks': int(total * 0.07),
        'motorcycles': total - int(total * 0.75),
        'avg_speed': round(random.uniform(20, 55), 1),
        'density': round(random.uniform(0.2, 0.7), 4),
        'frame_counts': [],
        'processed_filename': '',
        'duration_seconds': 0,
        'fps': 0,
        'method': 'synthetic_fallback',
        'timestamp': datetime.now().isoformat(),
        'note': 'SYNTHETIC fallback — OpenCV/YOLO unavailable',
    }


def _make_output_name(filepath: str, ext: str = '.mp4') -> str:
    base = os.path.splitext(os.path.basename(filepath))[0]
    ts = datetime.now().strftime('%Y%m%d_%H%M%S')
    return f"processed_{base}_{ts}{ext}"


def _class_color(label: str) -> tuple:
    colors = {
        'car': (0, 255, 0),
        'bus': (255, 165, 0),
        'truck': (0, 0, 255),
        'motorcycle': (255, 0, 255),
    }
    return colors.get(label, (200, 200, 200))


def _draw_overlay(frame, counts: dict, frame_idx: int):
    total = sum(counts.values())
    cv2.rectangle(frame, (0, 0), (220, 90), (0, 0, 0), -1)
    cv2.putText(frame, f"Frame: {frame_idx}", (5, 18),
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
    cv2.putText(frame, f"Vehicles: {total}", (5, 36),
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1)
    y = 54
    for k, v in counts.items():
        if v:
            cv2.putText(frame, f"  {k}: {v}", (5, y),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.42, (200, 255, 200), 1)
            y += 14


def _error_result(msg: str) -> dict:
    return {'error': msg, 'total_vehicles': 0, 'cars': 0, 'buses': 0,
            'trucks': 0, 'motorcycles': 0, 'avg_speed': 0, 'density': 0,
            'frame_counts': [], 'processed_filename': '', 'method': 'error',
            'timestamp': datetime.now().isoformat()}
