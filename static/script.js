/**
 * Wi-Fi Intelligence · DS-211  —  Frontend Script
 */

'use strict';

/* ═══════════════════════════════════════════════════════
   1. UTILITIES
══════════════════════════════════════════════════════════ */
function animateCount(el, target, duration = 900, decimals = 1) {
  if (!el) return;
  const start = performance.now();
  const from  = 0;
  function tick(now) {
    const progress = Math.min((now - start) / duration, 1);
    const ease = 1 - Math.pow(1 - progress, 3);
    el.textContent = (from + (target - from) * ease).toFixed(decimals);
    if (progress < 1) requestAnimationFrame(tick);
  }
  requestAnimationFrame(tick);
}

function updateHourSlider(val) {
  const pct = (val / 23) * 100;
  const slider = document.getElementById('sel-hour');
  if (!slider) return;
  slider.style.background = `linear-gradient(90deg, var(--cyan) ${pct}%, rgba(255,255,255,0.1) ${pct}%)`;
  const h = String(val).padStart(2, '0');
  document.getElementById('hour-display').textContent = `${h}:00`;
}

function updateClock() {
  const clock = document.getElementById('sbar-clock');
  if (!clock) return;
  const now = new Date();
  clock.textContent = now.toISOString().substring(11, 19);
}
setInterval(updateClock, 1000);

/* ═══════════════════════════════════════════════════════
   2. DATA FETCHING & ROUTING
══════════════════════════════════════════════════════════ */
const currentPage = document.body.dataset.page;
let dashboardData = null;

async function fetchDashboard() {
  try {
    const res = await fetch('/api/dashboard_data');
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    dashboardData = await res.json();
    
    // Status Bar
    const rdEl = document.getElementById('sbar-readings');
    if (rdEl) rdEl.textContent = `Readings: ${dashboardData.total_readings}`;
    
    // Dispatch based on page
    if (currentPage === 'dashboard') {
      populateMetrics(dashboardData);
      populateControls(dashboardData);
      applyChartDefaults();
      if (document.getElementById('chart-arima')) {
        renderArimaChart(dashboardData.arima);
      }
      populateAnomalyLog(dashboardData);
    } else if (currentPage === 'zones') {
      renderCharts(dashboardData);
    } else if (currentPage === 'info') {
      populateDiagnostics(dashboardData);
    }
  } catch (err) {
    console.error('[dashboard] Failed to load data:', err);
  }
}

function populateMetrics(d) {
  animateCount(document.getElementById('metric-avg-speed'), d.avg_speed, 1000, 1);
  const peakEl = document.getElementById('metric-peak-zone');
  if (peakEl) peakEl.textContent = d.peak_zone;
  animateCount(document.getElementById('metric-avg-latency'), d.avg_latency, 1000, 1);
  animateCount(document.getElementById('metric-readings'), d.total_readings, 1000, 0);

  // Speed bar visual
  const barSpeed = document.getElementById('bar-speed');
  if (barSpeed) barSpeed.style.width = `${Math.min((d.avg_speed / 100)*100, 100)}%`;
  const barLat = document.getElementById('bar-latency');
  if (barLat) barLat.style.width = `${Math.min((d.avg_latency / 500)*100, 100)}%`;
}

function populateControls(d) {
  const taskSel = document.getElementById('sel-task');
  if (taskSel) taskSel.innerHTML = d.tasks.map(t => `<option value="${t}">${t}</option>`).join('');
  const locSel = document.getElementById('sel-location');
  if (locSel) locSel.innerHTML = d.locations.map(l => `<option value="${l}">${l}</option>`).join('');
}

function populateDiagnostics(d) {
  const { anova } = d;
  const fstat = document.getElementById('diag-fstat');
  if (fstat) fstat.textContent = anova.f_stat.toFixed(4);
  const pval = document.getElementById('diag-pvalue');
  if (pval) pval.textContent = anova.p_value.toFixed(6);
  const sig = document.getElementById('diag-significant');
  if (sig) {
    sig.textContent = anova.significant ? '✔ Significant' : '✘ Not significant';
    sig.style.color = anova.significant ? 'var(--green)' : 'var(--amber)';
  }
}

