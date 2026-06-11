"""CronCryptex - Flask app for decoding cron expressions."""
import os
from flask import Flask, request, jsonify, render_template_string
from cron_engine import (
    parse_expression, validate_expression, next_firings,
    build_heatmap, explain_field, FIELD_NAMES
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
app = Flask(__name__, template_folder=os.path.join(BASE_DIR, 'templates'),
            static_folder=os.path.join(BASE_DIR, 'static'))

INDEX_HTML = r"""<!doctype html>
<html lang="en" data-bs-theme="dark">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>CronCryptex — Decode your cron</title>
<link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.0/font/bootstrap-icons.css">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@500;700&display=swap" rel="stylesheet">
<style>
:root{
  --bg:#0b1020; --surface:#141a30; --surface-2:#1c2340; --accent:#7c5cff;
  --accent-2:#22d3ee; --text:#e7ecff; --muted:#8a93b8; --ok:#22c55e; --err:#ef4444;
  --warn:#f59e0b; --purple:#a855f7; --blue:#3b82f6; --orange:#fb923c;
}
*{box-sizing:border-box}
body{
  font-family:'Inter',sans-serif; background:var(--bg); color:var(--text);
  background-image:radial-gradient(1200px 600px at 10% -10%,rgba(124,92,255,.25),transparent),
                   radial-gradient(900px 500px at 110% 10%,rgba(34,211,238,.18),transparent);
  min-height:100vh;
}
.mono{font-family:'JetBrains Mono',monospace}
.navbar-custom{
  position:sticky; top:0; z-index:50; backdrop-filter: blur(12px);
  background:rgba(11,16,32,.75); border-bottom:1px solid rgba(255,255,255,.06);
}
.brand-logo{
  display:inline-flex; align-items:center; gap:10px; font-weight:700; font-size:1.25rem;
}
.brand-logo .ico{
  width:32px;height:32px;border-radius:9px;
  background:linear-gradient(135deg,var(--accent),var(--accent-2));
  display:grid;place-items:center;color:#fff;box-shadow:0 6px 20px rgba(124,92,255,.4);
}
.tagline{color:var(--muted);font-size:.85rem;margin-left:8px}
.hero{padding:48px 0 24px}
.hero h1{
  font-weight:700; font-size:2.4rem;
  background:linear-gradient(90deg,#fff,#c7d2fe 50%,var(--accent-2));
  -webkit-background-clip:text; background-clip:text; color:transparent;
}
.hero p.lead{color:var(--muted)}
.card-surface{
  background:linear-gradient(180deg,var(--surface),var(--surface-2));
  border:1px solid rgba(255,255,255,.06); border-radius:14px;
  box-shadow:0 8px 30px rgba(0,0,0,.3); transition:all .2s ease;
}
.card-surface:hover{transform:translateY(-2px); border-color:rgba(124,92,255,.35)}
.input-cron{
  font-family:'JetBrains Mono',monospace; font-size:1.4rem; letter-spacing:.05em;
  background:#0a0f23 !important; border:2px solid rgba(255,255,255,.08) !important;
  color:var(--text) !important; border-radius:12px; padding:18px 20px;
}
.input-cron:focus{box-shadow:0 0 0 .25rem rgba(124,92,255,.25); border-color:var(--accent) !important}
.input-cron.valid{border-color:var(--ok) !important}
.input-cron.invalid{border-color:var(--err) !important}
.field-labels{display:grid;grid-template-columns:repeat(5,1fr);gap:8px;margin-top:10px}
.field-labels span{
  text-align:center; font-size:.7rem; letter-spacing:.15em; color:var(--muted);
  font-weight:600; padding:4px; border-radius:6px; background:rgba(255,255,255,.03);
}
.btn-grad{
  background:linear-gradient(135deg,var(--accent),var(--accent-2)); border:0; color:#fff;
  font-weight:600; padding:10px 24px; border-radius:10px; transition:all .2s ease;
}
.btn-grad:hover{transform:translateY(-2px); box-shadow:0 8px 20px rgba(124,92,255,.4); color:#fff}
.btn-grad:disabled{opacity:.45; transform:none}
.btn-ghost{
  background:rgba(255,255,255,.04); border:1px solid rgba(255,255,255,.08); color:var(--text);
  border-radius:10px; padding:10px 16px; transition:all .2s ease;
}
.btn-ghost:hover{background:rgba(255,255,255,.08); color:var(--text)}
.form-select, .form-control{
  background:#0a0f23 !important; border:1px solid rgba(255,255,255,.08) !important;
  color:var(--text) !important; border-radius:10px;
}
.pattern-badge{
  display:inline-flex; align-items:center; gap:10px; padding:10px 18px; border-radius:999px;
  font-weight:600; font-size:1rem; box-shadow:0 4px 16px rgba(0,0,0,.3);
}
.pat-business{background:linear-gradient(135deg,#3b82f6,#2563eb); color:#fff}
.pat-frequent{background:linear-gradient(135deg,#fb923c,#ea580c); color:#fff}
.pat-nightly{background:linear-gradient(135deg,#a855f7,#7e22ce); color:#fff}
.pat-custom{background:linear-gradient(135deg,#475569,#334155); color:#fff}
.pat-hourly{background:linear-gradient(135deg,#22d3ee,#0891b2); color:#fff}
.pat-monthly{background:linear-gradient(135deg,#ec4899,#be185d); color:#fff}
.field-card{cursor:pointer; padding:18px}
.field-raw{font-family:'JetBrains Mono',monospace; font-size:1.6rem; color:var(--accent-2);font-weight:700}
.field-name{color:var(--muted); font-size:.75rem; letter-spacing:.2em; text-transform:uppercase; margin-top:4px}
.field-explain{margin-top:10px; font-size:.92rem}
.type-tag{
  display:inline-block; padding:2px 10px; border-radius:6px; font-size:.7rem;
  font-weight:600; background:rgba(124,92,255,.18); color:#c7b8ff; margin-top:8px;
  text-transform:uppercase; letter-spacing:.1em;
}
.expanded-panel{
  margin-top:12px; padding:12px; background:rgba(0,0,0,.25); border-radius:10px;
  border-left:3px solid var(--accent);
}
.chip{
  display:inline-block; padding:3px 9px; margin:2px; border-radius:6px;
  background:rgba(34,211,238,.15); color:var(--accent-2); font-size:.78rem;
  font-family:'JetBrains Mono',monospace;
}
.heatmap-grid{display:grid; grid-template-columns:repeat(7,1fr); gap:6px; margin-top:14px}
.heatmap-cell{
  aspect-ratio:1; border-radius:6px; background:rgba(255,255,255,.04);
  display:flex; align-items:center; justify-content:center; font-size:.7rem;
  color:rgba(255,255,255,.55); cursor:pointer; transition:all .15s ease;
  position:relative;
}
.heatmap-cell:hover{transform:scale(1.1); z-index:2; box-shadow:0 4px 14px rgba(0,0,0,.4)}
.hm-0{background:rgba(255,255,255,.04)}
.hm-1{background:rgba(124,92,255,.25)}
.hm-2{background:rgba(124,92,255,.45)}
.hm-3{background:rgba(124,92,255,.65)}
.hm-4{background:linear-gradient(135deg,var(--accent),var(--accent-2)); color:#fff; font-weight:700}
.dow-labels{display:grid; grid-template-columns:repeat(7,1fr); gap:6px; font-size:.7rem; color:var(--muted); text-align:center; margin-bottom:4px; letter-spacing:.1em}
.tooltip-pop{
  position:absolute; bottom:110%; left:50%; transform:translateX(-50%);
  background:#000; color:#fff; padding:6px 10px; border-radius:6px;
  font-size:.72rem; white-space:nowrap; pointer-events:none; opacity:0;
  transition:opacity .15s; z-index:10;
}
.heatmap-cell:hover .tooltip-pop{opacity:1}
.firing-row{
  display:flex; justify-content:space-between; align-items:center;
  padding:10px 14px; border-radius:8px; margin-bottom:6px;
  background:rgba(255,255,255,.03); transition:all .15s ease;
}
.firing-row:hover{background:rgba(124,92,255,.1)}
.firing-num{color:var(--muted); font-family:'JetBrains Mono',monospace; margin-right:10px}
.firing-rel{color:var(--muted); font-size:.85rem}
.drawer{
  position:fixed; top:0; right:-440px; width:420px; max-width:90vw; height:100vh;
  background:var(--surface); border-left:1px solid rgba(255,255,255,.08);
  padding:24px; overflow-y:auto; transition:right .3s ease; z-index:100;
  box-shadow:-10px 0 40px rgba(0,0,0,.5);
}
.drawer.open{right:0}
.drawer-overlay{
  position:fixed; inset:0; background:rgba(0,0,0,.5); opacity:0; pointer-events:none;
  transition:opacity .3s; z-index:99;
}
.drawer-overlay.open{opacity:1; pointer-events:all}
.example-card{
  padding:14px; border-radius:10px; background:rgba(255,255,255,.04);
  margin-bottom:10px; cursor:pointer; transition:all .15s ease;
  border:1px solid transparent;
}
.example-card:hover{background:rgba(124,92,255,.12); border-color:var(--accent); transform:translateX(-3px)}
.example-card .mono{color:var(--accent-2); font-size:.9rem}
.cat-tag{font-size:.65rem; padding:2px 8px; border-radius:5px; background:rgba(255,255,255,.08); color:var(--muted); letter-spacing:.1em; text-transform:uppercase}
.section-title{font-size:.8rem; letter-spacing:.2em; color:var(--muted); text-transform:uppercase; margin-bottom:14px}
.error-msg{color:var(--err); font-size:.85rem; margin-top:6px; min-height:20px}
footer{padding:40px 0 20px; color:var(--muted); font-size:.85rem; text-align:center; border-top:1px solid rgba(255,255,255,.06); margin-top:60px}
@media (max-width:768px){.hero h1{font-size:1.7rem} .input-cron{font-size:1.1rem}}
</style>
</head>
<body>
<nav class="navbar navbar-custom">
  <div class="container">
    <div class="d-flex align-items-center justify-content-between w-100 py-2">
      <div class="brand-logo">
        <div class="ico"><i class="bi bi-shield-lock-fill"></i></div>
        <span>CronCryptex</span>
        <span class="tagline d-none d-md-inline">Decode your cron</span>
      </div>
      <div class="d-flex gap-2">
        <button class="btn-ghost" onclick="openDrawer()"><i class="bi bi-collection"></i> Examples</button>
        <a class="btn-ghost text-decoration-none" href="https://github.com" target="_blank"><i class="bi bi-github"></i></a>
      </div>
    </div>
  </div>
</nav>

<main class="container">
  <section class="hero text-center">
    <h1>Turn cryptic cron into clarity</h1>
    <p class="lead">Paste a cron expression. See the next firings, a heatmap, and a plain&#8209;English breakdown.</p>
  </section>

  <section class="card-surface p-4 p-md-5 mb-4">
    <input id="cronInput" class="form-control input-cron mono" placeholder="e.g. 0 9 * * 1-5" value="0 9 * * 1-5" autocomplete="off">
    <div class="field-labels">
      <span>MIN</span><span>HOUR</span><span>DOM</span><span>MON</span><span>DOW</span>
    </div>
    <div id="errorMsg" class="error-msg"></div>
    <div class="row g-3 mt-2">
      <div class="col-md-4">
        <label class="section-title d-block">Timezone</label>
        <select id="tzSelect" class="form-select"></select>
      </div>
      <div class="col-md-3">
        <label class="section-title d-block">Firings count</label>
        <input id="countInput" type="number" min="1" max="50" value="10" class="form-control mono">
      </div>
      <div class="col-md-5 d-flex align-items-end gap-2">
        <button id="analyzeBtn" class="btn-grad flex-grow-1"><i class="bi bi-magic"></i> Analyze</button>
        <button class="btn-ghost" onclick="copyExpr()"><i class="bi bi-clipboard"></i></button>
        <button class="btn-ghost" onclick="clearAll()"><i class="bi bi-x-lg"></i></button>
      </div>
    </div>
  </section>

  <div id="results" style="display:none">
    <section class="card-surface p-4 mb-4 text-center" id="patternSection">
      <div class="section-title">Detected Pattern</div>
      <div id="patternBadge" class="pattern-badge pat-custom">Custom Schedule</div>
      <div id="humanSummary" class="mt-3 h5"></div>
    </section>

    <section class="mb-4">
      <div class="section-title">Field Breakdown</div>
      <div class="row g-3" id="fieldCards"></div>
    </section>

    <div class="row g-4 mb-4">
      <div class="col-lg-6">
        <div class="card-surface p-4 h-100">
          <div class="d-flex justify-content-between align-items-center mb-2">
            <div class="section-title m-0">Calendar Heatmap</div>
            <div class="btn-group btn-group-sm" role="group">
              <button class="btn-ghost py-1 px-2" id="span14Btn" onclick="setSpan(14)">14d</button>
              <button class="btn-ghost py-1 px-2" id="span30Btn" onclick="setSpan(30)">30d</button>
            </div>
          </div>
          <div class="dow-labels">
            <span>SUN</span><span>MON</span><span>TUE</span><span>WED</span><span>THU</span><span>FRI</span><span>SAT</span>
          </div>
          <div id="heatmap" class="heatmap-grid"></div>
        </div>
      </div>
      <div class="col-lg-6">
        <div class="card-surface p-4 h-100">
          <div class="d-flex justify-content-between align-items-center mb-3">
            <div class="section-title m-0">Next Firings</div>
            <button class="btn-ghost py-1 px-2" id="toggleMore" onclick="toggleMore()">Show more</button>
          </div>
          <div id="firingsList"></div>
        </div>
      </div>
    </div>
  </div>
</main>

<div class="drawer-overlay" id="drawerOverlay" onclick="closeDrawer()"></div>
<div class="drawer" id="drawer">
  <div class="d-flex justify-content-between align-items-center mb-3">
    <h5 class="m-0"><i class="bi bi-collection"></i> Examples</h5>
    <button class="btn-ghost py-1 px-2" onclick="closeDrawer()"><i class="bi bi-x-lg"></i></button>
  </div>
  <div id="exampleList"></div>
</div>

<footer>
  <div class="container">
    Built with Flask + croniter &middot; <span class="mono" style="color:var(--accent-2)">CronCryptex</span> &copy; 2024
  </div>
</footer>

<script>
let lastParse = null, showAll = false, currentSpan = 14;

async function api(path, body){
  const opts = {method: body ? 'POST':'GET', headers:{'Content-Type':'application/json'}};
  if(body) opts.body = JSON.stringify(body);
  const r = await fetch(path, opts);
  return r.json();
}

let debounceT;
document.getElementById('cronInput').addEventListener('input', e=>{
  clearTimeout(debounceT);
  debounceT = setTimeout(async ()=>{
    const v = e.target.value.trim();
    if(!v){ return; }
    const res = await api('/api/validate', {expression:v});
    const inp = document.getElementById('cronInput');
    const err = document.getElementById('errorMsg');
    if(res.is_valid){
      inp.classList.add('valid'); inp.classList.remove('invalid');
      err.textContent = ''; document.getElementById('analyzeBtn').disabled = false;
    } else {
      inp.classList.add('invalid'); inp.classList.remove('valid');
      err.textContent = res.error || 'Invalid';
      document.getElementById('analyzeBtn').disabled = true;
    }
  }, 250);
});

document.getElementById('analyzeBtn').addEventListener('click', analyze);
document.getElementById('cronInput').addEventListener('keydown', e=>{if(e.key==='Enter') analyze();});
document.getElementById('countInput').addEventListener('change', async ()=>{
  if(lastParse) await refreshNext();
});
document.getElementById('tzSelect').addEventListener('change', async ()=>{
  if(lastParse) await refreshNext();
});

async function analyze(){
  const expr = document.getElementById('cronInput').value.trim();
  const tz = document.getElementById('tzSelect').value;
  const count = parseInt(document.getElementById('countInput').value)||10;
  const data = await api('/api/parse', {expression:expr, timezone:tz, count});
  if(!data.is_valid){ document.getElementById('errorMsg').textContent = data.error||'Invalid'; return; }
  lastParse = data;
  render(data);
}

async function refreshNext(){
  const expr = document.getElementById('cronInput').value.trim();
  const tz = document.getElementById('tzSelect').value;
  const count = parseInt(document.getElementById('countInput').value)||10;
  const data = await api('/api/next', {expression:expr, timezone:tz, count, span_days:currentSpan});
  lastParse.next_firings = data.next_firings;
  lastParse.heatmap = data.heatmap;
  lastParse.timezone = tz;
  renderHeatmap(data.heatmap);
  renderFirings(data.next_firings, tz);
}

function render(data){
  document.getElementById('results').style.display='block';
  const pat = data.pattern;
  const badge = document.getElementById('patternBadge');
  const catMap = {business:'pat-business', frequent:'pat-frequent', nightly:'pat-nightly',
                  hourly:'pat-hourly', monthly:'pat-monthly', custom:'pat-custom'};
  badge.className = 'pattern-badge ' + (catMap[pat.category||'custom']||'pat-custom');
  badge.innerHTML = (pat.icon||'<i class="bi bi-stars"></i>') + ' ' + (pat.name||'Custom Schedule');
  document.getElementById('humanSummary').textContent = data.human_summary;

  const fc = document.getElementById('fieldCards');
  fc.innerHTML = '';
  const order = ['minute','hour','day_of_month','month','day_of_week'];
  const labels = {minute:'Minute',hour:'Hour',day_of_month:'Day of Month',month:'Month',day_of_week:'Day of Week'};
  order.forEach(f=>{
    const fd = data.fields[f];
    const col = document.createElement('div');
    col.className = 'col-md-4 col-lg';
    col.innerHTML = `<div class="card-surface field-card" onclick="expandField('${f}', this)">
      <div class="field-raw mono">${fd.raw}</div>
      <div class="field-name">${labels[f]}</div>
      <div class="field-explain">${fd.explanation}</div>
      <span class="type-tag">${fd.type}</span>
      <div class="expanded-panel" style="display:none"></div>
    </div>`;
    fc.appendChild(col);
  });

  renderHeatmap(data.heatmap);
  renderFirings(data.next_firings, data.timezone);
}

async function expandField(field, card){
  const panel = card.querySelector('.expanded-panel');
  if(panel.style.display==='block'){ panel.style.display='none'; return; }
  const value = lastParse.fields[field].raw;
  const res = await api('/api/explain', {field, value});
  panel.innerHTML = `<div style="font-size:.9rem">${res.explanation}</div>
    <div class="mt-2">${(res.resolved_values||[]).slice(0,40).map(v=>`<span class="chip">${v}</span>`).join('')}
    ${(res.resolved_values||[]).length>40?'<span class="chip">...</span>':''}</div>`;
  panel.style.display='block';
}

function renderHeatmap(hm){
  const grid = document.getElementById('heatmap');
  grid.innerHTML='';
  if(!hm || !hm.cells || !hm.cells.length){ grid.innerHTML='<div class="text-muted">No firings in range</div>'; return; }
  const first = new Date(hm.cells[0].date+'T00:00:00');
  const offset = first.getDay();
  for(let i=0;i<offset;i++){
    const c = document.createElement('div');
    c.className='heatmap-cell hm-0';
    grid.appendChild(c);
  }
  hm.cells.forEach(cell=>{
    const c = document.createElement('div');
    let lvl = 0;
    if(cell.count>=6) lvl=4; else if(cell.count>=3) lvl=3; else if(cell.count>=2) lvl=2; else if(cell.count>=1) lvl=1;
    c.className = 'heatmap-cell hm-'+lvl;
    const day = new Date(cell.date+'T00:00:00').getDate();
    const timesStr = cell.times && cell.times.length ? '<br>'+cell.times.slice(0,4).join(', ') : '';
    c.innerHTML = `<span>${day}</span>
      <div class="tooltip-pop">${cell.date} &middot; ${cell.count} firing${cell.count!==1?'s':''}${timesStr}</div>`;
    grid.appendChild(c);
  });
}

function renderFirings(list, tz){
  const div = document.getElementById('firingsList');
  div.innerHTML='';
  if(!list || !list.length){ div.innerHTML='<div class="text-muted small">No firings found.</div>'; return; }
  const items = showAll ? list : list.slice(0,5);
  const now = new Date();
  items.forEach((iso, i)=>{
    const d = new Date(iso);
    const opts = {weekday:'long', month:'long', day:'numeric', year:'numeric', hour:'numeric', minute:'2-digit'};
    const human = d.toLocaleString('en-US', opts);
    const diffDays = Math.round((d-now)/86400000);
    let rel = 'soon';
    if(diffDays===0) rel='today';
    else if(diffDays===1) rel='tomorrow';
    else if(diffDays>1) rel=`in ${diffDays} days`;
    const row = document.createElement('div');
    row.className='firing-row';
    const safeIso = iso.replace(/'/g, "\\'");
    row.innerHTML = `<div><span class="firing-num">${String(i+1).padStart(2,'0')}</span> ${human} <span class="firing-rel">&middot; ${rel}</span></div>
      <button class="btn-ghost py-1 px-2" onclick="navigator.clipboard.writeText('${safeIso}')"><i class="bi bi-clipboard"></i></button>`;
    div.appendChild(row);
  });
  const toggleBtn = document.getElementById('toggleMore');
  if(list.length > 5){
    toggleBtn.textContent = showAll ? 'Show less' : `Show more (${list.length - 5})`;
    toggleBtn.style.display = 'inline-block';
  } else {
    toggleBtn.style.display = 'none';
  }
}

function toggleMore(){ showAll=!showAll; if(lastParse) renderFirings(lastParse.next_firings, lastParse.timezone); }

async function setSpan(days){
  currentSpan = days;
  document.getElementById('span14Btn').style.background = days===14?'rgba(124,92,255,.3)':'';
  document.getElementById('span30Btn').style.background = days===30?'rgba(124,92,255,.3)':'';
  if(lastParse) await refreshNext();
}

function copyExpr(){ navigator.clipboard.writeText(document.getElementById('cronInput').value); }
function clearAll(){
  document.getElementById('cronInput').value='';
  document.getElementById('results').style.display='none';
  document.getElementById('errorMsg').textContent='';
  document.getElementById('cronInput').classList.remove('valid','invalid');
  lastParse=null;
}

function openDrawer(){ document.getElementById('drawer').classList.add('open'); document.getElementById('drawerOverlay').classList.add('open'); }
function closeDrawer(){ document.getElementById('drawer').classList.remove('open'); document.getElementById('drawerOverlay').classList.remove('open'); }

async function init(){
  const tz = await api('/api/timezones');
  const sel = document.getElementById('tzSelect');
  tz.timezones.forEach(t=>{ const o=document.createElement('option'); o.value=t; o.textContent=t; if(t==='UTC') o.selected=true; sel.appendChild(o); });
  const ex = await api('/api/examples');
  const list = document.getElementById('exampleList');
  ex.examples.forEach(e=>{
    const card = document.createElement('div');
    card.className='example-card';
    card.innerHTML = `<div class="d-flex justify-content-between align-items-center mb-1">
      <strong>${e.label}</strong><span class="cat-tag">${e.category}</span></div>
      <div class="mono">${e.expression}</div>
      <div class="text-muted small mt-1">${e.description}</div>`;
    card.onclick = ()=>{
      document.getElementById('cronInput').value = e.expression;
      document.getElementById('cronInput').dispatchEvent(new Event('input'));
      closeDrawer();
      setTimeout(analyze, 350);
    };
    list.appendChild(card);
  });
  setSpan(14);
  analyze();
}
init();
</script>
</body></html>
"""

@app.route("/")
def index():
    return render_template_string(INDEX_HTML)

@app.route("/api/parse", methods=["POST"])
def api_parse():
    data = request.get_json(force=True) or {}
    expr = (data.get("expression") or "").strip()
    tz = data.get("timezone") or "UTC"
    count = min(int(data.get("count") or 10), 50)
    return jsonify(parse_expression(expr, tz, count))

@app.route("/api/validate", methods=["POST"])
def api_validate():
    data = request.get_json(force=True) or {}
    return jsonify(validate_expression((data.get("expression") or "").strip()))

@app.route("/api/next", methods=["POST"])
def api_next():
    data = request.get_json(force=True) or {}
    expr = (data.get("expression") or "").strip()
    tz = data.get("timezone") or "UTC"
    count = min(int(data.get("count") or 10), 50)
    span = int(data.get("span_days") or 14)
    firings = next_firings(expr, tz, count)
    return jsonify({
        "expression": expr, "timezone": tz,
        "next_firings": firings,
        "heatmap": build_heatmap(firings, span)
    })

@app.route("/api/explain", methods=["POST"])
def api_explain():
    data = request.get_json(force=True) or {}
    return jsonify(explain_field(data.get("field"), data.get("value") or ""))

@app.route("/api/examples")
def api_examples():
    return jsonify({"examples":[
        {"id":"ex_01","expression":"0 9 * * 1-5","label":"Every Weekday at 9 AM","category":"business","description":"Classic business-hours trigger"},
        {"id":"ex_02","expression":"*/5 * * * *","label":"Every 5 Minutes","category":"frequent","description":"High-frequency health check"},
        {"id":"ex_03","expression":"0 0 * * *","label":"Daily at Midnight","category":"nightly","description":"Nightly cleanup / rotation"},
        {"id":"ex_04","expression":"0 2 * * 0","label":"Weekly Sunday 2 AM","category":"nightly","description":"Weekly backup window"},
        {"id":"ex_05","expression":"0 0 1 * *","label":"First of Month","category":"monthly","description":"Monthly billing run"},
        {"id":"ex_06","expression":"0 */2 * * *","label":"Every 2 Hours","category":"hourly","description":"Periodic sync job"},
        {"id":"ex_07","expression":"30 8 * * 1","label":"Monday 8:30 AM","category":"business","description":"Weekly team report"},
        {"id":"ex_08","expression":"0 12 1,15 * *","label":"1st & 15th Noon","category":"monthly","description":"Bi-monthly payroll"},
        {"id":"ex_09","expression":"15 14 1 * *","label":"Monthly 2:15 PM","category":"monthly","description":"Monthly invoice"},
        {"id":"ex_10","expression":"0 22 * * 1-5","label":"Weeknights 10 PM","category":"nightly","description":"Nightly weekday batch"},
    ]})

@app.route("/api/timezones")
def api_timezones():
    return jsonify({"timezones":[
        "UTC","America/New_York","America/Chicago","America/Denver","America/Los_Angeles",
        "Europe/London","Europe/Berlin","Europe/Paris","Europe/Moscow",
        "Asia/Tokyo","Asia/Shanghai","Asia/Singapore","Asia/Kolkata","Asia/Dubai",
        "Australia/Sydney","Pacific/Auckland"
    ]})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)