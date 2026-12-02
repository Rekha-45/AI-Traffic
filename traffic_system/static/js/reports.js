/* ═══════════════════════════════════════════════════════════
   Reports page — fully dynamic
   - Charts refresh via /api/reports/charts
   - Table paginates/filters via /api/reports/table
   - Location + congestion level filters
   - KPI cards animate on refresh
   ═══════════════════════════════════════════════════════════ */
'use strict';

let currentOffset = 0;
const PAGE_SIZE   = 50;
let currentLocation = '';
let currentLevel    = '';

document.addEventListener('DOMContentLoaded', () => {
  // Load filters first, then data
  loadLocations();
  loadCharts();
  loadTable(0);

  document.getElementById('refreshChartsBtn').addEventListener('click', loadCharts);

  document.getElementById('locationFilter').addEventListener('change', function() {
    currentLocation = this.value; currentOffset = 0; loadTable(0); loadCharts();
  });
  document.getElementById('levelFilter').addEventListener('change', function() {
    currentLevel = this.value; currentOffset = 0; loadTable(0);
  });
  document.getElementById('tableSearch').addEventListener('input', function() {
    currentOffset = 0; loadTable(0);
  });

  document.getElementById('prevPageBtn').addEventListener('click', () => {
    if (currentOffset > 0) { currentOffset = Math.max(0, currentOffset - PAGE_SIZE); loadTable(currentOffset); }
  });
  document.getElementById('nextPageBtn').addEventListener('click', () => {
    currentOffset += PAGE_SIZE; loadTable(currentOffset);
  });

  // Auto-refresh every 60 s
  setInterval(loadCharts, 60000);
});

/* ── Load filter dropdowns ────────────────────────────────── */
async function loadLocations() {
  try {
    const res = await apiGet('/api/locations');
    if (res.status!=='ok') return;
    const sel = document.getElementById('locationFilter');
    res.data.forEach(loc => {
      const opt = document.createElement('option');
      opt.value = loc; opt.textContent = loc;
      sel.appendChild(opt);
    });
  } catch {}
}

