/* app.js — 本地科研工作台前端（原生 JS，无第三方库、无 CDN） */
"use strict";

const EXTRAS = window.RESEARCH_EXTRAS || {};
const state = {
  summary: null,
  runs: [],
  filters: { q: "", study: "", status: "", model: "", dataset: "" },
  selected: new Set(),
  compareIds: []
};

/* ------------------------------------------------------------------ utils */
function esc(s) {
  if (s === null || s === undefined) return "";
  return String(s).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}
function fmt(v, digits = 4) {
  if (v === null || v === undefined || v === "") return "—";
  if (typeof v === "number") {
    if (!isFinite(v)) return "—";
    if (Number.isInteger(v)) return String(v);
    return v.toFixed(Math.min(digits, 6)).replace(/\.?0+$/, "");
  }
  return String(v);
}
function fmtSize(n) {
  if (!n && n !== 0) return "—";
  if (n < 1024) return n + " B";
  if (n < 1048576) return (n / 1024).toFixed(1) + " KB";
  return (n / 1048576).toFixed(2) + " MB";
}
function statusBadge(st) {
  const m = { "已完成": "ok", "已归档": "ok", "进行中": "warn", "待启动": "", "已停止": "warn", "失败": "bad" };
  return `<span class="badge ${m[st] || ""}">${esc(st || "未知")}</span>`;
}
async function api(url) {
  const r = await fetch(url, { cache: "no-store" });
  if (!r.ok) throw new Error("HTTP " + r.status + " " + url);
  return await r.json();
}
function qs(name) {
  const q = new URLSearchParams((location.hash.split("?")[1] || ""));
  return q.get(name) || "";
}
function go(hash) { location.hash = hash; }
function fileUrl(p) { return "file:///" + String(p).replace(/\\/g, "/"); }

/* ------------------------------------------------------------------ mini SVG charts */
function svgLineChart(seriesList, opts = {}) {
  const W = opts.width || 760, H = opts.height || 300;
  const pad = { l: 58, r: 20, t: 26, b: 46 };
  const colors = ["#0f766e", "#d55e00", "#0072b2", "#cc79a7", "#e69f00", "#56b4e9", "#333333"];
  const xs = [], ys = [];
  seriesList.forEach(s => s.points.forEach(p => { xs.push(p.x); ys.push(p.y); }));
  if (!xs.length) return `<div class="muted">无可绘制数据</div>`;
  let xmin = Math.min(...xs), xmax = Math.max(...xs), ymin = Math.min(...ys, 0), ymax = Math.max(...ys);
  if (xmin === xmax) xmax = xmin + 1;
  if (ymin === ymax) ymax = ymin + 1;
  const spanY = ymax - ymin; ymax += spanY * 0.08;
  const sx = x => pad.l + (x - xmin) / (xmax - xmin) * (W - pad.l - pad.r);
  const sy = y => H - pad.b - (y - ymin) / (ymax - ymin) * (H - pad.t - pad.b);
  let g = "";
  const yTicks = 5;
  for (let i = 0; i <= yTicks; i++) {
    const v = ymin + (ymax - ymin) * i / yTicks;
    const y = sy(v);
    g += `<line x1="${pad.l}" y1="${y}" x2="${W - pad.r}" y2="${y}" stroke="#e6eef0" stroke-width="1"/>`;
    g += `<text x="${pad.l - 8}" y="${y + 4}" text-anchor="end" font-size="11" fill="#52636c">${fmt(v, 2)}</text>`;
  }
  const uniqX = [...new Set(xs)].sort((a, b) => a - b);
  uniqX.forEach(x => {
    const px = sx(x);
    g += `<line x1="${px}" y1="${pad.t}" x2="${px}" y2="${H - pad.b}" stroke="#f1f5f6" stroke-width="1"/>`;
    g += `<text x="${px}" y="${H - pad.b + 16}" text-anchor="middle" font-size="11" fill="#52636c">${esc(x)}</text>`;
  });
  g += `<line x1="${pad.l}" y1="${H - pad.b}" x2="${W - pad.r}" y2="${H - pad.b}" stroke="#7f969c" stroke-width="1"/>`;
  g += `<line x1="${pad.l}" y1="${pad.t}" x2="${pad.l}" y2="${H - pad.b}" stroke="#7f969c" stroke-width="1"/>`;
  seriesList.forEach((s, i) => {
    const c = colors[i % colors.length];
    const pts = s.points.map(p => `${sx(p.x)},${sy(p.y)}`).join(" ");
    g += `<polyline points="${pts}" fill="none" stroke="${c}" stroke-width="2"/>`;
    s.points.forEach(p => {
      g += `<circle cx="${sx(p.x)}" cy="${sy(p.y)}" r="3.5" fill="${c}"><title>${esc(s.name)} @ ${esc(p.x)}: ${fmt(p.y, 3)}</title></circle>`;
    });
    const ly = 16 + (i % 2) * 16, lx = pad.l + Math.floor(i / 2) * 240;
    g += `<line x1="${lx}" y1="${ly}" x2="${lx + 18}" y2="${ly}" stroke="${c}" stroke-width="3"/>`;
    g += `<text x="${lx + 24}" y="${ly + 4}" font-size="11.5" fill="#2c4650">${esc(s.name)}</text>`;
  });
  g += `<text x="${pad.l}" y="${H - 6}" font-size="11" fill="#52636c">${esc(opts.xlabel || "x")}</text>`;
  g += `<text x="12" y="${pad.t - 10}" font-size="11" fill="#52636c">${esc(opts.ylabel || "y")}</text>`;
  return `<div class="chart-wrap"><svg class="chart" viewBox="0 0 ${W} ${H}" role="img">${g}</svg></div>`;
}

