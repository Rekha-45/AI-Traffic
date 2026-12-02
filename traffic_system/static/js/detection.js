/* ═══════════════════════════════════════════════════════════
   Vehicle Detection page — fully dynamic
   - Upload + YOLO detection
   - Demo scenario buttons with live results
   - History table auto-refreshes after each analysis
   - Frame chart + composition doughnut update in-place
   ═══════════════════════════════════════════════════════════ */
'use strict';

document.addEventListener('DOMContentLoaded', () => {
  setupDropZone();
  setupDemoBtns();
  loadHistory();          // initial history load
});

/* ── Drop-zone / file input ───────────────────────────────── */
function setupDropZone() {
  const dropZone  = document.getElementById('dropZone');
  const fileInput = document.getElementById('videoInput');
  const uploadBtn = document.getElementById('uploadBtn');
  const fileInfo  = document.getElementById('fileInfo');
  const fileName  = document.getElementById('fileName');

  dropZone.addEventListener('click', () => fileInput.click());
  ['dragover','dragenter'].forEach(ev =>
    dropZone.addEventListener(ev, e => { e.preventDefault(); dropZone.classList.add('dragover'); }));
  ['dragleave','dragend'].forEach(ev =>
    dropZone.addEventListener(ev, () => dropZone.classList.remove('dragover')));
  dropZone.addEventListener('drop', e => {
    e.preventDefault(); dropZone.classList.remove('dragover');
    if (e.dataTransfer.files.length) { fileInput.files = e.dataTransfer.files; onFileChosen(e.dataTransfer.files[0]); }
  });
  fileInput.addEventListener('change', () => { if (fileInput.files.length) onFileChosen(fileInput.files[0]); });

  function onFileChosen(file) {
    fileInfo.classList.remove('d-none');
    fileName.textContent = `${file.name} (${(file.size/1024/1024).toFixed(1)} MB)`;
    uploadBtn.disabled = false;
  }

  uploadBtn.addEventListener('click', async () => {
    if (!fileInput.files.length) return;
    const fd = new FormData();
    fd.append('file', fileInput.files[0]);
    setLoading(true);
    uploadBtn.disabled = true;
    try {
      const res = await fetch('/api/video/upload', { method:'POST', body:fd });
      const json = await res.json();
      if (json.status === 'ok') {
        displayResults(json.data, json.congestion);
        showToast('Analysis complete!', 'success');
        await loadHistory();
      } else {
        showToast('Error: ' + json.message, 'danger');
      }
    } catch (e) { showToast('Upload failed: ' + e.message, 'danger'); }
    finally { setLoading(false); uploadBtn.disabled = false; }
  });
}

/* ── Demo buttons ─────────────────────────────────────────── */
function setupDemoBtns() {
  document.querySelectorAll('.demo-detect-btn').forEach(btn => {
    btn.addEventListener('click', async () => {
      const s = btn.dataset.scenario;
      setActiveDemoBtn(btn);
      setLoading(true);
      try {
        const json = await apiGet(`/api/video/demo?scenario=${s}`);
        if (json.status === 'ok') {
          displayResults(json.data, json.congestion);
          showToast(`Demo: ${s} scenario loaded`, 'info');
          await loadHistory();
        }
      } catch (e) { showToast('Demo failed: ' + e.message, 'danger'); }
      finally { setLoading(false); }
    });
  });
}

/* ── Display detection results ───────────────────────────── */
function displayResults(data, cong) {
  const card = document.getElementById('resultsCard');
  card.style.display = '';
  card.style.removeProperty('display');

  animateNumber(document.getElementById('res-total'),  data.total_vehicles||0);
  animateNumber(document.getElementById('res-cars'),   data.cars||0);
  animateNumber(document.getElementById('res-buses'),  data.buses||0);
  animateNumber(document.getElementById('res-trucks'), data.trucks||0);
  document.getElementById('res-speed').textContent   = data.avg_speed||'—';
  document.getElementById('res-density').textContent = data.density||'—';
  document.getElementById('res-motos').textContent   = data.motorcycles||0;

  const level = (cong&&cong.congestion_level)||data.congestion_level||'—';
  const badge = document.getElementById('congBadge');
  badge.textContent = level; badge.style.background = congestionColor(level); badge.style.color='#fff';

  // Method label with tooltip
  const methodMap = { yolov8n:'YOLOv8n (real detection)', opencv_bg_subtraction:'OpenCV Background Subtraction', synthetic_demo:'Synthetic Demo', synthetic_fallback:'Synthetic Fallback' };
  document.getElementById('res-method').textContent = 'Method: ' + (methodMap[data.method]||data.method||'—');

  // Processed video download
  const wrap = document.getElementById('processedVideoWrap');
  if (data.processed_filename) {
    wrap.classList.remove('d-none');
    document.getElementById('processedVideoLink').href = `/static/processed/${data.processed_filename}`;
  } else wrap.classList.add('d-none');

  // Frame chart
  const frames = data.frame_counts||[];
  document.getElementById('noFrameData').style.display = frames.length ? 'none' : '';
  if (frames.length) {
    getOrCreateChart('frameChart', {
      type:'line',
      data:{ labels:frames.map((_,i)=>`F${i+1}`), datasets:[{
        label:'Vehicles/Frame', data:frames,
        borderColor:'#4e73df', backgroundColor:'rgba(78,115,223,0.15)',
        tension:0.3, fill:true, pointRadius:2,
      }]},
      options:{ responsive:true, plugins:{legend:{display:false}}, scales:{y:{beginAtZero:true}} }
    });
  }

  // Composition doughnut
  document.getElementById('noCompData').style.display = 'none';
  getOrCreateChart('compChart', {
    type:'doughnut',
    data:{ labels:['Cars','Buses','Trucks','Motorcycles'],
      datasets:[{ data:[data.cars||0,data.buses||0,data.trucks||0,data.motorcycles||0],
        backgroundColor:['#4e73df','#1cc88a','#e74a3b','#f6c23e'], borderWidth:2 }]},
    options:{ plugins:{legend:{position:'right',labels:{boxWidth:14}}}, cutout:'50%' }
  });

  // Speed gauge mini-bar
  const speedPct = Math.min(100, ((data.avg_speed||0)/80)*100);
  document.getElementById('speedBar').style.width = speedPct+'%';

  // Confidence bar (if available)
  if (cong && cong.confidence != null) {
    document.getElementById('confBar').style.width = Math.round(cong.confidence*100)+'%';
    document.getElementById('confLabel').textContent = Math.round(cong.confidence*100)+'%';
  }
}

/* ── History table ────────────────────────────────────────── */
async function loadHistory() {
  try {
    const res = await apiGet('/api/video/history');
    if (res.status !== 'ok') return;
    renderTableBody('videoHistoryTbody', res.data, [
      r => `<small>${(r.timestamp||'').slice(0,16)}</small>`,
      r => `<small>${(r.filename||'').slice(0,22)}</small>`,
      r => r.total_vehicles||0,
      r => r.avg_speed||0,
      r => congBadge(r.congestion_level),
      r => `<small>${(r.method||'—').slice(0,16)}</small>`,
    ]);
  } catch (e) { console.warn('History load failed:', e); }
}

/* ── Helpers ──────────────────────────────────────────────── */
function setLoading(on) {
  document.getElementById('loadingOverlay').classList.toggle('d-none', !on);
}
function setActiveDemoBtn(active) {
  document.querySelectorAll('.demo-detect-btn').forEach(b => b.classList.remove('active'));
  active.classList.add('active');
}
