/* ═══════════════════════════════════════════════════════════
   Traffic Prediction page — fully dynamic
   - Live data auto-fills form from /api/traffic/current
   - Predict button + auto-run on load
   - Model metrics refresh without page reload
   - Prediction history table live-updated
   - Scenario presets + density slider
   ═══════════════════════════════════════════════════════════ */
'use strict';

const SCENARIOS = {
  low:      { total:28,  cars:18, buses:3,  trucks:2,  motos:5,  speed:55, density:0.23, weather:'Clear',  weekend:false },
  moderate: { total:72,  cars:45, buses:8,  trucks:6,  motos:13, speed:38, density:0.60, weather:'Cloudy', weekend:false },
  high:     { total:118, cars:72, buses:14, trucks:11, motos:21, speed:21, density:0.78, weather:'Clear',  weekend:false },
  severe:   { total:168, cars:102,buses:20, trucks:17, motos:29, speed:8,  density:0.95, weather:'Rain',   weekend:false },
  peak:     { total:185, cars:110,buses:22, trucks:18, motos:35, speed:11, density:0.97, weather:'Clear',  weekend:false },
};

document.addEventListener('DOMContentLoaded', () => {
  // Density slider live label
  const sl = document.getElementById('inp-density');
  sl.addEventListener('input', () => document.getElementById('densityVal').textContent = sl.value);

  // Scenario preset buttons
  document.querySelectorAll('.load-scenario').forEach(btn =>
    btn.addEventListener('click', () => applyScenario(btn.dataset.scenario)));

  // "Use Live Data" button
  document.getElementById('useLiveBtn').addEventListener('click', fillFromLive);

  // Refresh metrics button
  document.getElementById('refreshMetricsBtn').addEventListener('click', loadMetrics);

  // Form submit
  document.getElementById('predForm').addEventListener('submit', async e => {
    e.preventDefault();
    await runPrediction();
  });

  // Auto-run on load with defaults
  runPrediction();

  // Load prediction history
  loadPredHistory();

  // Auto-refresh prediction every 20 s using live data
  setInterval(async () => {
    await fillFromLive(true);   // silent fill
    await runPrediction(true);  // silent run
  }, 20000);
});

/* ── Fill form from live traffic data ─────────────────────── */
async function fillFromLive(silent = false) {
  try {
    const res = await apiGet('/api/traffic/current');
    if (res.status !== 'ok' || !res.data) return;
    const d = res.data;
    document.getElementById('inp-total').value   = d.total_vehicles || 50;
    document.getElementById('inp-cars').value    = d.cars || 30;
    document.getElementById('inp-buses').value   = d.buses || 6;
    document.getElementById('inp-trucks').value  = d.trucks || 5;
    document.getElementById('inp-motos').value   = d.motorcycles || 9;
    document.getElementById('inp-speed').value   = d.avg_speed || 40;
    const sl = document.getElementById('inp-density');
    sl.value = d.density || 0.5;
    document.getElementById('densityVal').textContent = sl.value;
    document.getElementById('inp-weather').value = d.weather || 'Clear';
    document.getElementById('inp-weekend').checked = !!d.is_weekend;
    if (!silent) showToast('Form filled from latest live data', 'info');
  } catch (e) { if (!silent) showToast('Could not fetch live data', 'warning'); }
}

/* ── Apply scenario preset ────────────────────────────────── */
function applyScenario(key) {
  const s = SCENARIOS[key]; if (!s) return;
  document.getElementById('inp-total').value   = s.total;
  document.getElementById('inp-cars').value    = s.cars;
  document.getElementById('inp-buses').value   = s.buses;
  document.getElementById('inp-trucks').value  = s.trucks;
  document.getElementById('inp-motos').value   = s.motos;
  document.getElementById('inp-speed').value   = s.speed;
  const sl = document.getElementById('inp-density');
  sl.value = s.density;
  document.getElementById('densityVal').textContent = s.density;
  document.getElementById('inp-weather').value  = s.weather;
  document.getElementById('inp-weekend').checked = s.weekend;
}

/* ── Build payload from form ──────────────────────────────── */
function buildPayload() {
  return {
    total_vehicles: +document.getElementById('inp-total').value,
    cars:           +document.getElementById('inp-cars').value,
    buses:          +document.getElementById('inp-buses').value,
    trucks:         +document.getElementById('inp-trucks').value,
    motorcycles:    +document.getElementById('inp-motos').value,
    avg_speed:      +document.getElementById('inp-speed').value,
    density:        +document.getElementById('inp-density').value,
    weather:         document.getElementById('inp-weather').value,
    is_weekend:      document.getElementById('inp-weekend').checked ? 1 : 0,
    timestamp:       new Date().toISOString(),
  };
}

