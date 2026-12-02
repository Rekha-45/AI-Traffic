/* ═══════════════════════════════════════════════════════════
   AI Traffic Management System — Shared JS (main.js)
   Handles: sidebar, live clock, system status, toast,
            chart registry, shared API helpers
   ═══════════════════════════════════════════════════════════ */

'use strict';

// ─── Sidebar Toggle ────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
  const toggleBtn = document.getElementById('sidebarToggle');
  const sidebar   = document.getElementById('sidebar');
  if (toggleBtn && sidebar) {
    toggleBtn.addEventListener('click', () => sidebar.classList.toggle('collapsed'));
  }

  updateClock();
  setInterval(updateClock, 1000);

  // System status badge — poll /api/health every 15 s
  pollHealth();
  setInterval(pollHealth, 15000);
});

// ─── Live Clock ────────────────────────────────────────────
function updateClock() {
  const el = document.getElementById('currentTime');
  if (el) el.textContent = new Date().toLocaleTimeString('en-GB', { hour12: false });
}

// ─── System Health Badge ───────────────────────────────────
async function pollHealth() {
  const badge = document.getElementById('systemStatus');
  if (!badge) return;
  try {
    const d = await apiGet('/api/health');
    if (!d.db_online) {
      setBadge(badge, 'danger', 'DB Offline');
    } else if (d.stale) {
      setBadge(badge, 'warning', 'Data Stale');
    } else if (!d.models_ready) {
      setBadge(badge, 'warning', 'No ML Models');
    } else {
      setBadge(badge, 'success', 'System Online');
    }
  } catch {
    setBadge(badge, 'danger', 'Unreachable');
  }
}
function setBadge(el, type, text) {
  el.className = `badge bg-${type}`;
  el.innerHTML = `<i class="bi bi-circle-fill me-1" style="font-size:.5rem;"></i>${text}`;
}

// ─── Toast helper ──────────────────────────────────────────
function showToast(message, type = 'info') {
  const container = document.getElementById('toastContainer') || _createToastContainer();
  const id  = 'toast_' + Date.now();
  const html = `
    <div id="${id}" class="toast align-items-center text-bg-${type} border-0" role="alert">
      <div class="d-flex">
        <div class="toast-body">${message}</div>
        <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button>
      </div>
    </div>`;
  container.insertAdjacentHTML('beforeend', html);
  const toastEl = document.getElementById(id);
  new bootstrap.Toast(toastEl, { delay: 4000 }).show();
  toastEl.addEventListener('hidden.bs.toast', () => toastEl.remove());
}
function _createToastContainer() {
  const div = document.createElement('div');
  div.id = 'toastContainer';
  div.className = 'toast-container position-fixed bottom-0 end-0 p-3';
  div.style.zIndex = '9999';
  document.body.appendChild(div);
  return div;
}

// ─── API helpers ───────────────────────────────────────────
async function apiGet(url) {
  const res = await fetch(url);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}
async function apiPost(url, data) {
  const res = await fetch(url, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}

// ─── Congestion colour helper ──────────────────────────────
function congestionColor(level) {
  return { Low:'#28a745', Moderate:'#ffc107', High:'#fd7e14', Severe:'#dc3545' }[level] || '#6c757d';
}

// ─── Chart registry — destroy & recreate cleanly ──────────
const _charts = {};
function getOrCreateChart(canvasId, config) {
  if (_charts[canvasId]) { _charts[canvasId].destroy(); delete _charts[canvasId]; }
  const ctx = document.getElementById(canvasId);
  if (!ctx) return null;
  _charts[canvasId] = new Chart(ctx, config);
  return _charts[canvasId];
}

// Update an existing chart's dataset data without full re-create
function updateChartData(canvasId, labelsOrNull, datasets) {
  const ch = _charts[canvasId];
  if (!ch) return;
  if (labelsOrNull) ch.data.labels = labelsOrNull;
  datasets.forEach((d, i) => {
    if (ch.data.datasets[i]) ch.data.datasets[i].data = d;
  });
  ch.update('active');
}

// ─── Smooth number counter ─────────────────────────────────
function animateNumber(el, to, suffix = '') {
  if (!el) return;
  const from = parseFloat(el.dataset.val || el.textContent) || 0;
  const dur  = 600, fps = 30, steps = fps * dur / 1000;
  const inc  = (to - from) / steps;
  let cur    = from, count = 0;
  const tick = setInterval(() => {
    cur += inc; count++;
    el.textContent = (Number.isInteger(to) ? Math.round(cur) : cur.toFixed(1)) + suffix;
    if (count >= steps) { clearInterval(tick); el.textContent = to + suffix; el.dataset.val = to; }
  }, dur / steps);
}

// ─── Generic table renderer ────────────────────────────────
function renderTableBody(tbodyId, rows, colFns) {
  const tb = document.getElementById(tbodyId);
  if (!tb) return;
  if (!rows || !rows.length) {
    tb.innerHTML = `<tr><td colspan="${colFns.length}" class="text-center text-muted py-3">No data</td></tr>`;
    return;
  }
  tb.innerHTML = rows.map(r => `<tr>${colFns.map(fn => `<td>${fn(r)}</td>`).join('')}</tr>`).join('');
}

// ─── Congestion badge HTML helper ─────────────────────────
function congBadge(level) {
  const c = congestionColor(level);
  return `<span class="badge rounded-pill" style="background:${c}">${level || '—'}</span>`;
}