function svgBarChart(items, opts = {}) {
  const W = opts.width || 760, H = opts.height || 280;
  const pad = { l: 58, r: 20, t: 24, b: 58 };
  if (!items.length) return `<div class="muted">无可绘制数据</div>`;
  const vals = items.map(i => i.value);
  let ymin = 0, ymax = Math.max(...vals) * 1.15 || 1;
  const sy = y => H - pad.b - (y - ymin) / (ymax - ymin) * (H - pad.t - pad.b);
  const slot = (W - pad.l - pad.r) / items.length;
  const bw = Math.min(64, slot * 0.55);
  let g = "";
  for (let i = 0; i <= 4; i++) {
    const v = ymin + (ymax - ymin) * i / 4, y = sy(v);
    g += `<line x1="${pad.l}" y1="${y}" x2="${W - pad.r}" y2="${y}" stroke="#e6eef0"/>`;
    g += `<text x="${pad.l - 8}" y="${y + 4}" text-anchor="end" font-size="11" fill="#52636c">${fmt(v, 1)}</text>`;
  }
  items.forEach((it, i) => {
    const cx = pad.l + slot * (i + 0.5);
    const y = sy(it.value);
    const color = it.color || ["#0f766e", "#d55e00", "#0072b2", "#cc79a7"][i % 4];
    g += `<rect x="${cx - bw / 2}" y="${y}" width="${bw}" height="${Math.max(0, sy(0) - y)}" fill="${color}" rx="3"><title>${esc(it.label)}: ${fmt(it.value, 3)}${esc(opts.unit || "")}</title></rect>`;
    g += `<text x="${cx}" y="${y - 6}" text-anchor="middle" font-size="12" font-weight="600" fill="${color}">${fmt(it.value, 2)}${esc(opts.unit || "")}</text>`;
    const label = String(it.label);
    g += `<text x="${cx}" y="${H - pad.b + 16}" text-anchor="middle" font-size="11.5" fill="#2c4650">${esc(label.slice(0, 16))}</text>`;
    if (label.length > 16) g += `<text x="${cx}" y="${H - pad.b + 30}" text-anchor="middle" font-size="11" fill="#52636c">${esc(label.slice(16, 32))}</text>`;
  });
  g += `<line x1="${pad.l}" y1="${H - pad.b}" x2="${W - pad.r}" y2="${H - pad.b}" stroke="#7f969c"/>`;
  g += `<text x="12" y="${pad.t - 8}" font-size="11" fill="#52636c">${esc(opts.ylabel || "")}</text>`;
  return `<div class="chart-wrap"><svg class="chart" viewBox="0 0 ${W} ${H}" role="img">${g}</svg></div>`;
}

/* ------------------------------------------------------------------ data */
async function loadSummary(force) {
  if (state.summary && !force) return state.summary;
  state.summary = await api("/api/summary");
  state.runs = state.summary.runs || [];
  return state.summary;
}
function findRun(id) { return state.runs.find(r => r.run_id === id); }
function metricOf(r, key) {
  const m = r.metrics || {};
  return (key in m) ? m[key] : undefined;
}

