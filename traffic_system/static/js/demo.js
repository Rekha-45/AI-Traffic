/* ═══════════════════════════════════════════════════════════
   Demo Mode page — fully dynamic
   - Scenario click → live data fetch
   - Auto-cycle mode: re-polls selected scenario every N seconds
   - All charts update in-place (no destroy/recreate flicker)
   - Live countdown timer for auto-cycle
   ═══════════════════════════════════════════════════════════ */
'use strict';

let currentScenario = null;
let autoCycleTimer  = null;
let autoCycleInterval = null;
let autoCycleCountdown = 0;

document.addEventListener('DOMContentLoaded', () => {
  document.querySelectorAll('.scenario-btn').forEach(btn =>
    btn.addEventListener('click', () => loadScenario(btn.dataset.scenario)));

  // Auto-cycle toggle
  document.getElementById('autoCycleToggle').addEventListener('change', toggleAutoCycle);

  // Auto-cycle interval selector
  document.getElementById('autoCycleInterval').addEventListener('change', () => {
    if (autoCycleTimer) { stopAutoCycle(); startAutoCycle(); }
  });

  // Manual refresh
  document.getElementById('demoRefreshBtn').addEventListener('click', () => {
    if (currentScenario) loadScenario(currentScenario, false);
  });
});

/* ── Load a scenario ──────────────────────────────────────── */
async function loadScenario(scenario, fromAuto = false) {
  currentScenario = scenario;
  if (!fromAuto) {
    document.querySelectorAll('.scenario-btn').forEach(b => b.classList.remove('active'));
    document.querySelector(`.scenario-btn[data-scenario="${scenario}"]`)?.classList.add('active');
  }

  // Show loading spinner on the refresh button
  const refreshBtn = document.getElementById('demoRefreshBtn');
  if (refreshBtn) { refreshBtn.disabled=true; refreshBtn.innerHTML='<span class="spinner-border spinner-border-sm"></span>'; }

  try {
    const res = await apiGet(`/api/demo/${scenario}`);
    if (res.status === 'ok') {
      renderDemo(res.data);
      if (!fromAuto) showToast(`Loaded ${scenario} scenario`, 'info');
    } else { showToast('Error: '+res.message, 'danger'); }
  } catch (e) { showToast('Demo failed: '+e.message, 'danger'); }
  finally {
    if (refreshBtn) { refreshBtn.disabled=false; refreshBtn.innerHTML='<i class="bi bi-arrow-clockwise"></i>'; }
  }
}

/* ── Auto-cycle ───────────────────────────────────────────── */
function toggleAutoCycle(e) {
  if (e.target.checked) startAutoCycle();
  else stopAutoCycle();
}

function startAutoCycle() {
  if (!currentScenario) {
    document.getElementById('autoCycleToggle').checked = false;
    showToast('Select a scenario first','warning'); return;
  }
  const secs = +document.getElementById('autoCycleInterval').value || 10;
  autoCycleCountdown = secs;
  updateCycleCountdown();
  autoCycleInterval = setInterval(() => {
    autoCycleCountdown--;
    updateCycleCountdown();
    if (autoCycleCountdown <= 0) {
      autoCycleCountdown = secs;
      loadScenario(currentScenario, true);
    }
  }, 1000);
}

function stopAutoCycle() {
  clearInterval(autoCycleInterval);
  autoCycleInterval = null;
  document.getElementById('autoCycleCountdown').textContent = '';
}

function updateCycleCountdown() {
  const el = document.getElementById('autoCycleCountdown');
  if (el) el.textContent = `Next refresh in ${autoCycleCountdown}s`;
}