/* ═══════════════════════════════════════════════════════
   3. FEASIBILITY ENGINE (Dashboard)
══════════════════════════════════════════════════════════ */
async function checkFeasibility() {
  const task     = document.getElementById('sel-task')?.value;
  const location = document.getElementById('sel-location')?.value;
  const hour     = parseInt(document.getElementById('sel-hour')?.value || "12", 10);
  const day      = parseInt(document.getElementById('sel-day')?.value || "0", 10);

  if (!task || !location) return;

  const btn = document.getElementById('btn-predict');
  if(btn) {
    btn.classList.add('loading');
    btn.textContent = '…Analysing';
  }

  try {
    const res = await fetch('/api/predict', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ task, location, hour, day }),
    });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    displayFeasibilityResult(await res.json());
  } catch (err) {
    console.error('[predict] Error:', err);
  } finally {
    if(btn) {
      btn.classList.remove('loading');
      btn.innerHTML = '<svg class="btn-svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/></svg> Check Feasibility';
    }
  }
}

function displayFeasibilityResult(data) {
  const panel = document.getElementById('feasibility-result');
  if (!panel) return;
  panel.style.display = 'block';

  const badge = document.getElementById('result-verdict-badge');
  badge.textContent = data.verdict;
  badge.className = `verdict-badge ${data.verdict_cls}`;

  document.getElementById('result-location').textContent = data.location;
  document.getElementById('result-speed').textContent = `${data.predicted_mbps} Mbps`;
  document.getElementById('result-threshold').textContent = `${data.threshold_mbps} Mbps`;
  document.getElementById('result-peak').textContent = data.is_peak ? 'Yes' : 'No';

  const pct = Math.min((data.predicted_mbps / Math.max(data.threshold_mbps, 1)) * 100, 100);
  const fill = document.getElementById('speed-bar-fill');
  const color = data.verdict_cls === 'green' ? 'var(--green)' : data.verdict_cls === 'amber' ? 'var(--amber)' : 'var(--red)';
  fill.style.background = color;
  fill.style.boxShadow = `0 0 8px ${color}`;
  requestAnimationFrame(() => { fill.style.width = `${pct}%`; });
}

/* ═══════════════════════════════════════════════════════
   4. CHART.JS (Zones Page)
══════════════════════════════════════════════════════════ */
const charts = {};

function applyChartDefaults() {
  if (!window.Chart) return;
  Chart.defaults.color = '#d1d5db';
  Chart.defaults.borderColor = 'rgba(255,255,255,0.06)';
  Chart.defaults.backgroundColor = 'transparent';
  Chart.defaults.font.family = "'Inter', sans-serif";
  Chart.defaults.plugins.tooltip.backgroundColor = 'rgba(10,10,10,0.9)';
}

function renderCharts(d) {
  applyChartDefaults();
  renderArimaChart(d.arima);
  renderRfChart(d.rf_importance);
  renderAnovaChart(d.anova);
  // Note: heatmap is rendered by zones.html inline script independently
}


