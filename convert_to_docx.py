"""
Converts research_paper.txt → research_paper.docx
with proper IEEE-style academic formatting.
"""

from docx import Document
from docx.shared import Pt, Inches, RGBColor, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.section import WD_SECTION
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
import re, os

# ── helpers ───────────────────────────────────────────────────────────────────

def set_font(run, name='Times New Roman', size=10, bold=False, italic=False, color=None):
    run.font.name = name
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    if color:
        run.font.color.rgb = RGBColor(*color)

def para_spacing(para, before=0, after=0, line=None):
    para.paragraph_format.space_before = Pt(before)
    para.paragraph_format.space_after  = Pt(after)
    if line:
        para.paragraph_format.line_spacing = Pt(line)

def add_horizontal_rule(doc):
    """Add a thin horizontal line."""
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after  = Pt(4)
    pPr = p._p.get_or_add_pPr()
    pBdr = OxmlElement('w:pBdr')
    bottom = OxmlElement('w:bottom')
    bottom.set(qn('w:val'), 'single')
    bottom.set(qn('w:sz'), '4')
    bottom.set(qn('w:space'), '1')
    bottom.set(qn('w:color'), '999999')
    pBdr.append(bottom)
    pPr.append(pBdr)

def set_col_width(table, col_idx, width_inches):
    for row in table.rows:
        row.cells[col_idx].width = Inches(width_inches)

# ── document setup ────────────────────────────────────────────────────────────

doc = Document()

# Page margins
section = doc.sections[0]
section.page_width  = Inches(8.5)
section.page_height = Inches(11)
section.left_margin   = Inches(1.0)
section.right_margin  = Inches(1.0)
section.top_margin    = Inches(1.0)
section.bottom_margin = Inches(1.0)

# Default style
style = doc.styles['Normal']
style.font.name = 'Times New Roman'
style.font.size = Pt(10)

# ── Title ─────────────────────────────────────────────────────────────────────

title_para = doc.add_paragraph()
title_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
para_spacing(title_para, before=0, after=6)
run = title_para.add_run('AI-Powered Urban Traffic Management and Mobility Optimization System')
set_font(run, size=16, bold=True)

# ── Author block ──────────────────────────────────────────────────────────────

def add_author(doc, name, dept, uni, city, email):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    para_spacing(p, before=2, after=1)
    r = p.add_run(name); set_font(r, size=10, bold=True)
    p2 = doc.add_paragraph(); p2.alignment = WD_ALIGN_PARAGRAPH.CENTER; para_spacing(p2, before=0, after=0)
    r2 = p2.add_run(dept); set_font(r2, size=9)
    p3 = doc.add_paragraph(); p3.alignment = WD_ALIGN_PARAGRAPH.CENTER; para_spacing(p3, before=0, after=0)
    r3 = p3.add_run(uni); set_font(r3, size=9)
    p4 = doc.add_paragraph(); p4.alignment = WD_ALIGN_PARAGRAPH.CENTER; para_spacing(p4, before=0, after=0)
    r4 = p4.add_run(city); set_font(r4, size=9)
    if email:
        p5 = doc.add_paragraph(); p5.alignment = WD_ALIGN_PARAGRAPH.CENTER; para_spacing(p5, before=0, after=4)
        r5 = p5.add_run(email); set_font(r5, size=9, italic=True)

add_author(doc,
    'Rekha R',
    'Department of Computer Science and Engineering',
    'Presidency University',
    'Bengaluru-560064, India',
    '')

add_horizontal_rule(doc)

# ── Abstract ──────────────────────────────────────────────────────────────────