/* ------------------------------------------------------------------ pages */
function pageHome() {
  const s = state.summary, ex = EXTRAS;
  const p = ex.project || {};
  const runs = state.runs;
  const docCnt = (s.docs || []).length, litCnt = (window.__kbCount ?? "…");
  const stats = `
  <div class="stats">
    <div class="stat"><div class="num">${runs.length}</div><div class="lbl">已登记 runs</div></div>
    <div class="stat"><div class="num">${(s.status_count || {})["已完成"] || 0}</div><div class="lbl">已完成</div></div>
    <div class="stat"><div class="num">${(s.figures || []).length}</div><div class="lbl">图件（含 PDF）</div></div>
    <div class="stat"><div class="num">${(s.reports || []).length}</div><div class="lbl">本机报告文件</div></div>
    <div class="stat"><div class="num">${docCnt}</div><div class="lbl">docs 文档</div></div>
    <div class="stat"><div class="num">${litCnt}</div><div class="lbl">文献卡 LIT</div></div>
  </div>`;

  const hero = `
  <div class="card hero">
    <div>
      <h2>${esc(p.name || "科研工作台")}</h2>
      <p class="muted">${esc(p.one_liner || "")}</p>
      <p class="small muted">${esc(p.baseline_note || "")}</p>
    </div>
    <div class="small muted right">
      <div>更新：${esc(p.updated || (s.generated_at || "").slice(0, 10))}</div>
      <div>仓库：<a href="${esc(p.repo || "#")}" target="_blank" rel="noopener noreferrer">${esc(p.repo || "")}</a></div>
      <div>状态页：docs/CURRENT_STATUS.md</div>
    </div>
  </div>`;

  // 关键对照：同一指标 A06_EER_percent 的三组
  const keyIds = [
    ["full_20261218_192605_171039", "完整六类基线"],
    ["holdout_A06_20261218_213743_969255", "留出 A06"],
    ["control_6_20261219_142706_542896", "等量六类对照"]
  ];
  const bars = [];
  keyIds.forEach(([id, label]) => {
    const r = findRun(id);
    if (r) {
      const v = metricOf(r, "A06_EER_percent");
      if (typeof v === "number") bars.push({ label, value: v, color: label.includes("留出") ? "#d55e00" : "#0f766e" });
    }
  });
  const keyChart = bars.length ? `
  <div class="card">
    <h2>关键对照 · A06 分组 EER（%，越低越好）</h2>
    ${svgBarChart(bars, { ylabel: "A06 EER (%)", unit: "%" })}
    <p class="small muted">三组同为第 5 轮、seed 42、dev 集；A06 为看过基线后选定的难例，仅作探索性对照。证据：
    <a href="#/run/full_20261218_192605_171039">完整基线</a> ·
    <a href="#/run/holdout_A06_20261218_213743_969255">留出 A06</a> ·
    <a href="#/run/control_6_20261219_142706_542896">等量六类</a></p>
  </div>` : "";

  const recent = [...runs].sort((a, b) => String(b.updated_at || "").localeCompare(String(a.updated_at || "")) || String(b.run_id).localeCompare(String(a.run_id))).slice(0, 8);
  const recentRows = recent.map(r => `
    <tr>
      <td><a href="#/run/${encodeURIComponent(r.run_id)}" class="mono">${esc(r.run_id)}</a></td>
      <td>${statusBadge(r.status)}</td>
      <td>${esc(r.main_metric || "—")}</td>
      <td class="num">${fmt(r.main_metric_value)}</td>
      <td class="num">${r.seed_count ?? "—"}</td>
      <td class="small muted">${esc((r.updated_at || "").slice(0, 16))}</td>
    </tr>`).join("");

  const todos = (ex.todos || []).map(t => `
    <div class="todo">
      <span class="badge ${t.priority === "高" ? "bad" : t.priority === "中" ? "warn" : ""}">${esc(t.priority)}</span>
      <div style="flex:1">${esc(t.text)} <span class="small muted">· ${esc(t.owner)}</span></div>
      <span class="badge ${t.status === "进行中" ? "teal" : ""}">${esc(t.status)}</span>
    </div>`).join("");

  return hero + stats + keyChart + `
  <div class="two-col">
    <div class="card">
      <h2>最近 runs <a class="small" href="#/runs" style="font-weight:400;margin-left:6px">全部 →</a></h2>
      <table class="grid">
        <thead><tr><th>run-id</th><th>状态</th><th>主指标</th><th class="num">值</th><th class="num">seed</th><th>更新</th></tr></thead>
        <tbody>${recentRows || `<tr><td colspan="6" class="muted">暂无</td></tr>`}</tbody>
      </table>
    </div>
    <div class="card">
      <h2>待办（来自 extras.js）</h2>
      ${todos || `<div class="muted">暂无</div>`}
      <p class="small muted mt8">完整状态见 <a href="#/docs">项目文档 → CURRENT_STATUS.md</a>（本机 D:\\Research\\docs）。</p>
    </div>
  </div>`;
}

function pageTree() {
  const ex = EXTRAS;
  const tree = ex.tree || [];
  function renderNode(n) {
    const runs = (n.runs || []).map(id => `<a class="chip mono" href="#/run/${encodeURIComponent(id)}">${esc(id)}</a>`).join("");
    const children = (n.children || []).map(renderNode).join("");
    return `<li>
      <div class="node-head">
        <span class="node-title">${esc(n.title)}</span>
        ${statusBadge(n.state)}
        ${(n.runs || []).length ? `<span class="small muted">${n.runs.length} 个 run</span>` : ""}
      </div>
      ${n.note ? `<div class="node-note">${esc(n.note)}</div>` : ""}
      ${runs ? `<div class="chips">${runs}</div>` : ""}
      ${children ? `<ul>${children}</ul>` : ""}
    </li>`;
  }
  return `<div class="card">
    <h2>研究节点树 <span class="small muted" style="font-weight:400">（节点来自 dashboard-local/extras.js，run 来自 registry）</span></h2>
    ${tree.length ? `<ul class="tree">${tree.map(renderNode).join("")}</ul>` : `<div class="muted">extras.js 未定义 tree</div>`}
    <p class="small muted mt16">状态含义：已归档＝已有结论/证据且不再改动；进行中＝当前推进；待启动＝计划中。点 run 徽标进入运行详情。</p>
  </div>`;
}

function filteredRuns() {
  const f = state.filters;
  return state.runs.filter(r => {
    if (f.study && r.study !== f.study) return false;
    if (f.status && r.status !== f.status) return false;
    if (f.model && String(r.model || "") !== f.model) return false;
    if (f.dataset && String(r.dataset_name || "") !== f.dataset) return false;
    if (f.q) {
      const hay = [r.run_id, r.hypothesis, r.model, r.dataset_name, r.notes, r.main_metric].join(" ").toLowerCase();
      if (!hay.includes(f.q.toLowerCase())) return false;
    }
    return true;
  });
}