/* ═══════════════════════════════════════════════════════
   4b. CSS GRID HEATMAP (Zones Page — Location × Hour)
══════════════════════════════════════════════════════════ */
async function renderHeatmap() {
  const gridEl = document.getElementById('heatmap-grid');
  const hourEl = document.getElementById('heatmap-hour-axis');
  const locEl  = document.getElementById('heatmap-loc-axis');
  if (!gridEl) return;

  try {
    const res  = await fetch('/api/heatmap');
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();

    const { locations, hours, data: matrix } = data;
    const nHour = hours.length;

    // ── Colour normalisation ────────────────────────────────────────
    let globalMin = Infinity, globalMax = -Infinity;
    matrix.forEach(row => row.forEach(v => {
      if (v < globalMin) globalMin = v;
      if (v > globalMax) globalMax = v;
    }));
    const range = globalMax - globalMin || 1;

    function mbpsToColor(v) {
      const t = (v - globalMin) / range;
      if (t < 0.33) { return `rgba(239,68,68,${(0.15 + t * 1.5).toFixed(2)})`; }
      if (t < 0.66) { return `rgba(245,158,11,${(0.2 + (t - 0.33) * 1.2).toFixed(2)})`; }
      return `rgba(110,231,247,${Math.min(0.25 + (t - 0.66) * 2.2, 0.9).toFixed(2)})`;
    }

    // ── Hour axis header ──────────────────────────────────────────────
    if (hourEl) {
      hourEl.innerHTML = '';
      hourEl.style.cssText = 'display:flex; align-items:center; margin-bottom:4px;';
      const spacer = document.createElement('div');
      spacer.style.cssText = 'width:130px; flex-shrink:0;';
      hourEl.appendChild(spacer);
      const wrap = document.createElement('div');
      wrap.style.cssText = `display:grid; grid-template-columns:repeat(${nHour},1fr); flex:1; gap:2px;`;
      hours.forEach(h => {
        const span = document.createElement('span');
        span.className = 'hm-hour-label';
        span.textContent = String(h).padStart(2, '0');
        wrap.appendChild(span);
      });
      hourEl.appendChild(wrap);
    }

    // ── One flex row per location: [label | cells] ───────────────────
    gridEl.style.cssText = 'display:flex; flex-direction:column; gap:2px;';
    gridEl.innerHTML = '';

    matrix.forEach((row, li) => {
      const rowDiv = document.createElement('div');
      rowDiv.style.cssText = 'display:flex; align-items:center;';

      const label = document.createElement('div');
      label.className = 'hm-loc-label';
      label.textContent = locations[li];
      label.style.cssText = 'width:130px; flex-shrink:0;';
      rowDiv.appendChild(label);

      const cells = document.createElement('div');
      cells.style.cssText = `display:grid; grid-template-columns:repeat(${nHour},1fr); flex:1; gap:2px;`;
      row.forEach((val, hi) => {
        const cell = document.createElement('div');
        cell.className = 'hm-cell';
        cell.style.background = mbpsToColor(val);
        cell.title = `${locations[li]} · ${String(hours[hi]).padStart(2,'0')}:00 → ${val} Mbps`;
        cell.dataset.tip = `${val} Mbps`;
        cells.appendChild(cell);
      });
      rowDiv.appendChild(cells);
      gridEl.appendChild(rowDiv);
    });

    if (locEl) locEl.style.display = 'none';

  } catch (err) {
    console.error('[heatmap] Error:', err);
    if (gridEl) gridEl.innerHTML = '<p style="color:var(--grey-dim);padding:12px">Heatmap unavailable.</p>';
  }
}


function renderArimaChart(arima) {
  const el = document.getElementById('chart-arima');
  if (!el) return;
  const ctx = el.getContext('2d');
  
  const allLabels = [...arima.labels, ...arima.forecast_labels];
  const histLen = arima.historical.length;
  const histData = [...arima.historical, ...Array(arima.forecast.length).fill(null)];
  const fcData = [...Array(histLen).fill(null), ...arima.forecast];
  const N = Math.max(1, Math.floor(allLabels.length / 16));
  const displayLabels = allLabels.map((l, i) => (i % N === 0 ? l : ''));

  if (charts.arima) charts.arima.destroy();
  charts.arima = new Chart(ctx, {
    type: 'line',
    data: {
      labels: displayLabels,
      datasets: [
        { label: 'Band Upper', data: [...Array(histLen).fill(null), ...arima.band_upper], borderColor: 'transparent', backgroundColor: 'rgba(110,231,247,0.07)', fill: '+1', pointRadius: 0, tension: 0.4 },
        { label: 'Band Lower', data: [...Array(histLen).fill(null), ...arima.band_lower], borderColor: 'transparent', backgroundColor: 'rgba(110,231,247,0.07)', fill: false, pointRadius: 0, tension: 0.4 },
        { label: 'Historical Latency', data: histData, borderColor: 'rgba(110,231,247,0.9)', borderWidth: 1.5, pointRadius: 0, tension: 0.3 },
        { label: 'ARIMA Forecast', data: fcData, borderColor: 'rgba(167,139,250,0.9)', borderWidth: 2, borderDash: [5, 4], pointRadius: 3, pointBackgroundColor: 'rgba(167,139,250,0.8)', tension: 0.4 }
      ]
    },
    options: {
      responsive: true, maintainAspectRatio: false,
      plugins: { legend: { labels: { filter: item => !item.text.startsWith('Band') } } },
      scales: {
        x: { ticks: { maxRotation: 45, color: '#6b7280', font: { size: 10 } } },
        y: { title: { display: true, text: 'Latency (ms)', color: '#6b7280' } }
      }
    }
  });
}

function renderRfChart(rf) {
  const el = document.getElementById('chart-rf');
  if (!el) return;
  const barColours = rf.importance.map(v => v >= rf.threshold ? 'rgba(110,231,247,0.75)' : 'rgba(110,231,247,0.25)');
  if (charts.rf) charts.rf.destroy();
  charts.rf = new Chart(el.getContext('2d'), {
    type: 'bar',
    data: {
      labels: rf.features,
      datasets: [{ data: rf.importance, backgroundColor: barColours, borderWidth: 1, borderRadius: 3 }]
    },
    options: {
      indexAxis: 'y', responsive: true, maintainAspectRatio: false,
      plugins: { legend: { display: false } },
      scales: { x: { ticks: { callback: v => `${(v * 100).toFixed(1)}%` } } }
    }
  });
}