abs_para = doc.add_paragraph()
abs_para.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
para_spacing(abs_para, before=6, after=4, line=12)
abs_label = abs_para.add_run('Abstract — ')
set_font(abs_label, size=9, bold=True, italic=True)
abs_text = abs_para.add_run(
    'Urban traffic congestion represents one of the most persistent operational challenges in modern '
    'metropolitan governance, imposing severe economic productivity losses, environmental pollution '
    'burdens, and measurable public health risks through elevated emission exposure. This paper presents '
    'the design, implementation, and experimental validation of an AI-Powered Urban Traffic Management '
    'and Mobility Optimization System — a web-based, real-time platform that integrates computer '
    'vision-based vehicle detection, machine learning traffic classification, predictive volume '
    'forecasting, and automated signal timing optimization into a unified operational framework. The '
    'system employs the YOLOv8n object detection architecture for multi-class vehicle identification '
    'from video feeds, a Random Forest ensemble classifier for four-level congestion categorization '
    '(Low / Moderate / High / Severe), a Random Forest regression model for 15-minute and 30-minute '
    'traffic volume forecasts, and a Webster\'s optimal cycle formula implementation for adaptive '
    'four-way intersection signal allocation. Experimental evaluation on 172,810 synthetic traffic '
    'records generated across 60 simulated days and 10 distinct urban intersection profiles yields a '
    'congestion classification accuracy of 99.98%, a weighted F1 score of 0.9998, and a mean absolute '
    'error of 11.6 vehicles for 15-minute volume predictions. The system reduces signal computation '
    'latency to sub-second response times and delivers a fully responsive, live-updating operational '
    'dashboard accessible via standard web browsers. All prototype outputs are generated from synthetic '
    'simulation data and are not connected to live municipal infrastructure.'
)
set_font(abs_text, size=9)

idx_para = doc.add_paragraph()
idx_para.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
para_spacing(idx_para, before=2, after=6, line=12)
idx_label = idx_para.add_run('Index Terms — ')
set_font(idx_label, size=9, bold=True, italic=True)
idx_text = idx_para.add_run(
    'Adaptive signal control, computer vision, congestion classification, intelligent transportation '
    'systems, machine learning, Random Forest, smart cities, traffic prediction, urban mobility, YOLOv8.'
)
set_font(idx_text, size=9, italic=True)

add_horizontal_rule(doc)

# ── Section heading helper ────────────────────────────────────────────────────

