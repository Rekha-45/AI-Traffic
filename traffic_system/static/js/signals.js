/* ═══════════════════════════════════════════════════════════
   Signal Optimization page — fully dynamic
   - Optimize form → live results without reload
   - History table live-refreshes after each optimization
   - Signal simulation with speed control (1x / 2x / 5x)
   - "Use Live Traffic" fills demand inputs from API
   - All four signal lights animated
   ═══════════════════════════════════════════════════════════ */
'use strict';

let currentPhases  = [];
let simTimer       = null;
let simInterval    = null;
let simPhaseIdx    = 0;
let simCountdown   = 0;
let simSpeed       = 1;          // 1x, 2x, 5x
let greenTimeChart = null;

document.addEventListener('DOMContentLoaded', () => {
  // Form submit
  document.getElementById('signalForm').addEventListener('submit', async e => {
    e.preventDefault();
    await runOptimization();
  });

  // Demo scenario buttons
  document.querySelectorAll('.demo-signal-btn').forEach(btn =>
    btn.addEventListener('click', async () => {
      try {
        const res = await apiGet(`/api/signals/demo?scenario=${btn.dataset.scenario}`);
        if (res.status === 'ok') {
          renderResults(res.data);
          fillInputsFromDemand(res.data.demand||{});
          showToast(`Demo: ${btn.dataset.scenario} loaded`, 'info');
        }
      } catch (e) { showToast('Demo failed: '+e.message, 'danger'); }
    }));

  // Use live traffic data button
  document.getElementById('useLiveTrafficBtn').addEventListener('click', fillFromLive);

  // Simulation controls
  document.getElementById('startSimBtn').addEventListener('click', startSimulation);
  document.getElementById('stopSimBtn').addEventListener('click', stopSimulation);

  // Speed selector
  document.querySelectorAll('.sim-speed-btn').forEach(btn =>
    btn.addEventListener('click', () => {
      simSpeed = +btn.dataset.speed;
      document.querySelectorAll('.sim-speed-btn').forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
    }));

  loadHistory();
  setAllRed();
});

/* ── Run optimization ─────────────────────────────────────── */
async function runOptimization() {
  const optBtn = document.getElementById('optBtn');
  optBtn.disabled = true;
  optBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>Optimizing…';
  try {
    const payload = {
      north: +document.getElementById('dir-north').value,
      south: +document.getElementById('dir-south').value,
      east:  +document.getElementById('dir-east').value,
      west:  +document.getElementById('dir-west').value,
      method: document.getElementById('optMethod').value,
      cycle:  +document.getElementById('cycleTime').value,
    };
    const res = await apiPost('/api/signals/optimize', payload);
    if (res.status === 'ok') {
      renderResults(res.data);
      showToast('Signals optimised!', 'success');
      await loadHistory();
    }
  } catch (e) { showToast('Optimization failed: '+e.message, 'danger'); }
  finally { optBtn.disabled=false; optBtn.innerHTML='<i class="bi bi-calculator me-2"></i>Optimize Signals'; }
}

/* ── Fill inputs from live traffic ───────────────────────── */
async function fillFromLive() {
  try {
    const res = await apiGet('/api/traffic/current');
    if (res.status!=='ok'||!res.data) return;
    const d = res.data;
    const total = d.total_vehicles||80;
    // Distribute total across 4 directions with some variation
    const spread = () => Math.max(5, Math.round(total * (0.20 + Math.random()*0.10)));
    document.getElementById('dir-north').value = spread();
    document.getElementById('dir-south').value = spread();
    document.getElementById('dir-east').value  = spread();
    document.getElementById('dir-west').value  = spread();
    showToast('Demand filled from live traffic data', 'info');
  } catch { showToast('Could not fetch live data','warning'); }
}

/* ── Fill demand inputs from object ──────────────────────── */
function fillInputsFromDemand(demand) {
  ['north','south','east','west'].forEach(dir => {
    const el = document.getElementById(`dir-${dir}`);
    if (el && demand[dir]!==undefined) el.value = demand[dir];
  });
}