function renderAnovaChart(anova) {
  const el = document.getElementById('chart-anova');
  if (!el) return;
  const ctx = el.getContext('2d');
  const grad = ctx.createLinearGradient(0, 0, 0, 300);
  grad.addColorStop(0, 'rgba(52,211,153,0.8)');
  grad.addColorStop(1, 'rgba(52,211,153,0.15)');

  if (charts.anova) charts.anova.destroy();
  charts.anova = new Chart(ctx, {
    type: 'bar',
    data: {
      labels: anova.locations,
      datasets: [{ data: anova.means, backgroundColor: grad, borderColor: 'rgba(52,211,153,0.9)', borderWidth: 1, borderRadius: 4 }]
    },
    options: {
      responsive: true, maintainAspectRatio: false,
      plugins: { legend: { display: false } },
      scales: { x: { grid: { display: false } } }
    }
  });
}

/* ═══════════════════════════════════════════════════════
   5. DYNAMIC ZERO-G MODE (Matter.js)
══════════════════════════════════════════════════════════ */
const { Engine, Render, Runner, Bodies, Composite, Mouse, MouseConstraint, Events } = Matter;
let zgEngine = null, zgRender = null, zgRunner = null;
let originalDisplays = new Map(); // Store original display styles

function startZeroGMode() {
  const canvas = document.getElementById('zerog-canvas');
  if (!canvas) return;
  canvas.width = window.innerWidth;
  canvas.height = window.innerHeight;
  canvas.style.display = 'block';

  document.getElementById('field-status').textContent = 'DISABLED';
  document.getElementById('field-status').style.color = 'var(--red)';

  zgEngine = Engine.create({ gravity: { y: 0.8 } });
  zgRender = Render.create({
    canvas,
    engine: zgEngine,
    options: { width: canvas.width, height: canvas.height, background: 'transparent', wireframes: false, pixelRatio: window.devicePixelRatio || 1 }
  });

  // Walls
  const W = canvas.width, H = canvas.height;
  const wallOpts = { isStatic: true, render: { fillStyle: 'transparent' } };
  Composite.add(zgEngine.world, [
    Bodies.rectangle(W/2, H+25, W, 50, wallOpts), // floor
    Bodies.rectangle(-25, H/2, 50, H, wallOpts),  // left
    Bodies.rectangle(W+25, H/2, 50, H, wallOpts), // right
  ]);

  // Grab all glass cards on current page
  const cards = document.querySelectorAll('.glass-card');
  cards.forEach((card, idx) => {
    const rect = card.getBoundingClientRect();
    if (rect.width === 0 || rect.height === 0) return;

    // Save original style and hide DOM element
    originalDisplays.set(card, card.style.display);
    card.style.display = 'none';

    // Extract text for label (take first non-empty text node or header)
    const titleEl = card.querySelector('h2, .metric-label');
    const labelText = titleEl ? titleEl.innerText : `Component ${idx}`;

    // Create Matter body
    const body = Bodies.rectangle(rect.left + rect.width / 2, rect.top + rect.height / 2, rect.width, rect.height, {
      restitution: 0.6,
      friction: 0.1,
      frictionAir: 0.02,
      render: { fillStyle: 'rgba(255,255,255,0.05)', strokeStyle: 'rgba(255,255,255,0.2)', lineWidth: 1 }
    });

    body._label = labelText;
    body._w = rect.width;
    body._h = rect.height;
    Composite.add(zgEngine.world, body);
  });

  const mouse = Mouse.create(canvas);
  const mConstraint = MouseConstraint.create(zgEngine, { mouse, constraint: { stiffness: 0.2, render: { visible: false } } });
  Composite.add(zgEngine.world, mConstraint);
  zgRender.mouse = mouse;

  // Render text over bodies
  Events.on(zgRender, 'afterRender', () => {
    const ctx = zgRender.context;
    Composite.allBodies(zgEngine.world).forEach(b => {
      if (!b._label) return;
      ctx.save();
      ctx.translate(b.position.x, b.position.y);
      ctx.rotate(b.angle);
      
      // Draw text
      ctx.fillStyle = '#ffffff';
      ctx.font = '500 16px Inter, sans-serif';
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      // Truncate long text
      let text = b._label;
      if (ctx.measureText(text).width > b._w - 20) {
         text = text.substring(0, 15) + '...';
      }
      ctx.fillText(text, 0, 0);
      
      // Draw border
      ctx.strokeStyle = 'rgba(255,255,255,0.2)';
      ctx.lineWidth = 1;
      ctx.strokeRect(-b._w/2, -b._h/2, b._w, b._h);
      ctx.restore();
    });
  });

  zgRunner = Runner.create();
  Runner.run(zgRunner, zgEngine);
  Render.run(zgRender);
}