function pageRuns() {
  const f = state.filters;
  const uniq = k => [...new Set(state.runs.map(r => String(r[k] ?? "")).filter(Boolean))].sort();
  const opts = (arr, cur) => `<option value="">全部</option>` + arr.map(v => `<option value="${esc(v)}" ${v === cur ? "selected" : ""}>${esc(v)}</option>`).join("");
  return `<div class="card">
    <h2>实验列表 <span class="small muted" style="font-weight:400">（${state.runs.length} 条；勾选 2–6 条后点“对比所选”）</span></h2>
    <div class="toolbar">
      <input type="search" id="f-q" placeholder="搜索 run-id / 假设 / 模型 / 备注…" value="${esc(f.q)}">
      <select id="f-study">${opts(uniq("study"), f.study)}</select>
      <select id="f-status">${opts(uniq("status"), f.status)}</select>
      <select id="f-model">${opts(uniq("model"), f.model)}</select>
      <select id="f-dataset">${opts(uniq("dataset_name"), f.dataset)}</select>
      <button class="btn" id="btn-compare" ${state.selected.size >= 2 ? "" : "disabled"}>对比所选（${state.selected.size}）</button>
      <button class="btn ghost" id="btn-clear">清空选择</button>
    </div>
    <table class="grid" id="runs-table">
      <thead><tr>
        <th style="width:28px"></th><th>run-id</th><th>study</th><th>模型</th><th>数据集</th>
        <th>主指标</th><th class="num">值</th><th class="num">seeds</th><th>状态</th><th>capture</th><th>更新</th>
      </tr></thead>
      <tbody>${runsRows(filteredRuns())}</tbody>
    </table>
    <p class="small muted mt8">${esc((EXTRAS.page_notes || {}).runs || "")}</p>
  </div>`;
}

function runsRows(list) {
  if (!list.length) return `<tr><td colspan="11" class="muted">无匹配 run</td></tr>`;
  return list.map(r => `
    <tr>
      <td><input type="checkbox" class="pick" value="${esc(r.run_id)}" ${state.selected.has(r.run_id) ? "checked" : ""}></td>
      <td><a class="mono" href="#/run/${encodeURIComponent(r.run_id)}">${esc(r.run_id)}</a>
          ${r.run_type === "analysis" ? `<span class="badge">分析型</span>` : ""}</td>
      <td>${esc(r.study)}</td>
      <td>${esc(r.model || "—")}</td>
      <td>${esc(r.dataset_name || "—")}</td>
      <td class="mono">${esc(r.main_metric || "—")}</td>
      <td class="num">${fmt(r.main_metric_value)}</td>
      <td class="num">${r.seed_count ?? "—"}</td>
      <td>${statusBadge(r.status)}</td>
      <td>${r.has_capture ? `<span class="badge ok">有</span>` : `<span class="badge">无</span>`}</td>
      <td class="small muted nowrap">${esc((r.updated_at || "").slice(0, 10))}</td>
    </tr>`).join("");
}

function bindRunsEvents() {
  const table = document.getElementById("runs-table");
  if (!table) return;
  const rerenderBody = () => { table.querySelector("tbody").innerHTML = runsRows(filteredRuns()); bindPicks(); };
  const q = document.getElementById("f-q");
  q.addEventListener("input", () => { state.filters.q = q.value; rerenderBody(); });
  ["study", "status", "model", "dataset"].forEach(k => {
    const el = document.getElementById("f-" + k);
    el.addEventListener("change", () => { state.filters[k] = el.value; rerenderBody(); });
  });
  function bindPicks() {
    table.querySelectorAll("input.pick").forEach(cb => {
      cb.addEventListener("change", () => {
        if (cb.checked) state.selected.add(cb.value); else state.selected.delete(cb.value);
        const b = document.getElementById("btn-compare");
        b.disabled = state.selected.size < 2;
        b.textContent = `对比所选（${state.selected.size}）`;
      });
    });
  }
  bindPicks();
  document.getElementById("btn-compare").addEventListener("click", () => {
    const ids = [...state.selected].slice(0, 8);
    if (ids.length < 2) return;
    go("#/compare?ids=" + encodeURIComponent(ids.join(",")));
  });
  document.getElementById("btn-clear").addEventListener("click", () => {
    state.selected.clear(); rerenderBody();
    const b = document.getElementById("btn-compare"); b.disabled = true; b.textContent = "对比所选（0）";
  });
}

function kvTable(rows) {
  return `<table class="kv">${rows.map(([k, v]) => `<tr><th>${esc(k)}</th><td>${v}</td></tr>`).join("")}</table>`;
}