/* ── Refresh charts and KPIs ──────────────────────────────── */
async function loadCharts() {
  const btn = document.getElementById('refreshChartsBtn');
  if (btn) { btn.disabled=true; btn.innerHTML='<span class="spinner-border spinner-border-sm me-1"></span>Refreshing…'; }
  try {
    const url = '/api/reports/charts' + (currentLocation ? `?location=${encodeURIComponent(currentLocation)}` : '');
    const res = await apiGet(url);
    if (res.status!=='ok') return;
    const { stats, hourly, vehicle_composition: vc } = res;

    // KPI cards
    animateNumber(document.getElementById('r-records'), stats.total_records||0);
    animateNumber(document.getElementById('r-avg'),     stats.avg_vehicles||0);
    animateNumber(document.getElementById('r-speed'),   stats.avg_speed||0);
    animateNumber(document.getElementById('r-max'),     stats.max_vehicles||0);

    const labels = hourly.map(r => `${String(r.hour||'00').padStart(2,'0')}:00`);
    const vData  = hourly.map(r => +(r.avg_v||0).toFixed(1));
    const sData  = hourly.map(r => +(r.avg_s||0).toFixed(1));

    // Hourly volume bar
    getOrCreateChart('hourlyReportChart', {
      type:'bar',
      data:{ labels, datasets:[{ label:'Avg Vehicles', data:vData, backgroundColor:'rgba(78,115,223,0.7)', borderRadius:4 }]},
      options:{ responsive:true, animation:{duration:400}, plugins:{legend:{display:false}}, scales:{y:{beginAtZero:true}} }
    });

    // Vehicle composition doughnut
    getOrCreateChart('compositionChart', {
      type:'doughnut',
      data:{ labels:vc.labels||[], datasets:[{ data:vc.values||[], backgroundColor:vc.colors||[], borderWidth:2 }]},
      options:{ animation:{duration:400}, plugins:{legend:{position:'bottom',labels:{boxWidth:14}}}, cutout:'55%' }
    });

    // Speed line
    getOrCreateChart('speedReportChart', {
      type:'line',
      data:{ labels, datasets:[{ label:'Avg Speed (km/h)', data:sData, borderColor:'#36b9cc', backgroundColor:'rgba(54,185,204,0.12)', tension:0.4, fill:true }]},
      options:{ responsive:true, animation:{duration:400}, plugins:{legend:{display:false}}, scales:{y:{beginAtZero:true}} }
    });

    // Congestion pie
    const cd = stats.congestion_distribution||{};
    const cLabels = Object.keys(cd);
    const cColors = {Low:'#28a745',Moderate:'#ffc107',High:'#fd7e14',Severe:'#dc3545'};
    getOrCreateChart('congReportChart', {
      type:'pie',
      data:{ labels:cLabels, datasets:[{ data:cLabels.map(l=>cd[l]), backgroundColor:cLabels.map(l=>cColors[l]||'#aaa'), borderWidth:2 }]},
      options:{ animation:{duration:400}, plugins:{legend:{position:'bottom',labels:{boxWidth:14}}} }
    });

    // Location bar
    const byLoc = stats.by_location||[];
    if (byLoc.length) {
      getOrCreateChart('locationChart', {
        type:'bar',
        data:{ labels:byLoc.map(r=>r.location), datasets:[{ label:'Avg Vehicles', data:byLoc.map(r=>+(r.avg_v||0).toFixed(1)), backgroundColor:'rgba(246,194,62,0.8)', borderRadius:4 }]},
        options:{ responsive:true, indexAxis:'y', animation:{duration:400}, plugins:{legend:{display:false}} }
      });
    }

    document.getElementById('chartsUpdatedAt').textContent = 'Updated '+new Date().toLocaleTimeString();
  } catch (e) { showToast('Chart refresh failed: '+e.message,'warning'); }
  finally {
    if (btn) { btn.disabled=false; btn.innerHTML='<i class="bi bi-arrow-clockwise me-1"></i>Refresh Data'; }
  }
}

/* ── Paginated table ──────────────────────────────────────── */
async function loadTable(offset=0) {
  const search = document.getElementById('tableSearch')?.value?.toLowerCase()||'';
  let url = `/api/reports/table?limit=${PAGE_SIZE}&offset=${offset}`;
  if (currentLocation) url += `&location=${encodeURIComponent(currentLocation)}`;
  if (currentLevel)    url += `&level=${encodeURIComponent(currentLevel)}`;

  try {
    const res = await apiGet(url);
    if (res.status!=='ok') return;
    let rows = res.data;
    if (search) rows = rows.filter(r => JSON.stringify(r).toLowerCase().includes(search));

    renderTableBody('historyTbody', rows, [
      r => `<small>${(r.timestamp||'').slice(0,16)}</small>`,
      r => `<small>${r.location||'—'}</small>`,
      r => r.total_vehicles||0,
      r => r.cars||0,
      r => r.buses||0,
      r => r.trucks||0,
      r => r.motorcycles||0,
      r => r.avg_speed||0,
      r => (r.density||0).toFixed(2),
      r => congBadge(r.congestion_level),
      r => `<small>${r.weather||'—'}</small>`,
    ]);

    // Pagination info
    const from = offset+1, to = Math.min(offset+rows.length, res.total);
    const infoText = `Showing ${from}–${to} of ${res.total}`;
    const pi = document.getElementById('pageInfo'); if (pi) pi.textContent = infoText;
    const pi2 = document.getElementById('pageInfo2'); if (pi2) pi2.textContent = infoText;
    document.getElementById('prevPageBtn').disabled = offset === 0;
    document.getElementById('nextPageBtn').disabled = (offset + PAGE_SIZE) >= res.total;
  } catch (e) { console.warn('Table load failed', e); }
}