/* ── Render all demo widgets ──────────────────────────────── */
function renderDemo(data) {
  document.getElementById('demoPlaceholder').style.display = 'none';
  document.getElementById('demoContent').classList.remove('d-none');

  const r    = data.reading    || {};
  const pred = data.prediction || {};
  const cong = data.congestion || {};
  const sig  = data.signals    || {};
  const hr   = data.hourly     || [];

  // Header
  document.getElementById('scenarioLabel').textContent = data.label || data.scenario || '—';
  document.getElementById('demoTs').textContent = 'Updated '+new Date().toLocaleTimeString();

  // KPIs with animation
  animateNumber(document.getElementById('d-vehicles'), r.total_vehicles||0);
  animateNumber(document.getElementById('d-speed'),    r.avg_speed||0);
  animateNumber(document.getElementById('d-density'),  +(r.density||0).toFixed(2), '');

  const levelEl = document.getElementById('d-level');
  const level = r.congestion_level || cong.congestion_level || '—';
  levelEl.textContent   = level;
  levelEl.style.color   = congestionColor(level);
  levelEl.style.fontWeight = 'bold';

  // Vehicle breakdown bar
  const total = r.total_vehicles||1;
  [ ['d-cars-bar','d-cars-val', r.cars||0,'#4e73df'],
    ['d-buses-bar','d-buses-val', r.buses||0,'#1cc88a'],
    ['d-trucks-bar','d-trucks-val', r.trucks||0,'#e74a3b'],
    ['d-motos-bar','d-motos-val', r.motorcycles||0,'#f6c23e'],
  ].forEach(([barId, valId, count, color]) => {
    const bar = document.getElementById(barId);
    const val = document.getElementById(valId);
    if (bar) { bar.style.width=(count/total*100).toFixed(0)+'%'; bar.style.background=color; }
    if (val) val.textContent = count;
  });

  // Forecast
  document.getElementById('d-fc15').textContent = pred.predicted_15min ?? '—';
  document.getElementById('d-fc30').textContent = pred.predicted_30min ?? '—';
  const b15 = document.getElementById('d-fc15badge');
  b15.textContent = pred.congestion_15min||'—'; b15.style.background = pred.color_15min||'#6c757d'; b15.style.color='#fff';
  const b30 = document.getElementById('d-fc30badge');
  b30.textContent = pred.congestion_30min||'—'; b30.style.background = pred.color_30min||'#6c757d'; b30.style.color='#fff';

  // Composition doughnut
  getOrCreateChart('demoCompChart', {
    type:'doughnut',
    data:{ labels:['Cars','Buses','Trucks','Motorcycles'],
      datasets:[{ data:[r.cars||0,r.buses||0,r.trucks||0,r.motorcycles||0],
        backgroundColor:['#4e73df','#1cc88a','#e74a3b','#f6c23e'], borderWidth:2 }]},
    options:{ animation:{duration:300}, plugins:{legend:{position:'bottom',labels:{boxWidth:12}}}, cutout:'55%' }
  });

  // Hourly dual-axis line chart
  getOrCreateChart('demoHourlyChart', {
    type:'line',
    data:{ labels:hr.map(h=>h.hour), datasets:[
      { label:'Vehicles', data:hr.map(h=>h.vehicles), borderColor:'#4e73df', backgroundColor:'rgba(78,115,223,0.12)', tension:0.4, fill:true, pointRadius:2 },
      { label:'Speed (km/h)', data:hr.map(h=>h.speed), borderColor:'#1cc88a', borderDash:[5,3], tension:0.4, fill:false, pointRadius:0, yAxisID:'y2' },
    ]},
    options:{
      responsive:true, animation:{duration:300},
      plugins:{legend:{position:'bottom',labels:{boxWidth:12}}},
      scales:{y:{beginAtZero:true,position:'left'}, y2:{beginAtZero:true,position:'right',grid:{drawOnChartArea:false}}}
    }
  });

  // Signal bars
  const gt = sig.green_times||{};
  const demand = sig.demand||{};
  const sigDiv = document.getElementById('demoSignalBars');
  sigDiv.innerHTML = '';
  const colors = {north:'#4e73df',south:'#1cc88a',east:'#f6c23e',west:'#e74a3b'};
  ['north','south','east','west'].forEach(dir => {
    const g = gt[dir]||'—', d2 = demand[dir]||0;
    sigDiv.innerHTML += `
      <div class="d-flex align-items-center gap-2 mb-1">
        <span style="width:54px;font-size:.8rem;" class="text-capitalize">${dir}</span>
        <div class="progress flex-grow-1" style="height:18px;">
          <div class="progress-bar" style="width:${(+(g||0)/90*100).toFixed(0)}%;background:${colors[dir]}">
            <small>${g}s</small>
          </div>
        </div>
        <small class="text-muted">${d2}v</small>
      </div>`;
  });
  document.getElementById('d-cycle').textContent = (sig.cycle_time||'—')+'s';
  document.getElementById('d-eff').textContent   = (sig.efficiency_score||'—')+'%';
  document.getElementById('d-wait').textContent  = (sig.avg_wait_seconds||'—')+'s';
  document.getElementById('d-recommendation').textContent = sig.recommendation||'';

  // Congestion probability doughnut
  const probs  = cong.probabilities||{};
  const pLabels = Object.keys(probs).length ? Object.keys(probs) : ['Low','Moderate','High','Severe'];
  const pData   = pLabels.map(l => probs[l] ? +(probs[l]*100).toFixed(1) : 25);
  getOrCreateChart('demoCongChart', {
    type:'doughnut',
    data:{ labels:pLabels, datasets:[{ data:pData,
      backgroundColor:pLabels.map(l=>congestionColor(l)), borderWidth:2 }]},
    options:{
      animation:{duration:300},
      plugins:{ legend:{position:'bottom',labels:{boxWidth:12}},
        tooltip:{callbacks:{label:ctx=>`${ctx.label}: ${ctx.parsed}%`}}},
      cutout:'55%'
    }
  });
}