async function pageRun(id) {
  let r;
  try { r = await api("/api/run/" + encodeURIComponent(id)); }
  catch (e) { return `<div class="card"><div class="alert bad">无法加载 run：${esc(id)}（${esc(e.message)}）</div><a href="#/runs">← 返回实验列表</a></div>`; }
  const m = r.manifest || {};
  const metrics = m.metrics || {};
  const mkeys = Object.keys(metrics).filter(k => typeof metrics[k] === "number");
  const seedNote = (r.seed_count ?? 1) < 3 ? `<div class="alert warn">当前 seed 数 = ${r.seed_count ?? 1}（&lt; 3）：只能作为单种子预实验，不能报 mean±std 或确认性结论。</div>` : `<div class="alert ok">seed 数 = ${r.seed_count}（≥ 3），可报 mean±std。</div>`;

  // 逐轮曲线
  let epochChart = "";
  const csv = r.metrics_csv || [];
  if (csv.length && ("epoch" in csv[0])) {
    const eerCols = Object.keys(csv[0]).filter(c => /EER/.test(c) && csv.some(row => row[c] !== "" && row[c] !== undefined && !isNaN(Number(row[c]))));
    if (eerCols.length) {
      const series = eerCols.map(c => ({
        name: c,
        points: csv.filter(row => row[c] !== "" && row[c] !== undefined && !isNaN(Number(row[c]))).map(row => ({ x: Number(row.epoch), y: Number(row[c]) }))
      }));
      epochChart = `<div class="card"><h2>逐轮 EER（来自 metrics.csv，原值 %）</h2>${svgLineChart(series, { xlabel: "epoch", ylabel: "EER (%)" })}</div>`;
    }
  }

  const metricRows = mkeys.map(k => `<tr><td class="mono">${esc(k)}</td><td class="num">${fmt(metrics[k], 6)}</td></tr>`).join("") || `<tr><td colspan="2" class="muted">无统一数值指标（分析型 run）</td></tr>`;

  const figs = (r.figures || []).map(f => f.preview
    ? `<div class="fig"><a href="/api/figure?run=${encodeURIComponent(r.run_id)}&name=${encodeURIComponent(f.name)}" target="_blank" rel="noopener"><img src="/api/figure?run=${encodeURIComponent(r.run_id)}&name=${encodeURIComponent(f.name)}" alt="${esc(f.name)}" loading="lazy"></a><div class="cap"><span class="mono">${esc(f.name)}</span> · ${fmtSize(f.size)} · <a href="/api/figure?run=${encodeURIComponent(r.run_id)}&name=${encodeURIComponent(f.name)}" target="_blank">打开原图</a></div></div>`
    : `<div class="fig"><div class="cap"><span class="mono">${esc(f.name)}</span> · ${esc(f.kind)} · ${fmtSize(f.size)}（本机文件，见路径 ${esc(f.path)}）</div></div>`).join("");

  const cap = r.capture;
  const artifacts = cap ? (cap.artifacts || []).map(a => `<tr><td class="mono">${esc(a.path)}</td><td class="num">${fmtSize(a.size)}</td><td class="mono small">${esc(a.sha256)}</td></tr>`).join("") : "";
  const captureHtml = cap ? `
    <div class="card">
      <h2>捕获快照 capture.json</h2>
      ${kvTable([
        ["state", statusBadge(cap.state)],
        ["captured_at", esc(cap.captured_at || "")],
        ["source_dir", `<span class="mono">${esc(cap.source_dir || r.path)}</span>`],
        ["config_file", esc(cap.config_file || "—")],
        ["config_sha256", `<span class="mono small">${esc(cap.config_sha256 || "—")}</span>`],
        ["metrics_sha256", `<span class="mono small">${esc(cap.metrics_sha256 || "—")}</span>`],
        ["checkpoint", cap.checkpoint ? `<span class="mono">${esc(cap.checkpoint)}</span>` : "—"],
        ["checkpoint_sha256", `<span class="mono small">${esc(cap.checkpoint_sha256 || "—")}</span>`],
        ["log_lines", esc(cap.log_lines ?? "—")],
        ["metrics_source", esc(cap.metrics_source || "—")]
      ])}
      ${artifacts ? `<h3>产物 SHA-256（${(cap.artifacts || []).length}）</h3><table class="grid"><thead><tr><th>文件</th><th class="num">大小</th><th>sha256</th></tr></thead><tbody>${artifacts}</tbody></table>` : ""}
    </div>` : `<div class="card"><div class="alert warn">尚无 capture.json：现场未冻结（运行 <span class="mono">workflow.py capture</span>）。</div></div>`;

  return `
  <div class="card">
    <div class="small"><a href="#/runs">← 实验列表</a></div>
    <h2 style="margin-top:6px"><span class="mono">${esc(r.run_id)}</span> ${statusBadge(r.status)} ${r.run_type === "analysis" ? `<span class="badge">分析型</span>` : `<span class="badge teal">训练型</span>`}</h2>
    <p>${esc(m.hypothesis || "")}</p>
    <div class="chips">
      ${r.parent_run ? `<a class="chip" href="#/run/${encodeURIComponent(r.parent_run)}">父 run: ${esc(r.parent_run)}</a>` : ""}
      <span class="chip">study: ${esc(r.study)}</span><span class="chip">task: ${esc(r.task || "—")}</span>
      <span class="chip">model: ${esc(r.model || "—")}</span><span class="chip">dataset: ${esc(r.dataset_name || "—")} ${esc(r.dataset_version || "")}</span>
      <span class="chip">seed: ${esc(r.seed ?? "—")}</span><span class="chip">path: ${esc(r.path)}</span>
    </div>
    ${seedNote}
  </div>

  <div class="two-col">
    <div class="card">
      <h2>指标 metrics${r.main_metric ? ` <span class="small muted" style="font-weight:400">主指标：${esc(r.main_metric)} = ${fmt(r.main_metric_value)}</span>` : ""}</h2>
      <table class="grid"><thead><tr><th>指标键</th><th class="num">值</th></tr></thead><tbody>${metricRows}</tbody></table>
      <p class="small muted mt8">口径见 <span class="mono">docs/RUNS.md §4</span> 与 <span class="mono">agent-kb/params/metric_eer.md</span>。EER 越低越好。</p>
    </div>
    <div class="card">
      <h2>配置与数据划分</h2>
      ${kvTable([
        ["split_protocol", esc(m.split_protocol || "—")],
        ["split_hash", `<span class="mono small">${esc(m.split_hash || "null（未记录）")}</span>`],
        ["sample_rate / duration", esc(`${m.sample_rate ?? "—"} Hz / ${m.duration ?? "—"}`)],
        ["augmentation", esc(m.augmentation ?? "null（未记录）")],
        ["batch / epochs / optimizer", esc(`${m.batch_size ?? "—"} / ${m.epochs ?? "—"} / ${m.optimizer ?? "—"}`)],
        ["lr / loss", esc(`${m.lr ?? "—"} / ${m.loss ?? "—"}`)],
        ["threshold / source", esc(`${m.threshold ?? "—"} / ${m.threshold_source ?? "—"}`)],
        ["pretrained_weights", esc(m.pretrained_weights ?? "—")],
        ["hardware", esc(m.hardware ?? "—")],
        ["code_commit", m.code_commit ? `<span class="mono">${esc(m.code_commit)}</span>` : "null（legacy 未纳入版本管理）"],
        ["config_sha256", `<span class="mono small">${esc(m.config_sha256 || "—")}</span>`]
      ])}
    </div>
  </div>

  ${epochChart}

  <div class="card">
    <h2>图件与 provenance</h2>
    ${figs ? `<div class="figs">${figs}</div>` : `<div class="muted">该 run 暂无图件（运行 <span class="mono">python cases/research/plot_profiles.py ${esc(r.run_id)}</span> 生成）</div>`}
    ${r.provenance ? `<h3>provenance.json</h3><pre class="code">${esc(JSON.stringify(r.provenance, null, 2))}</pre>` : ""}
  </div>

  ${captureHtml}

  <div class="card">
    <h2>备注</h2>
    <pre class="code" style="white-space:pre-wrap">${esc(m.notes || "（空）")}</pre>
  </div>`;
}