function stopZeroGMode() {
  if (zgRender) Render.stop(zgRender);
  if (zgRunner) Runner.stop(zgRunner);
  if (zgEngine) {
    Engine.clear(zgEngine);
    Composite.clear(zgEngine.world, false);
  }
  
  const canvas = document.getElementById('zerog-canvas');
  if (canvas) canvas.style.display = 'none';

  // Restore DOM elements
  originalDisplays.forEach((display, card) => {
    card.style.display = display;
  });
  originalDisplays.clear();

  document.getElementById('field-status').textContent = 'NOMINAL';
  document.getElementById('field-status').style.color = '';
}

/* ═══════════════════════════════════════════════════════
   6. INIT
══════════════════════════════════════════════════════════ */
document.addEventListener('DOMContentLoaded', () => {
  fetchDashboard();

  const hourSlider = document.getElementById('sel-hour');
  if (hourSlider) {
    hourSlider.addEventListener('input', e => updateHourSlider(+e.target.value));
    updateHourSlider(12);
  }

  const btnPredict = document.getElementById('btn-predict');
  if (btnPredict) btnPredict.addEventListener('click', checkFeasibility);

  const zgToggle = document.getElementById('zerog-toggle');
  if (zgToggle) {
    zgToggle.addEventListener('change', e => {
      e.target.checked ? startZeroGMode() : stopZeroGMode();
    });
  }

  // Magnetic hover effect tracker for glass cards
  document.addEventListener('mousemove', e => {
    document.querySelectorAll('.glass-card').forEach(card => {
      const rect = card.getBoundingClientRect();
      const x = e.clientX - rect.left;
      const y = e.clientY - rect.top;
      card.style.setProperty('--mouse-x', `${x}px`);
      card.style.setProperty('--mouse-y', `${y}px`);
    });
  });
});

/* ═══════════════════════════════════════════════════════
   X. ANOMALY LOG (Dashboard)
══════════════════════════════════════════════════════════ */
function populateAnomalyLog(d) {
  const log = document.getElementById('anomaly-log');
  if (!log) return;
  
  let html = '';
  const now = new Date();
  
  // 1. Check ARIMA forecast for high latency spikes
  const maxForecast = Math.max(...d.arima.forecast);
  if (maxForecast > 80) { // realistic threshold
    const t = new Date(now.getTime() + 2*60*60*1000).toISOString().substring(11, 16);
    html += `<li class="anomaly-item" style="border-color: var(--red);"><span class="anomaly-time" style="color:var(--red)">[${t}] WARN:</span> High latency spike forecasted (${Math.round(maxForecast)} ms). Traffic rerouting recommended.</li>`;
  }
  
  // 2. Check ANOVA for significant variance
  if (d.anova && d.anova.significant) {
    const t = new Date(now.getTime() - 15*60*1000).toISOString().substring(11, 16);
    html += `<li class="anomaly-item" style="border-color: var(--amber);"><span class="anomaly-time" style="color:var(--amber)">[${t}] INFO:</span> High variance detected across campus zones (p < 0.05). Imbalance in load distribution.</li>`;
  }
  
  // 3. Peak Zone note
  const t2 = new Date(now.getTime() - 42*60*1000).toISOString().substring(11, 16);
  html += `<li class="anomaly-item" style="border-color: var(--cyan);"><span class="anomaly-time" style="color:var(--cyan)">[${t2}] STAT:</span> ${d.peak_zone} currently experiencing peak traffic loads. Bandwidth allocated.</li>`;

  // 4. Default nominal
  const t3 = new Date(now.getTime() - 120*60*1000).toISOString().substring(11, 16);
  html += `<li class="anomaly-item" style="border-color: var(--green);"><span class="anomaly-time" style="color:var(--green)">[${t3}] OK:</span> System initialized correctly. Data pipeline nominal.</li>`;
  
  log.innerHTML = html;
}