/* ── Render optimization results ─────────────────────────── */
function renderResults(data) {
  const card = document.getElementById('optResultCard');
  card.style.display = '';
  card.style.removeProperty('display');

  document.getElementById('res-cycle').textContent      = (data.cycle_time||'—')+'s';
  document.getElementById('res-efficiency').textContent = (data.efficiency_score||'—')+'%';
  document.getElementById('res-wait').textContent       = (data.avg_wait_seconds||'—')+'s';
  document.getElementById('res-recommendation').textContent = data.recommendation||'';

  const gt     = data.green_times||{};
  const demand = data.demand||{};
  const colors = { north:'#4e73df', south:'#1cc88a', east:'#f6c23e', west:'#e74a3b' };

  // Update per-direction time labels on the signal boxes
  ['north','south','east','west'].forEach(dir => {
    const el = document.getElementById(`${dir}-time`);
    if (el) el.textContent = (gt[dir]||'—')+'s';
  });

  // Green time progress bars
  const barsDiv = document.getElementById('greenTimeBars');
  barsDiv.innerHTML = '';
  ['north','south','east','west'].forEach(dir => {
    const g = gt[dir]||0, d2 = demand[dir]||0;
    barsDiv.innerHTML += `
      <div class="col-6 col-md-3">
        <div class="text-center mb-1 fw-semibold text-capitalize">${dir}</div>
        <div class="progress mb-1" style="height:22px;">
          <div class="progress-bar" style="width:${(g/90*100).toFixed(0)}%;background:${colors[dir]}">
            ${g}s
          </div>
        </div>
        <small class="text-muted">${d2} vehicles</small>
      </div>`;
  });

  // Green time chart
  getOrCreateChart('greenTimeChart', {
    type:'bar',
    data:{
      labels:['North','South','East','West'],
      datasets:[
        { label:'Green Time (s)', data:['north','south','east','west'].map(d=>gt[d]||0),
          backgroundColor:Object.values(colors).map(c=>c+'cc'), borderRadius:6, borderWidth:1,
          borderColor:Object.values(colors) },
        { label:'Demand (vehicles)', data:['north','south','east','west'].map(d=>demand[d]||0),
          backgroundColor:'rgba(0,0,0,0.1)', borderRadius:6 },
      ]
    },
    options:{
      responsive:true, animation:{duration:400},
      plugins:{legend:{position:'bottom'}},
      scales:{y:{beginAtZero:true}}
    }
  });

  // Save phases for simulation
  currentPhases = data.phases || buildPhasesFromGreen(gt);
  document.getElementById('startSimBtn').disabled = false;
}

/* ── History table ────────────────────────────────────────── */
async function loadHistory() {
  try {
    const res = await apiGet('/api/signals/history');
    if (res.status!=='ok') return;
    renderTableBody('signalHistoryTbody', res.data, [
      r => `<small>${(r.timestamp||'').slice(0,16)}</small>`,
      r => `<span class="badge bg-success">${r.north_green||0}s</span>`,
      r => `<span class="badge bg-success">${r.south_green||0}s</span>`,
      r => `<span class="badge bg-success">${r.east_green||0}s</span>`,
      r => `<span class="badge bg-success">${r.west_green||0}s</span>`,
      r => `${r.total_cycle||0}s`,
      r => `<small>${r.optimization_method||'—'}</small>`,
    ]);
  } catch (e) { console.warn('History load failed', e); }
}

/* ── 4-Way Simulation ─────────────────────────────────────── */
function startSimulation() {
  if (!currentPhases.length) return;
  stopSimulation();
  simPhaseIdx = 0;
  document.getElementById('startSimBtn').disabled = true;
  document.getElementById('stopSimBtn').disabled  = false;
  document.getElementById('simStatus').textContent = 'Running';
  document.getElementById('simStatus').className  = 'badge bg-success ms-2';
  runPhase();
}

function stopSimulation() {
  clearTimeout(simTimer); clearInterval(simInterval);
  simTimer = simInterval = null;
  setAllRed();
  document.getElementById('startSimBtn').disabled = !currentPhases.length;
  document.getElementById('stopSimBtn').disabled  = true;
  document.getElementById('simStatus').textContent = 'Idle';
  document.getElementById('simStatus').className  = 'badge bg-secondary ms-2';
  document.getElementById('countdown').textContent    = '--';
  document.getElementById('currentPhase').textContent = '—';
}

function runPhase() {
  if (!currentPhases.length) return;
  const phase  = currentPhases[simPhaseIdx % currentPhases.length];
  const dir    = phase.direction;
  const green  = Math.round((phase.green_duration||30) / simSpeed);
  const amber  = Math.max(1, Math.round((phase.amber_duration||3) / simSpeed));

  setAllRed();
  setSignal(dir, 'green');
  document.getElementById('currentPhase').textContent = `${dir.toUpperCase()} GREEN`;

  simCountdown = green;
  document.getElementById('countdown').textContent = simCountdown+'s';
  clearInterval(simInterval);
  simInterval = setInterval(() => {
    simCountdown--;
    document.getElementById('countdown').textContent = simCountdown+'s';
    if (simCountdown <= 0) clearInterval(simInterval);
  }, 1000);

  simTimer = setTimeout(() => {
    setSignal(dir, 'amber');
    document.getElementById('currentPhase').textContent = `${dir.toUpperCase()} AMBER`;
    simCountdown = amber;
    simInterval = setInterval(() => {
      simCountdown--;
      document.getElementById('countdown').textContent = simCountdown+'s';
      if (simCountdown <= 0) clearInterval(simInterval);
    }, 1000);
    simTimer = setTimeout(() => { simPhaseIdx++; runPhase(); }, amber * 1000);
  }, green * 1000);
}

function setAllRed() {
  ['north','south','east','west'].forEach(d => setSignal(d, 'red'));
}
function setSignal(dir, state) {
  ['red','amber','green'].forEach(s => {
    const el = document.getElementById(`sl-${dir}-${s}`);
    if (el) el.classList.toggle('active', s===state);
  });
}

function buildPhasesFromGreen(gt) {
  let offset = 0;
  return ['north','south','east','west'].map(dir => {
    const g = gt[dir]||30;
    const p = { direction:dir, green_start:offset, green_duration:g, amber_duration:3 };
    offset += g + 4; return p;
  });
}