async function pageCompare(idsParam) {
  const ids = (idsParam || "").split(",").map(s => s.trim()).filter(Boolean);
  if (ids.length < 2) {
    return `<div class="card"><h2>运行对比</h2><div class="alert warn">请从 <a href="#/runs">实验列表</a> 勾选 2–6 个 run 后点击“对比所选”。</div></div>`;
  }
  let c;
  try { c = await api("/api/compare?ids=" + encodeURIComponent(ids.join(","))); }
  catch (e) { return `<div class="card"><div class="alert bad">对比失败：${esc(e.message)}</div></div>`; }

  const warn = c.warnings.length
    ? `<div class="alert bad">不同 split 警告：${c.warnings.map(esc).join(" ")}</div>`
    : `<div class="alert ok">split 对齐检查通过：所选 run 的 split_protocol 与 split_hash 完全一致，可直接对比。</div>`;
  const missing = c.missing.length ? `<div class="alert warn">未找到：${c.missing.map(esc).join(", ")}</div>` : "";

  const cols = c.columns.map(col => `
    <th>
      <a class="mono" href="#/run/${encodeURIComponent(col.run_id)}">${esc(col.run_id)}</a><br>
      <span class="small muted">${esc(col.model || "")} · seed ${esc(col.seed ?? "—")} · ${esc(col.status || "")}</span>
    </th>`).join("");
  const rows = c.rows.map(row => `
    <tr>
      <td class="mono">${esc(row.metric)}</td>
      ${row.values.map(v => `<td class="num">${fmt(v, 6)}</td>`).join("")}
    </tr>`).join("");
  return `<div class="card">
    <div class="small"><a href="#/runs">← 实验列表</a></div>
    <h2>运行对比（${c.ids.length} 个 run）</h2>
    ${warn}${missing}
    <div class="toolbar mt8"><button class="btn ghost" id="btn-csv">导出 CSV</button></div>
    <table class="grid" id="cmp-table">
      <thead><tr><th style="min-width:180px">指标</th>${cols}</tr></thead>
      <tbody>${rows || `<tr><td colspan="${c.ids.length + 1}" class="muted">无可对比指标</td></tr>`}</tbody>
    </table>
    <p class="small muted mt8">${esc((EXTRAS.page_notes || {}).compare || "")}</p>
  </div>`;
}

