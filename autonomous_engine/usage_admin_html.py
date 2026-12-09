"""
=============================================================================
DATAX-RAY ZERO-CDN READ-ONLY API TOKEN USAGE DASHBOARD (`/admin-usage`)
=============================================================================
Self-contained HTML/CSS/SVG application with ZERO external CDNs, ZERO settings,
ZERO customer data access, and strict read-only telemetry visualization across
Today / 7 Days / 30 Days / Monthly / Custom Date Ranges.
=============================================================================
"""

from __future__ import annotations


def render_usage_admin_html() -> str:
    """Returns the standalone Zero-CDN HTML/SVG Admin Usage Telemetry Console."""
    return """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<meta name="robots" content="noindex,nofollow" />
<title>DataX-Ray | API Token Usage Telemetry (Read-Only)</title>
<style>
  :root {
    --bg: #0b1120;
    --panel: #111827;
    --card: #172033;
    --border: #283548;
    --text: #f8fafc;
    --muted: #94a3b8;
    --accent: #38bdf8;
    --green: #10b981;
    --amber: #f59e0b;
    --purple: #a78bfa;
    --red: #f43f5e;
  }
  * { box-sizing: border-box; margin: 0; padding: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif; }
  body { background: var(--bg); color: var(--text); min-height: 100vh; padding: 24px; }
  .wrap { max-width: 1240px; margin: 0 auto; }
  .login-box { max-width: 460px; margin: 80px auto; background: var(--panel); border: 1px solid var(--border); border-radius: 14px; padding: 30px; box-shadow: 0 20px 50px rgba(0,0,0,0.45); }
  .badge-ro { display: inline-flex; align-items: center; gap: 6px; font-size: 11px; font-weight: 700; letter-spacing: 0.06em; text-transform: uppercase; color: var(--green); background: rgba(16,185,129,0.12); border: 1px solid rgba(16,185,129,0.35); border-radius: 999px; padding: 4px 10px; margin-bottom: 14px; }
  h1 { font-size: 22px; font-weight: 800; letter-spacing: -0.02em; }
  .subtitle { color: var(--muted); font-size: 13px; margin-top: 6px; line-height: 1.45; }
  .field-lbl { display: block; font-size: 12px; font-weight: 600; color: var(--muted); margin: 18px 0 6px; text-transform: uppercase; letter-spacing: 0.05em; }
  .inp { width: 100%; background: var(--bg); border: 1px solid var(--border); color: var(--text); border-radius: 8px; padding: 11px 12px; font-size: 14px; outline: none; }
  .inp:focus { border-color: var(--accent); }
  .btn { cursor: pointer; border: none; border-radius: 8px; font-weight: 700; font-size: 13px; padding: 10px 16px; transition: opacity 0.15s; }
  .btn:hover { opacity: 0.92; }
  .btn-primary { width: 100%; margin-top: 16px; background: linear-gradient(135deg, #0284c7, #2563eb); color: #fff; padding: 12px; font-size: 14px; }
  .btn-ghost { background: var(--card); border: 1px solid var(--border); color: var(--text); }
  .btn-active { background: rgba(56,189,248,0.18); border: 1px solid var(--accent); color: var(--accent); }
  .err { margin-top: 12px; padding: 10px 12px; border-radius: 8px; font-size: 13px; background: rgba(244,63,94,0.14); border: 1px solid rgba(244,63,94,0.4); color: #fecdd3; display: none; }
  .topbar { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 12px; padding-bottom: 18px; border-bottom: 1px solid var(--border); margin-bottom: 22px; }
  .actions { display: flex; gap: 8px; align-items: center; }
  .kpi-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(235px, 1fr)); gap: 14px; margin-bottom: 20px; }
  .kpi-card { background: var(--panel); border: 1px solid var(--border); border-radius: 12px; padding: 18px; }
  .kpi-lbl { font-size: 11px; font-weight: 700; color: var(--muted); text-transform: uppercase; letter-spacing: 0.06em; }
  .kpi-val { font-size: 26px; font-weight: 800; margin-top: 8px; font-variant-numeric: tabular-nums; }
  .kpi-sub { font-size: 12px; color: var(--muted); margin-top: 6px; line-height: 1.4; }
  .filter-bar { background: var(--panel); border: 1px solid var(--border); border-radius: 12px; padding: 14px 16px; margin-bottom: 20px; display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 12px; }
  .preset-group { display: flex; flex-wrap: wrap; gap: 8px; }
  .custom-range { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
  .date-inp { background: var(--bg); border: 1px solid var(--border); color: var(--text); border-radius: 8px; padding: 7px 10px; font-size: 12px; }
  .panel { background: var(--panel); border: 1px solid var(--border); border-radius: 12px; padding: 18px; margin-bottom: 20px; }
  .panel-hdr { display: flex; justify-content: space-between; align-items: center; margin-bottom: 14px; flex-wrap: wrap; gap: 8px; }
  .panel-title { font-size: 15px; font-weight: 700; }
  .legend { display: flex; gap: 14px; font-size: 12px; color: var(--muted); }
  .dot { display: inline-block; width: 10px; height: 10px; border-radius: 3px; margin-right: 5px; }
  .two-col { display: grid; grid-template-columns: repeat(auto-fit, minmax(360px, 1fr)); gap: 18px; }
  table { width: 100%; border-collapse: collapse; font-size: 13px; }
  th, td { padding: 9px 10px; border-bottom: 1px solid var(--border); text-align: left; font-variant-numeric: tabular-nums; }
  th { color: var(--muted); font-size: 11px; text-transform: uppercase; letter-spacing: 0.05em; }
  td.num, th.num { text-align: right; }
  .svg-wrap { position: relative; width: 100%; overflow-x: auto; }
  .tooltip { position: absolute; pointer-events: none; background: #0f172a; border: 1px solid var(--accent); border-radius: 8px; padding: 8px 10px; font-size: 12px; line-height: 1.45; box-shadow: 0 8px 24px rgba(0,0,0,0.5); display: none; z-index: 20; white-space: nowrap; }
  .hidden { display: none !important; }
  .muted-note { color: var(--muted); font-size: 12px; padding: 14px 4px; }
</style>
</head>
<body>
<div class="wrap">
  <div id="loginView" class="login-box">
    <div class="badge-ro">&#x1F512; Read-Only Scope &bull; Zero Settings &bull; Zero Customer Data</div>
    <h1>API Token Usage Console</h1>
    <p class="subtitle">
      Enter your dedicated <code>DATAXRAY_USAGE_VIEWER_KEY</code> to inspect daily, 7-day, 30-day, monthly, and custom-range input/output API token spend.
    </p>
    <form id="loginForm">
      <label class="field-lbl" for="viewerKeyInput">Read-Only Usage Viewer Key</label>
      <input id="viewerKeyInput" class="inp" type="password" autocomplete="current-password" placeholder="dx_usage_ro_..." required />
      <button class="btn btn-primary" type="submit">Unlock Read-Only Dashboard</button>
      <div id="loginErr" class="err"></div>
    </form>
  </div>

  <div id="dashView" class="hidden">
    <div class="topbar">
      <div>
        <div class="badge-ro">&#x1F6E1;&#xFE0F; Read-Only Viewer Session &bull; Zero Control Plane Access</div>
        <h1>API Key Token &amp; Cost Telemetry</h1>
        <div id="rangeSubtitle" class="subtitle">UTC daily &amp; monthly API token ledger across configured keys.</div>
      </div>
      <div class="actions">
        <button id="refreshBtn" class="btn btn-ghost" type="button">&#x21BB; Refresh</button>
        <button id="logoutBtn" class="btn btn-ghost" type="button">&#x1F512; Lock / Logout</button>
      </div>
    </div>

    <div class="kpi-grid">
      <div class="kpi-card">
        <div class="kpi-lbl">Today (UTC)</div>
        <div id="kpiTodayVal" class="kpi-val">-</div>
        <div id="kpiTodaySub" class="kpi-sub">-</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-lbl">Last 7 Days</div>
        <div id="kpi7dVal" class="kpi-val">-</div>
        <div id="kpi7dSub" class="kpi-sub">-</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-lbl">This Month</div>
        <div id="kpiMonthVal" class="kpi-val">-</div>
        <div id="kpiMonthSub" class="kpi-sub">-</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-lbl">All-Time Total</div>
        <div id="kpiAllVal" class="kpi-val">-</div>
        <div id="kpiAllSub" class="kpi-sub">-</div>
      </div>
    </div>

    <div class="filter-bar">
      <div class="preset-group" id="presetGroup">
        <button class="btn btn-ghost" data-preset="today" type="button">Today</button>
        <button class="btn btn-ghost btn-active" data-preset="7d" type="button">Last 7 Days</button>
        <button class="btn btn-ghost" data-preset="30d" type="button">Last 30 Days</button>
        <button class="btn btn-ghost" data-preset="month" type="button">This Month</button>
        <button class="btn btn-ghost" data-preset="all" type="button">All Time</button>
      </div>
      <div class="custom-range">
        <input id="startDate" class="date-inp" type="date" aria-label="Start date" />
        <span style="color:var(--muted);font-size:12px;">to</span>
        <input id="endDate" class="date-inp" type="date" aria-label="End date" />
        <button id="applyCustomBtn" class="btn btn-ghost" type="button">Apply Date Range</button>
      </div>
    </div>

    <div class="panel">
      <div class="panel-hdr">
        <div>
          <div class="panel-title">Daily Input vs Output Tokens (Stacked UTC Timeline)</div>
          <div id="selectedTotalsText" class="subtitle">-</div>
        </div>
        <div class="legend">
          <span><span class="dot" style="background:var(--accent);"></span>Input (Prompt)</span>
          <span><span class="dot" style="background:var(--amber);"></span>Output + Thinking</span>
        </div>
      </div>
      <div class="svg-wrap" id="chartWrap">
        <svg id="dailySvg" width="1160" height="260" viewBox="0 0 1160 260" role="img" aria-label="Daily API Token Usage Chart"></svg>
        <div id="chartTip" class="tooltip"></div>
      </div>
    </div>

    <div class="two-col">
      <div class="panel">
        <div class="panel-hdr"><div class="panel-title">Date-Wise Daily Breakdown</div></div>
        <div id="dailyTableWrap"></div>
      </div>
      <div class="panel">
        <div class="panel-hdr"><div class="panel-title">Monthly Breakdown</div></div>
        <div id="monthlyTableWrap"></div>
      </div>
    </div>

    <div class="two-col">
      <div class="panel">
        <div class="panel-hdr"><div class="panel-title">Usage by Provider &amp; Model</div></div>
        <div id="modelTableWrap"></div>
      </div>
      <div class="panel">
        <div class="panel-hdr"><div class="panel-title">Usage by API Key Slot (Redacted)</div></div>
        <div id="slotTableWrap"></div>
      </div>
    </div>
  </div>
</div>

<script>
(function() {
  const loginView = document.getElementById("loginView");
  const dashView = document.getElementById("dashView");
  const loginForm = document.getElementById("loginForm");
  const viewerKeyInput = document.getElementById("viewerKeyInput");
  const loginErr = document.getElementById("loginErr");
  const presetGroup = document.getElementById("presetGroup");
  const startInp = document.getElementById("startDate");
  const endInp = document.getElementById("endDate");
  let currentPreset = "7d";

  function escHtml(s) {
    return String(s ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function fmtInt(n) { return Number(n || 0).toLocaleString("en-US"); }
  function fmtUsd(n) { return "$" + Number(n || 0).toFixed(4); }
  function fmtInr(n) { return "&#x20B9;" + Number(n || 0).toFixed(2); }

  function showErr(msg) {
    loginErr.textContent = msg;
    loginErr.style.display = "block";
  }

  function setActivePresetBtn(preset) {
    presetGroup.querySelectorAll("button[data-preset]").forEach(btn => {
      btn.classList.toggle("btn-active", btn.getAttribute("data-preset") === preset);
    });
  }

  function renderCard(valId, subId, bucket) {
    const b = bucket || {};
    document.getElementById(valId).textContent = fmtInt(b.total_tokens) + " tok";
    document.getElementById(subId).innerHTML =
      "In: <strong>" + fmtInt(b.prompt_tokens) + "</strong> &bull; Out: <strong>" +
      fmtInt((b.output_tokens || 0) + (b.thoughts_tokens || 0)) + "</strong><br>" +
      fmtInt(b.calls) + " calls &bull; " + fmtUsd(b.cost_usd) + " (" + fmtInr(b.cost_inr) + ")";
  }

  function renderSvgChart(series) {
    const svg = document.getElementById("dailySvg");
    const tip = document.getElementById("chartTip");
    const rows = Array.isArray(series) ? series : [];
    const W = 1160, H = 260, padL = 56, padR = 20, padT = 18, padB = 34;
    const plotW = W - padL - padR, plotH = H - padT - padB;
    if (!rows.length) {
      svg.innerHTML = '<text x="580" y="130" fill="#94a3b8" text-anchor="middle" font-size="13">No token telemetry recorded yet.</text>';
      return;
    }
    const maxTok = Math.max(10, ...rows.map(r => Number(r.total_tokens || 0)));
    const barGap = 4;
    const barW = Math.max(4, Math.min(34, (plotW / rows.length) - barGap));
    let out = "";
    for (let g = 0; g <= 4; g++) {
      const y = padT + (plotH * g / 4);
      const tickVal = Math.round(maxTok * (1 - g / 4));
      out += `<line x1="${padL}" y1="${y}" x2="${W - padR}" y2="${y}" stroke="#233044" stroke-dasharray="3,3" />`;
      out += `<text x="${padL - 8}" y="${y + 4}" fill="#94a3b8" font-size="10" text-anchor="end">${fmtInt(tickVal)}</text>`;
    }
    const step = plotW / rows.length;
    rows.forEach((r, idx) => {
      const x = padL + idx * step + (step - barW) / 2;
      const inTok = Number(r.prompt_tokens || 0);
      const outTok = Number(r.output_tokens || 0) + Number(r.thoughts_tokens || 0);
      const tot = Number(r.total_tokens || (inTok + outTok));
      const totH = Math.max(tot > 0 ? 2 : 0, (tot / maxTok) * plotH);
      const inH = tot > 0 ? (inTok / tot) * totH : 0;
      const outH = Math.max(0, totH - inH);
      const yBase = padT + plotH;
      const yIn = yBase - inH;
      const yOut = yIn - outH;
      out += `<g class="bar-grp" data-idx="${idx}">`;
      if (inH > 0) out += `<rect x="${x}" y="${yIn}" width="${barW}" height="${inH}" fill="#38bdf8" rx="2" />`;
      if (outH > 0) out += `<rect x="${x}" y="${yOut}" width="${barW}" height="${outH}" fill="#f59e0b" rx="2" />`;
      out += `<rect x="${x - 2}" y="${padT}" width="${barW + 4}" height="${plotH}" fill="transparent" />`;
      out += `</g>`;
      if (rows.length <= 16 || idx === 0 || idx === rows.length - 1 || idx % Math.ceil(rows.length / 8) === 0) {
        out += `<text x="${x + barW / 2}" y="${H - 10}" fill="#94a3b8" font-size="10" text-anchor="middle">${escHtml(String(r.usage_date).slice(5))}</text>`;
      }
    });
    svg.innerHTML = out;
    svg.querySelectorAll(".bar-grp").forEach(el => {
      el.addEventListener("mousemove", ev => {
        const r = rows[Number(el.getAttribute("data-idx"))];
        if (!r) return;
        tip.innerHTML =
          "<strong>" + escHtml(r.usage_date) + "</strong><br>" +
          "Calls: " + fmtInt(r.calls) + "<br>" +
          "Input: " + fmtInt(r.prompt_tokens) + "<br>" +
          "Output+Thoughts: " + fmtInt(Number(r.output_tokens || 0) + Number(r.thoughts_tokens || 0)) + "<br>" +
          "Total: <strong>" + fmtInt(r.total_tokens) + "</strong> &bull; " + fmtUsd(r.cost_usd);
        tip.style.display = "block";
        const rect = document.getElementById("chartWrap").getBoundingClientRect();
        tip.style.left = Math.min(rect.width - 210, Math.max(8, ev.clientX - rect.left + 12)) + "px";
        tip.style.top = Math.max(6, ev.clientY - rect.top - 10) + "px";
      });
      el.addEventListener("mouseleave", () => { tip.style.display = "none"; });
    });
  }

  function renderTable(targetId, headers, rowsHtml, emptyMsg) {
    const el = document.getElementById(targetId);
    if (!rowsHtml) {
      el.innerHTML = '<div class="muted-note">' + escHtml(emptyMsg) + '</div>';
      return;
    }
    el.innerHTML = '<table><thead><tr>' + headers.map(h => h).join("") + '</tr></thead><tbody>' + rowsHtml + '</tbody></table>';
  }

  function renderDashboard(data) {
    renderCard("kpiTodayVal", "kpiTodaySub", data.quick_cards.today);
    renderCard("kpi7dVal", "kpi7dSub", data.quick_cards.last_7_days);
    renderCard("kpiMonthVal", "kpiMonthSub", data.quick_cards.this_month);
    renderCard("kpiAllVal", "kpiAllSub", data.quick_cards.all_time);

    const ar = data.active_range || {};
    if (ar.start_date && ar.end_date) {
      startInp.value = ar.start_date;
      endInp.value = ar.end_date;
      document.getElementById("rangeSubtitle").textContent = "Showing UTC date window: " + ar.start_date + " to " + ar.end_date;
    } else {
      document.getElementById("rangeSubtitle").textContent = "Showing full recorded UTC history";
    }
    setActivePresetBtn(ar.preset || currentPreset);

    const sel = data.selected_totals || {};
    document.getElementById("selectedTotalsText").innerHTML =
      "Window Total: <strong>" + fmtInt(sel.total_tokens) + "</strong> tokens (" +
      fmtInt(sel.prompt_tokens) + " in / " + fmtInt((sel.output_tokens || 0) + (sel.thoughts_tokens || 0)) +
      " out) &bull; " + fmtInt(sel.calls) + " calls &bull; " + fmtUsd(sel.cost_usd) + " (" + fmtInr(sel.cost_inr) + ")";

    renderSvgChart(data.daily_series || []);

    const dailyDesc = (data.daily_series || []).slice().reverse().filter(r => r.calls > 0 || (data.daily_series || []).length <= 31);
    renderTable(
      "dailyTableWrap",
      ["<th>Date (UTC)</th>", '<th class="num">Calls</th>', '<th class="num">Input</th>', '<th class="num">Output</th>', '<th class="num">Cost USD</th>'],
      dailyDesc.map(r =>
        `<tr><td>${escHtml(r.usage_date)}</td><td class="num">${fmtInt(r.calls)}</td><td class="num">${fmtInt(r.prompt_tokens)}</td><td class="num">${fmtInt((r.output_tokens || 0) + (r.thoughts_tokens || 0))}</td><td class="num">${fmtUsd(r.cost_usd)}</td></tr>`
      ).join(""),
      "No daily records in this window."
    );

    renderTable(
      "monthlyTableWrap",
      ["<th>Month</th>", '<th class="num">Calls</th>', '<th class="num">Input</th>', '<th class="num">Output</th>', '<th class="num">Cost USD</th>'],
      (data.monthly_series || []).map(r =>
        `<tr><td>${escHtml(r.usage_month)}</td><td class="num">${fmtInt(r.calls)}</td><td class="num">${fmtInt(r.prompt_tokens)}</td><td class="num">${fmtInt((r.output_tokens || 0) + (r.thoughts_tokens || 0))}</td><td class="num">${fmtUsd(r.cost_usd)}</td></tr>`
      ).join(""),
      "No monthly totals recorded yet."
    );

    renderTable(
      "modelTableWrap",
      ["<th>Provider / Model</th>", '<th class="num">Calls</th>', '<th class="num">Total Tokens</th>', '<th class="num">Cost USD</th>'],
      (data.by_model || []).map(r =>
        `<tr><td>${escHtml(r.provider + " / " + r.model)}</td><td class="num">${fmtInt(r.calls)}</td><td class="num">${fmtInt(r.total_tokens)}</td><td class="num">${fmtUsd(r.cost_usd)}</td></tr>`
      ).join(""),
      "No model calls recorded in this window."
    );

    renderTable(
      "slotTableWrap",
      ["<th>Key Slot</th>", '<th class="num">Calls</th>', '<th class="num">Total Tokens</th>', '<th class="num">Cost INR</th>'],
      (data.by_key_slot || []).map(r =>
        `<tr><td><code>${escHtml(r.key_slot)}</code></td><td class="num">${fmtInt(r.calls)}</td><td class="num">${fmtInt(r.total_tokens)}</td><td class="num">${fmtInr(r.cost_inr)}</td></tr>`
      ).join(""),
      "No key-slot activity in this window."
    );
  }

  async function loadSummary(preset, sDate, eDate) {
    currentPreset = preset || "7d";
    const qs = new URLSearchParams({ preset: currentPreset });
    if (currentPreset === "custom" && sDate && eDate) {
      qs.set("start_date", sDate);
      qs.set("end_date", eDate);
    }
    const res = await fetch("/api/v1/usage-admin/summary?" + qs.toString(), { credentials: "same-origin" });
    if (res.status === 401 || res.status === 403) {
      dashView.classList.add("hidden");
      loginView.classList.remove("hidden");
      return false;
    }
    const data = await res.json();
    if (!res.ok) {
      alert(data.detail || "Unable to fetch usage telemetry.");
      return false;
    }
    loginView.classList.add("hidden");
    dashView.classList.remove("hidden");
    renderDashboard(data);
    return true;
  }

  loginForm.addEventListener("submit", async ev => {
    ev.preventDefault();
    loginErr.style.display = "none";
    const viewerKey = viewerKeyInput.value.trim();
    const res = await fetch("/api/v1/usage-admin/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      credentials: "same-origin",
      body: JSON.stringify({ viewer_key: viewerKey }),
    });
    const body = await res.json().catch(() => ({}));
    if (!res.ok) {
      showErr(body.detail || "Invalid usage viewer key.");
      return;
    }
    viewerKeyInput.value = "";
    await loadSummary(currentPreset);
  });

  presetGroup.addEventListener("click", ev => {
    const btn = ev.target.closest("button[data-preset]");
    if (!btn) return;
    loadSummary(btn.getAttribute("data-preset"));
  });

  document.getElementById("applyCustomBtn").addEventListener("click", () => {
    if (!startInp.value || !endInp.value) return;
    loadSummary("custom", startInp.value, endInp.value);
  });

  document.getElementById("refreshBtn").addEventListener("click", () => {
    loadSummary(currentPreset, startInp.value, endInp.value);
  });

  document.getElementById("logoutBtn").addEventListener("click", async () => {
    await fetch("/api/v1/usage-admin/logout", { method: "POST", credentials: "same-origin" });
    dashView.classList.add("hidden");
    loginView.classList.remove("hidden");
  });

  // Check if already authenticated via existing HttpOnly cookie
  loadSummary("7d");
})();
</script>
</body>
</html>
"""