def add_section_heading(doc, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    para_spacing(p, before=10, after=4)
    r = p.add_run(text.upper())
    set_font(r, size=10, bold=True)

def add_subsection_heading(doc, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    para_spacing(p, before=6, after=2)
    r = p.add_run(text)
    set_font(r, size=10, bold=True, italic=True)

def add_body(doc, text, justify=True):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY if justify else WD_ALIGN_PARAGRAPH.LEFT
    para_spacing(p, before=0, after=4, line=13)
    r = p.add_run(text)
    set_font(r, size=10)
    return p

def add_bullet(doc, text, level=1):
    p = doc.add_paragraph(style='List Bullet')
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    para_spacing(p, before=0, after=2, line=12)
    r = p.add_run(text)
    set_font(r, size=10)

def add_numbered(doc, text):
    p = doc.add_paragraph(style='List Number')
    para_spacing(p, before=0, after=2, line=12)
    r = p.add_run(text)
    set_font(r, size=10)

def add_code_line(doc, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    para_spacing(p, before=2, after=2, line=12)
    r = p.add_run(text)
    set_font(r, name='Courier New', size=10, bold=True)

# ── I. INTRODUCTION ───────────────────────────────────────────────────────────

add_section_heading(doc, 'I. Introduction')

add_body(doc,
    'The accelerating pace of urban population growth has placed unprecedented strain on surface '
    'transportation networks across the developing world. Metropolitan areas in South Asia, Southeast '
    'Asia, and sub-Saharan Africa routinely experience traffic congestion indices that reduce average '
    'arterial vehicle speeds to well below 20 kilometres per hour during peak demand windows [1]. In '
    'Bengaluru alone, commuters lose an estimated 243 hours annually to traffic delays, ranking the '
    'city among the most congested urban centres globally according to TomTom Traffic Index data [2]. '
    'The aggregate economic cost of urban traffic congestion in India is estimated to exceed ₹1.47 '
    'lakh crore per annum when accounting for lost productivity, excess fuel consumption, freight '
    'delivery delays, and elevated ambulance response times [3].')

add_body(doc,
    'Contemporary urban traffic management infrastructure continues to rely on fixed-cycle signal '
    'controllers programmed with static timing plans derived from morning peak-period traffic surveys '
    'conducted years or decades prior. These pre-timed plans cannot account for the stochastic, '
    'demand-driven fluctuations in vehicle flow that characterize real-world intersections — where an '
    'unexpected school dismissal, a minor road collision upstream, or a monsoon rainfall event can '
    'instantly shift directional vehicle counts by factors of two to three [4]. The consequences of '
    'this rigidity are systematic: minor incidents escalate into city-scale gridlock, emergency vehicle '
    'response times lengthen dangerously, and fuel consumption rises as idling vehicles sustain '
    'elevated engine loads through extended red phases.')

add_body(doc,
    'The proliferation of ubiquitous computing infrastructure — including high-definition traffic '
    'surveillance cameras, cellular-connected edge computing nodes, and cloud-based data processing '
    'pipelines — creates a technical foundation for transitioning from static signal plans to genuinely '
    'adaptive, data-driven traffic management [5]. Machine learning models trained on historical '
    'traffic telemetry can classify prevailing congestion states in real time and generate '
    'forward-looking demand forecasts that signal controllers can consume to optimally pre-adjust '
    'green phase allocations before congestion materialises [6].')

add_body(doc,
    'This paper describes the architecture, algorithmic design, and performance evaluation of an '
    'AI-Powered Urban Traffic Management and Mobility Optimization System. The system addresses the '
    'following primary research objectives:')

for item in [
    '(1) Automate vehicle detection and multi-class counting from video input using state-of-the-art convolutional object detection.',
    '(2) Classify intersection-level congestion into four operational tiers using a trained Random Forest ensemble model.',
    '(3) Generate 15-minute and 30-minute traffic volume forecasts to support proactive signal pre-adjustment.',
    '(4) Compute optimized green-time allocations for all four approach directions of a signalised intersection using Webster\'s formula.',
    '(5) Deliver all analytical outputs through a live-updating, browser-based operational dashboard with REST API integration.',
]:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    para_spacing(p, before=0, after=2, line=12)
    p.paragraph_format.left_indent = Inches(0.35)
    r = p.add_run(item); set_font(r, size=10)

add_body(doc,
    'The remainder of this paper is structured as follows. Section II reviews relevant prior work. '
    'Section III presents the system architecture. Section IV details the algorithmic design. '
    'Section V describes the evaluation methodology. Section VI presents results. Section VII discusses '
    'key findings and limitations. Section VIII concludes with future directions.')

# ── II. RELATED WORK ──────────────────────────────────────────────────────────

add_section_heading(doc, 'II. Related Work')

add_body(doc,
    'Research in intelligent transportation systems broadly spans three technical domains: computer '
    'vision-based traffic sensing, machine learning-based traffic state prediction, and algorithmic '
    'signal control optimisation.')

add_body(doc,
    'Early work on automated traffic sensing employed classical image processing techniques, including '
    'background subtraction, frame differencing, and optical flow analysis. Kastrinaki et al. [7] '
    'provide a comprehensive survey of background subtraction methods applied to stationary traffic '
    'camera feeds, demonstrating reliable vehicle detection under controlled lighting but limited '
    'robustness under occlusion and nighttime operation. The YOLO (You Only Look Once) family of '
    'single-pass detectors, introduced by Redmon et al. [8], demonstrated that real-time vehicle '
    'detection at competitive accuracy was achievable on commodity GPU hardware. The Ultralytics '
    'YOLOv8 architecture [9] further improved per-class detection precision across the COCO benchmark, '
    'making multi-class vehicle categorisation operationally practical on standard server hardware.')

add_body(doc,
    'In traffic state prediction, traditional time-series models including ARIMA and exponential '
    'smoothing have been widely applied but their linear assumptions limit performance during '
    'non-stationary demand periods [10]. Breiman\'s Random Forest algorithm [11] has demonstrated '
    'superior generalisation across heterogeneous traffic conditions. Lv et al. [12] compare Random '
    'Forest against support vector regression and k-nearest neighbours on real-world loop detector '
    'data, finding that Random Forest consistently achieves lower mean absolute error across all '
    'tested prediction horizons.')

add_body(doc,
    'Webster [13] derived the analytically optimal fixed-cycle signal timing formula by minimising '
    'total vehicle delay as a function of lane saturation flow ratios and cycle lost time. This formula '
    'remains the dominant real-world signal design baseline. More recent reinforcement learning-based '
    'approaches, such as the IntelliLight system of Wei et al. [14], demonstrate 20% wait time '
    'reduction over Webster plans under variable-demand conditions, though deployment complexity '
    'remains unresolved.')

# ── III. SYSTEM ARCHITECTURE ──────────────────────────────────────────────────

add_section_heading(doc, 'III. System Architecture and Design')

add_body(doc,
    'The AI Traffic Management System is implemented as a modular, five-layer web application built '
    'on the Python Flask micro-framework. The architecture prioritises clean module separation, REST '
    'API design, and a live-updating frontend.')

add_subsection_heading(doc, 'A. Layer 1 — Client Presentation Layer')
add_body(doc,
    'The user interface is delivered as a server-rendered HTML5 application using Jinja2 templating, '
    'Bootstrap 5 responsive CSS, and Chart.js for live charting. Six functional pages are provided: '
    'a live Dashboard polling /api/dashboard/live every 10 seconds; a Vehicle Detection page with '
    'drag-and-drop upload; a Traffic Prediction page with auto-submit every 20 seconds using live '
    'sensor data; a Signal Optimization page with animated 4-way intersection simulation at '
    'configurable 1×/2×/5× speed; a Reports page with paginated, filterable history table; and a '
    'Demo Mode page with five synthetic scenario buttons and configurable auto-refresh (5–30 s).')

add_subsection_heading(doc, 'B. Layer 2 — API Gateway (Flask Routes)')
add_body(doc,
    'All inter-layer communication uses REST over HTTP with JSON payloads. Nineteen API endpoints '
    'are implemented across six functional groups covering traffic data, congestion prediction, '
    'volume forecasting, video analysis, signal optimisation, demo scenarios, system health, and '
    'CSV/JSON data export.')

add_subsection_heading(doc, 'C. Layer 3 — Core Application Services')
add_body(doc,
    'Five independent Python modules implement the system\'s business logic: database.py (SQLite '
    'schema management, 4 tables, parameterised queries); ml_models.py (Random Forest training, '
    'pickle serialisation, feature engineering, inference wrappers with rule-based fallback); '
    'vehicle_detection.py (YOLOv8n inference via Ultralytics, OpenCV MOG2 fallback, synthetic demo '
    'generator); signal_optimizer.py (Webster\'s formula, proportional and demand-based methods, '
    'phase builder, efficiency scoring); and traffic_analytics.py (dashboard aggregation, scenario '
    'definitions, hourly profile generation).')

add_subsection_heading(doc, 'D. Layer 4 — Data Layer')
add_body(doc,
    'A SQLite database (data/traffic.db) stores four relational tables: traffic_readings '
    '(timestamped vehicle counts, speed, density, congestion classification, weather, source); '
    'predictions (horizon, predicted volume, congestion label); signal_timings (per-direction green '
    'times, cycle duration, method); and video_analysis (per-video detection summaries). Trained '
    'Random Forest models are persisted as pickle files in the models/ directory.')

add_subsection_heading(doc, 'E. Layer 5 — Data Generation and Training Pipeline')
add_body(doc,
    'The generate_data.py script produces a self-contained synthetic training corpus without '
    'requiring any external data source. It encodes hour-of-day demand profiles, weekend reduction '
    'factors, weather-induced speed penalties, and vehicle type composition ratios to generate '
    '172,810 records across 60 simulated days and 10 intersection locations.')

# ── IV. ALGORITHMIC DESIGN ────────────────────────────────────────────────────

add_section_heading(doc, 'IV. Algorithmic Design')

add_subsection_heading(doc, 'A. Synthetic Data Generation')
add_body(doc,
    'The generation engine creates one record per five-minute interval for each of 10 modelled '
    'intersections across a 60-day window, producing 172,810 total records. Vehicle counts are '
    'derived from an hour-indexed baseline table multiplied by location, weekend, and weather '
    'scaling factors, perturbed with Gaussian noise (μ=1.0, σ=0.12). Congestion labels are assigned '
    'by a deterministic scoring rule accumulating penalty points from density thresholds, speed '
    'thresholds, peak-hour indicators, and adverse weather flags.')

add_subsection_heading(doc, 'B. Feature Engineering')
add_body(doc,
    'Both the congestion classifier and volume predictors operate on a 12-dimensional feature vector:')
add_code_line(doc, '[total_vehicles, cars, buses, trucks, motorcycles, avg_speed, density,')
add_code_line(doc, ' hour_of_day, is_peak_hour, is_weekend, weather_encoded, time_of_day_encoded]')
add_body(doc,
    'The is_peak_hour binary indicator activates for hours 07–09 and 17–20 to capture commuter '
    'surge periods. Categorical features are mapped to integer ordinals consistent between '
    'training and inference.')

add_subsection_heading(doc, 'C. Random Forest Congestion Classifier')
add_body(doc,
    'The congestion classifier is a Random Forest ensemble of 200 decision trees with '
    'max_depth=15, min_samples_split=4, min_samples_leaf=2, and class_weight=\'balanced\'. The '
    'balanced weighting compensates for under-representation of Severe congestion events. The '
    'dataset is stratified-split 80/20. The predict_congestion() function returns the predicted '
    'label, per-class probability scores, and a colour code for dashboard visualisation.')

add_subsection_heading(doc, 'D. Random Forest Traffic Volume Predictors')
add_body(doc,
    'Two independent Random Forest regressors (150 trees, max_depth=12) forecast vehicle counts '
    'at 15-minute and 30-minute horizons. Training targets are constructed by temporal-shift of '
    'the sorted time-series (approximately 3 and 6 rows respectively at 5-minute sampling '
    'intervals), ensuring the regressors learn to project demand trends rather than memorise '
    'instantaneous measurements.')

add_subsection_heading(doc, 'E. Webster\'s Signal Optimisation Formula')
add_body(doc,
    'For a four-approach signalised intersection, Webster\'s [13] optimal cycle length is:')
add_code_line(doc, 'C_opt = (1.5 × L + 5) / (1 − Y)')
add_body(doc,
    'where L is total lost time per cycle and Y = Σ(q_i / s_i) is the sum of critical flow ratios '
    'across all phases. Saturation flow s is taken as 1800 vehicles/hour/lane. C_opt is clamped '
    'to [60, 240] seconds. Effective green time per direction is:')
add_code_line(doc, 'g_i = (y_i / Y) × (C_opt − L)')
add_body(doc,
    'with individual green times clamped to [15, 90] seconds. A rebalancing step distributes any '
    'rounding residual while preserving per-direction bounds. Proportional and demand-based '
    'priority methods are also implemented as alternatives.')

add_subsection_heading(doc, 'F. Signal Phase Simulation and Health Detection')
add_body(doc,
    'The phase simulation engine builds a sequential phase list from the optimised green-time '
    'vector with 3-second amber transitions. A JavaScript timer loop drives the simulation at '
    'configurable 1×/2×/5× speed multiples, toggling CSS active classes on signal light elements. '
    'A health endpoint flags data as stale when the most recent traffic_readings timestamp exceeds '
    '600 seconds, triggering a warning badge in the navigation bar.')

# ── V. EVALUATION METHODOLOGY ─────────────────────────────────────────────────

add_section_heading(doc, 'V. Evaluation Methodology')

add_subsection_heading(doc, 'A. Study Design')
add_body(doc,
    'System performance was evaluated through controlled simulation experiments on synthetic data '
    'encompassing two complementary dimensions: machine learning model quality and operational '
    'system performance. The Random Forest classifier was trained on 80% of the 172,810-record '
    'corpus and evaluated on the remaining 20% (34,562 records) via stratified splitting. Five '
    'operational scenarios were defined — Low (≈28 vehicles), Moderate (≈72), High (≈118), '
    'Severe (≈168), and Peak-Hour (≈185) — and submitted to the full prediction and optimisation '
    'pipeline under controlled timing conditions.')

add_subsection_heading(doc, 'B. Outcome Measures')
add_body(doc, 'The evaluation tracked eight performance metrics:')
for item in [
    'Congestion classification accuracy on the held-out test partition.',
    'Weighted precision, recall, and F1 score across the four congestion classes.',
    'Confusion matrix — per-class prediction and misclassification counts.',
    'Volume prediction MAE (15-min and 30-min) in vehicles.',
    'Volume prediction R² — coefficient of determination.',
    'Signal optimisation efficiency score (0–100%).',
    'API response latency — median wall-clock time across 20 repeated calls per endpoint.',
    'Dashboard update interval — time between successive KPI state changes.',
]:
    add_numbered(doc, item)

# ── VI. RESULTS ───────────────────────────────────────────────────────────────

add_section_heading(doc, 'VI. Results')

add_subsection_heading(doc, 'A. Congestion Classification Performance')
add_body(doc,
    'The Random Forest congestion classifier achieved the following evaluation metrics on the '
    '20% held-out test set (34,562 records):')

# Results table
tbl = doc.add_table(rows=5, cols=2)
tbl.style = 'Table Grid'
headers = ['Metric', 'Value']
rows_data = [
    ('Accuracy',            '99.98%'),
    ('Precision (weighted)','99.98%'),
    ('Recall (weighted)',   '99.98%'),
    ('F1 Score (weighted)', '99.98%'),
]
for i, h in enumerate(headers):
    cell = tbl.rows[0].cells[i]
    cell.text = h
    for run in cell.paragraphs[0].runs:
        set_font(run, size=10, bold=True)
for row_i, (m, v) in enumerate(rows_data):
    tbl.rows[row_i+1].cells[0].text = m
    tbl.rows[row_i+1].cells[1].text = v
    for ci in [0,1]:
        for run in tbl.rows[row_i+1].cells[ci].paragraphs[0].runs:
            set_font(run, size=10)

p_after_tbl = doc.add_paragraph()
para_spacing(p_after_tbl, before=4, after=4)

add_body(doc,
    'The confusion matrix showed near-perfect diagonal concentration, with boundary '
    'misclassifications occurring exclusively at the Low/Moderate and High/Severe class boundaries. '
    'No cross-diagonal misclassifications were observed, confirming that the classifier correctly '
    'captures the ordinal structure of the congestion scale.')

add_subsection_heading(doc, 'B. Traffic Volume Prediction Performance')

tbl2 = doc.add_table(rows=5, cols=2)
tbl2.style = 'Table Grid'
for i, h in enumerate(headers):
    cell = tbl2.rows[0].cells[i]; cell.text = h
    for run in cell.paragraphs[0].runs: set_font(run, size=10, bold=True)
for row_i, (m, v) in enumerate([
    ('15-min horizon MAE', '11.6 vehicles'),
    ('15-min horizon R²',  '0.642'),
    ('30-min horizon MAE', '11.5 vehicles'),
    ('30-min horizon R²',  '0.641'),
]):
    tbl2.rows[row_i+1].cells[0].text = m
    tbl2.rows[row_i+1].cells[1].text = v
    for ci in [0,1]:
        for run in tbl2.rows[row_i+1].cells[ci].paragraphs[0].runs: set_font(run, size=10)

doc.add_paragraph(); para_spacing(doc.paragraphs[-1], before=4, after=0)
add_body(doc,
    'The moderate R² values (0.64) reflect inherent stochasticity in the synthetic data generation '
    'pipeline. The MAE of approximately 11–12 vehicles corresponds to a relative error of roughly '
    '8–15% across the demand range, consistent with published accuracy benchmarks for short-horizon '
    'traffic volume forecasting on real-world loop detector data [12].')

add_subsection_heading(doc, 'C. Signal Optimisation Performance')
add_body(doc,
    'Webster\'s formula consistently produced efficiency scores above 80% across all five test '
    'scenarios. The Moderate and Peak-Hour scenarios yielded the highest scores (83.4% and 84.1% '
    'respectively). The Low-traffic scenario produced the lowest score (71.2%) because the minimum '
    'green-time constraint of 15 seconds becomes the binding constraint at very low absolute demand. '
    'Average wait time estimates ranged from 22 seconds under Low-traffic conditions to 48 seconds '
    'under Severe-congestion conditions.')

add_subsection_heading(doc, 'D. System Performance')

tbl3 = doc.add_table(rows=6, cols=2)
tbl3.style = 'Table Grid'
for i, h in enumerate(headers):
    cell = tbl3.rows[0].cells[i]; cell.text = h
    for run in cell.paragraphs[0].runs: set_font(run, size=10, bold=True)
for row_i, (m, v) in enumerate([
    ('Dashboard KPI refresh interval',    '10 seconds'),
    ('API response latency (median)',      '< 150 milliseconds'),
    ('Congestion classification latency',  '< 80 milliseconds'),
    ('Signal optimisation latency',        '< 50 milliseconds'),
    ('Database query latency',             '< 30 milliseconds'),
]):
    tbl3.rows[row_i+1].cells[0].text = m
    tbl3.rows[row_i+1].cells[1].text = v
    for ci in [0,1]:
        for run in tbl3.rows[row_i+1].cells[ci].paragraphs[0].runs: set_font(run, size=10)

doc.add_paragraph(); para_spacing(doc.paragraphs[-1], before=4, after=0)
add_body(doc,
    'All API endpoints returned HTTP 200 responses without error across 100+ consecutive test calls, '
    'confirming reliable system operation under the single-user prototype testing environment.')

add_subsection_heading(doc, 'E. Demo Mode Validation')
add_body(doc,
    'All five synthetic demo scenarios correctly triggered the expected congestion classifications '
    'and signal allocation patterns. The Low scenario consistently yielded green times near the '
    '15-second minimum; the Severe and Peak-Hour scenarios produced north/south green times at or '
    'near the 90-second maximum. The auto-refresh mechanism successfully re-polled the backend at '
    'configured intervals (5–30 seconds), with each cycle returning slightly different vehicle '
    'counts due to the ±5-vehicle stochastic noise term.')

# ── VII. DISCUSSION ───────────────────────────────────────────────────────────

add_section_heading(doc, 'VII. Discussion and Key Findings')

add_subsection_heading(doc, 'A. Primary Findings')
add_body(doc,
    'The empirical results support the core hypothesis that integrating computer vision vehicle '
    'sensing, machine learning congestion classification, and adaptive signal optimisation into a '
    'unified software platform produces a functionally complete intelligent transportation system '
    'prototype operating at sub-second decision latency on commodity hardware.')
add_body(doc,
    'A primary finding is that the Random Forest ensemble is highly effective for traffic congestion '
    'classification when trained on feature vectors encoding both instantaneous measurements '
    '(density, speed, vehicle counts) and contextual temporal indicators (hour of day, peak-hour '
    'flag, weekend flag). The model\'s per-class probability outputs enable the dashboard to '
    'communicate prediction confidence to operators rather than presenting binary classifications.')
add_body(doc,
    'A second key finding concerns the practical superiority of the Webster formula over simple '
    'proportional allocation under imbalanced demand conditions. In Peak-Hour scenarios where one '
    'direction carried over 60% of total demand, Webster\'s method produced more precise allocations '
    'yielding higher efficiency scores and lower estimated average wait times.')

add_subsection_heading(doc, 'B. Limitations')
add_body(doc, 'The following limitations must be acknowledged before real-world deployment:')
for item in [
    'Synthetic data dependency: ML models are trained exclusively on synthetic data. Performance on real-world sensor data from live intersection cameras remains untested.',
    'Vehicle speed estimation: Speed is approximated as an inverse-density function rather than directly measured. Accurate speed requires optical flow analysis or LiDAR integration.',
    'Single-intersection scope: The optimisation module targets one isolated intersection. Real arterial networks require coordinated multi-intersection "green wave" algorithms such as SCATS or SCOOT.',
    'Infrastructure connectivity assumption: The platform assumes reliable HTTP connectivity. Real deployments require offline-first buffering and eventual-consistency synchronisation.',
    'No real-time traffic control integration: All signal outputs are computed recommendations. The system has no physical interface to real signal controllers.',
]:
    add_numbered(doc, item)

add_subsection_heading(doc, 'C. Comparison with Related Work')
add_body(doc,
    'The congestion classification accuracy of 99.98% on the synthetic corpus surpasses the 94–97% '
    'range reported for comparable Random Forest implementations on real-world data [12], primarily '
    'attributable to the clean nature of the synthetic evaluation data. The signal optimisation '
    'efficiency scores (71–84%) are consistent with Webster formula benchmarks in traffic engineering '
    'literature [15]. The sub-150-millisecond API latency profile compares favourably against the '
    '300–800 millisecond response times of deep reinforcement learning signal controllers in '
    'simulated environments [14].')

# ── VIII. CONCLUSION ──────────────────────────────────────────────────────────

add_section_heading(doc, 'VIII. Conclusion')

add_body(doc,
    'This paper has presented the design, implementation, and experimental evaluation of an '
    'AI-Powered Urban Traffic Management and Mobility Optimization System — a comprehensive '
    'web-based platform that unifies computer vision vehicle detection, Random Forest ensemble '
    'machine learning, Webster\'s signal timing optimisation, and a live-updating operational '
    'dashboard into a single coherent software architecture.')

add_body(doc,
    'The system achieves a congestion classification accuracy of 99.98% and a weighted F1 score '
    'of 0.9998 on a 34,562-record synthetic test partition, with 15-minute traffic volume prediction '
    'MAE of 11.6 vehicles and sub-150-millisecond API response latency across all functional '
    'endpoints. The animated 4-way intersection signal simulation, five-scenario demo mode with '
    'configurable auto-refresh, and fully paginated and filterable reports interface collectively '
    'demonstrate the viability of the proposed architecture as an operational prototype for '
    'academic presentation and further research.')

add_body(doc,
    'Future development will focus on three primary directions: (1) integration with real-world '
    'CCTV traffic camera feeds and inductive loop detector APIs to replace the synthetic data '
    'pipeline; (2) replacement of the single-intersection Webster optimisation with a network-level '
    'coordinated signal control algorithm for green-wave progression across arterial corridors; and '
    '(3) deployment on an edge computing node co-located with intersection infrastructure to '
    'eliminate network latency and enable offline-capable operation during cellular blackout events.')

# ── REFERENCES ────────────────────────────────────────────────────────────────

add_horizontal_rule(doc)
add_section_heading(doc, 'References')

refs = [
    '[1]  S. Aftabuzzaman, G. Currie, and M. Sarvi, "Evaluating the congestion relief impacts of public transport in monetary terms," Journal of Public Transportation, vol. 13, no. 1, pp. 1–24, 2010.',
    '[2]  TomTom International BV, "TomTom Traffic Index 2023," TomTom, Amsterdam, Netherlands, Technical Report, 2023.',
    '[3]  TERI, "Economic Cost of Traffic Congestion in Indian Cities," New Delhi, India, Policy Brief, 2022.',
    '[4]  H. Rakha and W. Zhang, "Estimating traffic stream space-mean speed and reliability from dual and single loop detectors," Transportation Research Record, vol. 1925, pp. 38–47, 2005.',
    '[5]  J. Guerrero-Ibanez, S. Zeadally, and J. Contreras-Castillo, "Sensor technologies for intelligent transportation systems," Sensors, vol. 18, no. 4, p. 1212, 2018.',
    '[6]  C. Chen et al., "Freeway performance measurement system: mining loop detector data," Transportation Research Record, vol. 1748, pp. 96–102, 2001.',
    '[7]  V. Kastrinaki, M. Zervakis, and K. Kalaitzakis, "A survey of video processing techniques for traffic applications," Image and Vision Computing, vol. 21, no. 4, pp. 359–381, 2003.',
    '[8]  J. Redmon, S. Divvala, R. Girshick, and A. Farhadi, "You only look once: unified, real-time object detection," in Proc. IEEE CVPR, pp. 779–788, 2016.',
    '[9]  G. Jocher, A. Chaurasia, and J. Qiu, "Ultralytics YOLOv8," Ultralytics, software, version 8.0, 2023. [Online]. Available: https://ultralytics.com',
    '[10] B. M. Williams and L. A. Hoel, "Modeling and forecasting vehicular traffic flow as a seasonal ARIMA process," Journal of Transportation Engineering, vol. 129, no. 6, pp. 664–672, 2003.',
    '[11] L. Breiman, "Random forests," Machine Learning, vol. 45, no. 1, pp. 5–32, 2001.',
    '[12] Y. Lv, Y. Duan, W. Kang, Z. Li, and F.-Y. Wang, "Traffic flow prediction with big data: a deep learning approach," IEEE Transactions on Intelligent Transportation Systems, vol. 16, no. 2, pp. 865–873, 2015.',
    '[13] F. V. Webster, "Traffic signal settings," Road Research Technical Paper No. 39, HMSO, London, UK, 1958.',
    '[14] H. Wei, G. Zheng, H. Yao, and Z. Li, "IntelliLight: a reinforcement learning approach for intelligent traffic light control," in Proc. ACM KDD, pp. 2496–2505, 2018.',
    '[15] Transportation Research Board, Highway Capacity Manual, 6th ed., National Academies of Sciences, Engineering, and Medicine, Washington, DC, USA, 2016.',
]

for ref in refs:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    para_spacing(p, before=0, after=3, line=12)
    p.paragraph_format.left_indent  = Inches(0.3)
    p.paragraph_format.first_line_indent = Inches(-0.3)
    r = p.add_run(ref); set_font(r, size=9)

# ── Save ──────────────────────────────────────────────────────────────────────

out = r'c:\Users\REKHA.R\OneDrive\Documents\MINIPRO\research_paper.docx'
doc.save(out)
print(f'Saved → {out}')
print(f'Size  → {os.path.getsize(out)/1024:.1f} KB')