function exportCompareCsv(c) {
  const head = ["metric", ...c.ids].map(x => `"${String(x).replace(/"/g, '""')}"`).join(",");
  const lines = c.rows.map(r => [r.metric, ...r.values.map(v => v === null || v === undefined ? "" : v)]
    .map(x => `"${String(x).replace(/"/g, '""')}"`).join(","));
  const blob = new Blob(["\ufeff" + [head, ...lines].join("\r\n")], { type: "text/csv;charset=utf-8" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = "compare_" + c.ids.join("__").slice(0, 120) + ".csv";
  document.body.appendChild(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(a.href), 2000);
}

function pageGallery() {
  const s = state.summary;
  const figs = s.figures || [];
  const reports = s.reports || [];
  const figCards = figs.map(f => {
    const url = `/api/figure?run=${encodeURIComponent(f.run_id)}&name=${encodeURIComponent(f.name)}`;
    if (f.kind === "png" || f.kind === "svg") {
      return `<div class="fig"><a href="${url}" target="_blank" rel="noopener"><img src="${url}" alt="${esc(f.name)}" loading="lazy"></a>
        <div class="cap"><span class="mono">${esc(f.name)}</span><br>run: <a href="#/run/${encodeURIComponent(f.run_id)}">${esc(f.run_id)}</a> · <a href="${url}" target="_blank">原图</a></div></div>`;
    }
    return `<div class="fig"><div class="cap"><span class="mono">${esc(f.name)}</span> (${esc(f.kind)})<br>run: <a href="#/run/${encodeURIComponent(f.run_id)}">${esc(f.run_id)}</a> · 路径 <span class="mono">${esc(f.path)}</span></div></div>`;
  }).join("") || `<div class="muted">暂无图件</div>`;

  const repRows = reports.map(rp => {
    const prev = rp.preview ? `<img src="/api/report?path=${encodeURIComponent(rp.path)}" alt="${esc(rp.name)}" style="max-width:150px;max-height:100px;border:1px solid #dde6e9;border-radius:6px" loading="lazy">` : `<span class="muted">${esc(rp.kind)}</span>`;
    return `<tr><td>${prev}</td><td><span class="mono">${esc(rp.name)}</span><div class="small muted">${esc(rp.dir)}</div></td><td>${esc(rp.kind)}</td><td class="num">${fmtSize(rp.size)}</td><td class="mono small">${esc(rp.path)}</td></tr>`;
  }).join("") || `<tr><td colspan="5" class="muted">暂无报告</td></tr>`;

  return `<div class="card">
    <h2>图表库（${figs.length}）</h2>
    <p class="small muted">${esc((EXTRAS.page_notes || {}).gallery || "")}</p>
    <div class="figs">${figCards}</div>
  </div>
  <div class="card">
    <h2>报告库（${reports.length}，本机只读）</h2>
    <table class="grid"><thead><tr><th>预览</th><th>文件</th><th>类型</th><th class="num">大小</th><th>仓库内路径</th></tr></thead><tbody>${repRows}</tbody></table>
    <p class="small muted mt8">docx / pdf 不在浏览器内渲染，可在本机用对应软件打开：<span class="mono">D:\\Research\\</span> + 路径。</p>
  </div>`;
}

function pageKb() {
  const kb = state.__kb;
  if (!kb) return `<div class="card"><div class="spinner">加载文献库…</div></div>`;
  const lit = kb.literature || [];
  const litCards = lit.map(x => `
    <div class="kb-card">
      <div><span class="id">${esc(x.id)}</span> · <strong>${esc(x.title)}</strong> ${x.status ? `<span class="badge teal">${esc(x.status)}</span>` : ""}</div>
      <div class="small muted">${esc(x.authors || "")} ${x.venue ? "· " + esc(x.venue) : ""} ${x.year ? "· " + esc(x.year) : ""}</div>
      <div class="small">DOI: <span class="mono">${esc(x.doi || "未报告/待核对")}</span> ${x.arxiv ? `· arXiv: <span class="mono">${esc(x.arxiv)}</span>` : ""}</div>
      ${x.related_runs ? `<div class="small">关联 run: ${esc(x.related_runs)}</div>` : ""}
      <div class="small muted">目录：<span class="mono">agent-kb/literature/${esc(x.id)}/</span> ${x.params ? "· params.md ✓" : "· params.md 缺"}</div>
    </div>`).join("") || `<div class="muted">暂无文献卡</div>`;
  const pList = (kb.params || []).map(p => `<div class="todo"><div style="flex:1">${esc(p.title)}</div><span class="mono small muted">${esc(p.name)}</span></div>`).join("") || `<div class="muted">暂无</div>`;
  const nList = (kb.notes || []).map(n => `<div class="todo"><div style="flex:1">${esc(n.title)}</div><span class="mono small muted">${esc(n.name)}</span></div>`).join("") || `<div class="muted">暂无</div>`;
  return `<div class="card">
    <h2>文献卡（${lit.length}）</h2>
    <p class="small muted">${esc((EXTRAS.page_notes || {}).kb || "")}</p>
    ${litCards}
  </div>
  <div class="two-col">
    <div class="card"><h2>参数卡 agent-kb/params/</h2>${pList}</div>
    <div class="card"><h2>研究笔记 agent-kb/notes/</h2>${nList}</div>
  </div>`;
}

function pageLinks() {
  const lk = state.__links;
  if (!lk) return `<div class="card"><div class="spinner">加载本地链接…</div></div>`;
  const groups = {};
  (lk.links || []).forEach(x => { (groups[x.group || "其它"] = groups[x.group || "其它"] || []).push(x); });
  const body = Object.keys(groups).map(g => `
    <h3>${esc(g)}</h3>
    <table class="grid"><thead><tr><th>名称</th><th>类型</th><th>路径</th><th>状态</th><th></th></tr></thead><tbody>
    ${groups[g].map(x => `<tr>
      <td>${esc(x.name)}</td><td>${esc(x.kind || "")}</td>
      <td class="mono small">${esc(x.path)}</td>
      <td>${x.exists ? `<span class="badge ok">存在</span>` : `<span class="badge bad">缺失</span>`}</td>
      <td class="nowrap"><a class="btn ghost" href="${esc(fileUrl(x.path))}" target="_blank" rel="noopener">本机打开</a>
        <button class="btn ghost cp" data-p="${esc(x.path)}">复制路径</button></td>
    </tr>`).join("")}
    </tbody></table>`).join("");
  return `<div class="card">
    <h2>本地链接（白名单）</h2>
    <p class="small muted">${esc((EXTRAS.page_notes || {}).links || "")}</p>
    ${lk.note ? `<p class="small muted">${esc(lk.note)}</p>` : ""}
    ${body || `<div class="muted">links.json 为空</div>`}
    <p class="small muted mt16">允许根目录：${(lk.allowed_roots || []).map(x => `<span class="mono">${esc(x)}</span>`).join(" · ")}</p>
  </div>`;
}

function pageDocs() {
  const docs = state.summary.docs || [];
  const rows = docs.map(d => `<tr><td><strong>${esc(d.title)}</strong></td><td class="mono">docs/${esc(d.name)}</td><td class="num">${fmtSize(d.size)}</td></tr>`).join("");
  return `<div class="card">
    <h2>项目文档（docs/，${docs.length}）</h2>
    <table class="grid"><thead><tr><th>标题（首行）</th><th>文件</th><th class="num">大小</th></tr></thead><tbody>${rows}</tbody></table>
    <p class="small muted mt16">文档为本机 Markdown 文件（<span class="mono">D:\\Research\\docs\\</span>），可用编辑器打开；工作台只读展示清单，不渲染在线文档。</p>
  </div>`;
}

/* ------------------------------------------------------------------ router */
function setActiveNav(route) {
  document.querySelectorAll("#nav a").forEach(a => {
    const r = a.dataset.route;
    const on = (route === r) || (route === "run" && r === "runs") || (route === "compare" && r === "compare");
    a.classList.toggle("active", on);
  });
}

async function route() {
  const raw = (location.hash || "#/home").replace(/^#\/?/, "");
  const [pathPart] = raw.split("?");
  const segs = pathPart.split("/").filter(Boolean);
  const routeName = segs[0] || "home";
  const app = document.getElementById("app");
  setActiveNav(routeName);
  app.innerHTML = `<div class="spinner">加载中…</div>`;
  try {
    await loadSummary(false);
    renderBrand();
    let html = "";
    if (routeName === "home") {
      if (window.__kbCount === undefined) {
        try { const kb0 = await api("/api/kb"); window.__kbCount = (kb0.literature || []).length; } catch (e) { window.__kbCount = 0; }
      }
      html = pageHome();
    }
    else if (routeName === "tree") html = pageTree();
    else if (routeName === "runs") { html = pageRuns(); app.innerHTML = html; bindRunsEvents(); return; }
    else if (routeName === "run") html = await pageRun(decodeURIComponent(segs[1] || ""));
    else if (routeName === "compare") { html = await pageCompare(qs("ids")); app.innerHTML = html; bindCompare(); return; }
    else if (routeName === "gallery") html = pageGallery();
    else if (routeName === "kb") {
      if (!state.__kb) state.__kb = await api("/api/kb");
      window.__kbCount = (state.__kb.literature || []).length;
      html = pageKb();
    }
    else if (routeName === "links") { state.__links = await api("/api/links"); html = pageLinks(); app.innerHTML = html; bindCopy(); return; }
    else if (routeName === "docs") html = pageDocs();
    else html = `<div class="card"><div class="alert warn">未知页面：${esc(routeName)}</div><a href="#/home">回首页</a></div>`;
    app.innerHTML = html;
    if (routeName === "kb") bindCopy();
  } catch (e) {
    app.innerHTML = `<div class="card"><div class="alert bad">加载失败：${esc(e.message)}</div><p class="small muted">请确认工作台后端仍在运行（<span class="mono">python dashboard-local/server.py</span>），以及已执行 <span class="mono">workflow.py sync</span>。</p></div>`;
  }
}

function bindCompare() {
  const b = document.getElementById("btn-csv");
  if (!b) return;
  b.addEventListener("click", async () => {
    const ids = qs("ids").split(",").filter(Boolean);
    const c = await api("/api/compare?ids=" + encodeURIComponent(ids.join(",")));
    exportCompareCsv(c);
  });
}
function bindCopy() {
  document.querySelectorAll("button.cp").forEach(b => {
    b.addEventListener("click", async () => {
      try { await navigator.clipboard.writeText(b.dataset.p); b.textContent = "已复制"; setTimeout(() => b.textContent = "复制路径", 1200); }
      catch (e) { alert("复制失败，请手动选择路径：" + b.dataset.p); }
    });
  });
}
function renderBrand() {
  const s = state.summary, p = (EXTRAS.project || {});
  document.title = (p.name || "科研工作台");
  const meta = document.getElementById("brand-meta");
  if (meta) meta.innerHTML = `runs ${s.count} · 更新 ${esc((p.updated || s.generated_at || "").slice(0, 10))} · <a href="${esc(p.repo || "#")}" target="_blank" rel="noopener noreferrer">GitHub</a>`;
}

window.addEventListener("hashchange", route);
route();