/* ── Run prediction ───────────────────────────────────────── */
async function runPrediction(silent = false) {
  const btn = document.getElementById('predictBtn');
  if (btn) { btn.disabled = true; btn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>Predicting…'; }
  try {
    const payload = buildPayload();
    const [congRes, volRes] = await Promise.all([
      apiPost('/api/prediction/congestion', payload),
      apiPost('/api/prediction/volume', payload),
    ]);
    if (congRes.status === 'ok') renderCongestion(congRes.data);
    if (volRes.status  === 'ok') renderVolume(volRes.data);
    if (!silent) { showToast('Prediction updated', 'success'); loadPredHistory(); }
  } catch (e) { if (!silent) showToast('Prediction failed: ' + e.message, 'danger'); }
  finally {
    if (btn) { btn.disabled = false; btn.innerHTML = '<i class="bi bi-lightning-fill me-2"></i>Predict'; }
  }
}

/* ── Render congestion result ─────────────────────────────── */
function renderCongestion(data) {
  const level  = data.congestion_level || '—';
  const color  = data.color || congestionColor(level);
  const badge  = document.getElementById('congLevel');
  badge.textContent   = level;
  badge.style.background = color;

  document.getElementById('congConf').textContent   = ((data.confidence||0)*100).toFixed(0)+'%';
  document.getElementById('congMethod').textContent = data.method||'—';

  // Confidence progress bar
  const confBar = document.getElementById('congConfBar');
  if (confBar) { confBar.style.width = ((data.confidence||0)*100).toFixed(0)+'%'; confBar.style.background = color; }

  // Probability bar chart
  const probs  = data.probabilities || {};
  const labels = Object.keys(probs);
  const values = labels.map(l => +(probs[l]*100).toFixed(1));
  const colors = labels.map(l => congestionColor(l));
  getOrCreateChart('probaChart', {
    type:'bar',
    data:{ labels, datasets:[{ label:'Probability %', data:values,
      backgroundColor:colors.map(c=>c+'cc'), borderColor:colors, borderWidth:1, borderRadius:6 }]},
    options:{
      indexAxis:'y', animation:{duration:300},
      plugins:{legend:{display:false}},
      scales:{x:{beginAtZero:true, max:100}}
    }
  });
}

/* ── Render volume forecast ───────────────────────────────── */
function renderVolume(data) {
  animateNumber(document.getElementById('fc15'), data.predicted_15min||0);
  animateNumber(document.getElementById('fc30'), data.predicted_30min||0);

  const b15 = document.getElementById('fc15Level');
  b15.textContent = data.congestion_15min||'—'; b15.style.background = data.color_15min||'#6c757d'; b15.style.color='#fff';

  const b30 = document.getElementById('fc30Level');
  b30.textContent = data.congestion_30min||'—'; b30.style.background = data.color_30min||'#6c757d'; b30.style.color='#fff';

  getOrCreateChart('forecastBar', {
    type:'bar',
    data:{
      labels:['Current','15 min','30 min'],
      datasets:[{ data:[data.current_vehicles||0, data.predicted_15min||0, data.predicted_30min||0],
        backgroundColor:['#4e73df', data.color_15min||'#ffc107', data.color_30min||'#e74a3b'],
        borderRadius:6 }]
    },
    options:{ animation:{duration:300}, plugins:{legend:{display:false}}, scales:{y:{beginAtZero:true}} }
  });
}

/* ── Model metrics refresh ────────────────────────────────── */
async function loadMetrics() {
  const btn = document.getElementById('refreshMetricsBtn');
  if (btn) btn.disabled = true;
  try {
    const res = await apiGet('/api/prediction/metrics');
    if (res.status !== 'ok') return;
    const m = res.data;
    if (!m || !Object.keys(m).length) return;

    document.getElementById('m-acc').textContent  = ((m.accuracy||0)*100).toFixed(2)+'%';
    document.getElementById('m-prec').textContent = ((m.precision||0)*100).toFixed(2)+'%';
    document.getElementById('m-rec').textContent  = ((m.recall||0)*100).toFixed(2)+'%';
    document.getElementById('m-f1').textContent   = ((m.f1_score||0)*100).toFixed(2)+'%';
    document.getElementById('m-trained').textContent = 'Trained: '+(m.trained_at||'').slice(0,19)+' | Samples: '+m.n_samples;
    showToast('Metrics refreshed', 'success');
  } catch (e) { showToast('Metrics refresh failed', 'warning'); }
  finally { if (btn) btn.disabled = false; }
}

/* ── Prediction history table ─────────────────────────────── */
async function loadPredHistory() {
  try {
    const res = await apiGet('/api/traffic/history?limit=10');
    if (res.status !== 'ok') return;
    renderTableBody('predHistoryTbody', res.data, [
      r => `<small>${(r.timestamp||'').slice(0,16)}</small>`,
      r => r.total_vehicles||0,
      r => `${r.avg_speed||0} km/h`,
      r => congBadge(r.congestion_level),
      r => r.weather||'—',
    ]);
  } catch (e) { console.warn('History load failed', e); }
}
