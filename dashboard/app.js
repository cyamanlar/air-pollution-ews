// Map dashboard for the Istanbul air pollution forecast (step 8).
// Reads data/forecasts.json, written by pipeline/export_dashboard.py.
"use strict";

const POL_NAMES = { pm25: "PM2.5", pm10: "PM10", no2: "NO2", o3: "O3 (8 h)" };
const LEVEL_NAMES = ["Low", "Moderate", "High", "Very high"];
const LEVEL_VARS = ["--good", "--warning", "--serious", "--critical"];
const LEVEL_ICONS = ["●", "▲", "◆", "✖"];
const METHOD_NAMES = { model: "gradient boosting model", persistence: "persistence baseline", "raw CAMS": "raw CAMS baseline", "CAMS bias corrected": "CAMS with 30 day bias correction", "CAMS Kalman filter": "CAMS with Kalman filter bias correction", "linear MOS": "linear correction of CAMS (MOS)" };
// Draft messages, pending clinical review (docs/07-alert-rules.md, section 4).
const MESSAGES = [
  "Air quality is expected to be good. Enjoy your usual activities.",
  "Air pollution is expected to be above the WHO guideline level. If you notice symptoms, consider cutting down on hard exercise outdoors. Keep following your usual treatment plan.",
  "Air pollution is expected to be high. Consider cutting down on physical activity, especially outdoors, if you notice symptoms. Plan outdoor tasks for times and places with less traffic. Keep your reliever medicine with you and follow the action plan from your doctor or nurse. If your breathing gets much worse, or your reliever does not help, get medical help at once (call 112).",
  "Air pollution is expected to be very high. Cut down on physical activity outdoors. Stay away from busy roads where you can. Keep your reliever medicine with you and follow your action plan. If your breathing gets much worse, or your reliever does not help, get medical help at once (call 112).",
];

const css = (name) => getComputedStyle(document.querySelector(".viz-root")).getPropertyValue(name).trim();
const levelColor = (lv) => (lv === null || lv === undefined ? css("--none") : css(LEVEL_VARS[lv]));
const fmt = (v) => (v === null || v === undefined ? "–" : v.toFixed(0));
const fmtDate = (s) => new Date(s + "T12:00:00Z").toLocaleDateString("en-GB", { weekday: "short", day: "numeric", month: "short", year: "numeric", timeZone: "UTC" });

let DATA, map, districtLayer, stationLayer;
const state = { day: 0, lead: "1", pol: "no2", station: null };
const el = (id) => document.getElementById(id);

function levelOf(value, pol) {
  if (value === null || value === undefined) return null;
  const t = DATA.levels.thresholds[pol];
  let lv = 0;
  for (const limit of t) if (value > limit) lv += 1;
  return lv;
}

function pill(lv, prefix) {
  if (lv === null || lv === undefined) return `<span class="pill" style="background:${css("--none")}">no data</span>`;
  const cls = lv === 1 ? "pill l1" : "pill";
  return `<span class="${cls}" style="background:${levelColor(lv)}"><span class="icon" aria-hidden="true">${LEVEL_ICONS[lv]}</span>${prefix || ""}${LEVEL_NAMES[lv]}</span>`;
}

function districtCentre(name) {
  const st = DATA.stations.filter((s) => s.district === name);
  return [st.reduce((a, s) => a + s.lat, 0) / st.length, st.reduce((a, s) => a + s.lon, 0) / st.length];
}

function seriesAt(station, pol, lead, i) {
  const s = station.series[pol] && station.series[pol][lead];
  if (!s) return null;
  return { obs: s.obs[i], fc: s.forecast[i], lo: s.lower[i], hi: s.upper[i], method: s.method };
}

// worst forecast pollutant of a district on a day (for the message)
function driver(district, i) {
  let best = null;
  for (const st of DATA.stations.filter((s) => s.district === district)) {
    for (const pol of Object.keys(st.series)) {
      const v = seriesAt(st, pol, state.lead, i);
      const lv = v ? levelOf(v.fc, pol) : null;
      if (lv !== null && (!best || lv > best.lv)) best = { lv, pol, station: st.name };
    }
  }
  return best;
}

function initMap() {
  map = L.map("map", { scrollWheelZoom: false }).setView([41.06, 29.03], 11);
  L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxZoom: 18,
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
  }).addTo(map);
  districtLayer = L.layerGroup().addTo(map);
  stationLayer = L.layerGroup().addTo(map);
}

function drawMap() {
  districtLayer.clearLayers();
  stationLayer.clearLayers();
  const i = state.day;
  for (const [name, leads] of Object.entries(DATA.districts)) {
    const lv = leads[state.lead].level_forecast[i];
    L.circleMarker(districtCentre(name), {
      radius: 34, color: css("--surface-1"), weight: 2, fillColor: levelColor(lv), fillOpacity: 0.35,
    }).bindTooltip(`${name}: ${lv === null ? "no data" : LEVEL_NAMES[lv]} (forecast)`, { permanent: true, direction: "top", offset: [0, -30] })
      .addTo(districtLayer);
  }
  for (const st of DATA.stations) {
    const v = seriesAt(st, state.pol, state.lead, i);
    const lv = v ? levelOf(v.fc, state.pol) : null;
    const m = L.circleMarker([st.lat, st.lon], {
      radius: 8, color: css("--surface-1"), weight: 2, fillColor: levelColor(lv), fillOpacity: 1,
    });
    const where = st.approximate_location ? "<br><em>Approximate location</em>" : "";
    const body = v
      ? `${POL_NAMES[state.pol]} forecast ${fmt(v.fc)} µg/m³` + (v.lo !== null ? ` (80 %: ${fmt(v.lo)} to ${fmt(v.hi)})` : "") +
        `<br>Measured ${fmt(v.obs)} µg/m³<br>Source: ${METHOD_NAMES[v.method] || v.method}`
      : `${POL_NAMES[state.pol]} not measured here`;
    m.bindPopup(`<strong>${st.name}</strong><br>${st.network}${where}<br>${body}`);
    m.on("click", () => { state.station = st.name; el("stationSelect").value = st.name; drawChart(); });
    m.addTo(stationLayer);
  }
}

function drawPanel() {
  const i = state.day;
  const leadText = state.lead === "1" ? "tomorrow" : "the day after tomorrow";
  const issue = new Date(DATA.days[i] + "T12:00:00Z");
  issue.setUTCDate(issue.getUTCDate() - Number(state.lead));
  let html = `<p class="meta">Forecast for <strong>${fmtDate(DATA.days[i])}</strong>, issued ${fmtDate(issue.toISOString().slice(0, 10))} for ${leadText}.</p>`;
  for (const [name, leads] of Object.entries(DATA.districts)) {
    const d = leads[state.lead];
    const lv = d.level_forecast[i], obs = d.level_observed[i], up = d.level_upper[i];
    const drv = driver(name, i);
    html += `<div class="district"><h3>${name} ${pill(lv)}</h3>`;
    if (lv !== null) {
      html += `<p class="msg">${MESSAGES[lv]}</p>`;
      if (drv && lv > 0) html += `<p class="meta">Main pollutant: ${POL_NAMES[drv.pol]} at ${drv.station}.</p>`;
      if (up !== null && up > lv) html += `<p class="meta">Possible: ${LEVEL_NAMES[up]} (upper end of the 80 % range).</p>`;
    }
    html += `<p class="meta">Measured level that day: ${obs === null ? "no data" : LEVEL_NAMES[obs]}</p>`;
    html += `<p class="draft">Draft, pending clinical review.</p></div>`;
  }
  // station table for the selected day
  html += `<table aria-label="Station forecasts"><thead><tr><th>Station</th><th>Pollutant</th><th>Forecast</th><th>Measured</th></tr></thead><tbody>`;
  for (const st of DATA.stations) {
    for (const pol of Object.keys(POL_NAMES)) {
      const v = seriesAt(st, pol, state.lead, i);
      if (!v) continue;
      html += `<tr><td>${st.name}</td><td>${POL_NAMES[pol]}</td><td>${fmt(v.fc)}</td><td>${fmt(v.obs)}</td></tr>`;
    }
  }
  html += `</tbody></table><p class="meta">µg/m³, daily mean (O3: highest 8 hour mean).</p>`;
  el("panel").innerHTML = html;
}

function drawChart() {
  const st = DATA.stations.find((s) => s.name === state.station);
  const s = st.series[state.pol] && st.series[state.pol][state.lead];
  el("chartTitle").textContent = `${POL_NAMES[state.pol]} at ${st.name}, forecast ${state.lead === "1" ? "+1 day" : "+2 days"}`;
  const wrap = el("chart");
  if (!s) {
    wrap.innerHTML = `<p class="meta">${POL_NAMES[state.pol]} is not measured at this station. Pick another pollutant or station.</p>`;
    el("legend").innerHTML = "";
    el("tableWrap").innerHTML = "";
    return;
  }
  el("legend").innerHTML =
    `<span><i class="swatch-line" style="background:${css("--series-obs")}"></i>Measured</span>` +
    `<span><i class="swatch-line" style="background:${css("--series-fc")}"></i>Forecast (${METHOD_NAMES[s.method] || s.method})</span>` +
    (s.lower.some((v) => v !== null) ? `<span><i class="swatch-band"></i>80 % range</span>` : "");

  const W = wrap.clientWidth || 800, H = 260, m = { l: 40, r: 96, t: 10, b: 24 };
  const n = DATA.days.length;
  const vals = [...s.obs, ...s.forecast, ...s.upper].filter((v) => v !== null);
  const thr = DATA.levels.thresholds[state.pol];
  const ymax = Math.max(thr[0] * 1.2, ...vals) * 1.05;
  const x = (i) => m.l + (i / (n - 1)) * (W - m.l - m.r);
  const y = (v) => H - m.b - (v / ymax) * (H - m.t - m.b);
  const path = (arr) => {
    let d = "", pen = false;
    arr.forEach((v, i) => { if (v === null) { pen = false; return; } d += `${pen ? "L" : "M"}${x(i).toFixed(1)},${y(v).toFixed(1)}`; pen = true; });
    return d;
  };
  let band = "";
  let seg = [];
  const flush = () => {
    if (seg.length > 1) {
      band += `<path d="M${seg.map((i) => `${x(i).toFixed(1)},${y(s.upper[i]).toFixed(1)}`).join("L")}L${seg.slice().reverse().map((i) => `${x(i).toFixed(1)},${y(s.lower[i]).toFixed(1)}`).join("L")}Z" fill="${css("--band")}" stroke="none"/>`;
    }
    seg = [];
  };
  s.upper.forEach((v, i) => { if (v === null || s.lower[i] === null) flush(); else seg.push(i); });
  flush();

  // gridlines and axis ticks
  let grid = "";
  const step = ymax > 150 ? 50 : ymax > 60 ? 20 : 10;
  for (let v = 0; v <= ymax; v += step) {
    grid += `<line x1="${m.l}" x2="${W - m.r}" y1="${y(v)}" y2="${y(v)}" stroke="${css(v === 0 ? "--axis" : "--grid")}" stroke-width="1"/>`;
    grid += `<text x="${m.l - 6}" y="${y(v) + 4}" text-anchor="end" font-size="11" fill="${css("--text-secondary")}">${v}</text>`;
  }
  // month ticks
  DATA.days.forEach((d, i) => {
    if (d.endsWith("-01")) {
      const label = new Date(d + "T12:00:00Z").toLocaleDateString("en-GB", { month: "short", timeZone: "UTC" });
      grid += `<text x="${x(i)}" y="${H - 6}" font-size="11" fill="${css("--text-secondary")}">${label}</text>`;
    }
  });
  // alert thresholds (level 1 and 2) as labelled hairlines
  let thrLines = "";
  thr.slice(0, 2).forEach((t, k) => {
    if (t < ymax) {
      thrLines += `<line x1="${m.l}" x2="${W - m.r}" y1="${y(t)}" y2="${y(t)}" stroke="${css(LEVEL_VARS[k + 1])}" stroke-width="1" stroke-dasharray="4 3"/>`;
      thrLines += `<text x="${W - m.r + 4}" y="${y(t) + 4}" font-size="11" fill="${css("--text-secondary")}">${LEVEL_NAMES[k + 1]} &gt;${t}</text>`;
    }
  });
  const cx = x(state.day);
  wrap.innerHTML = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${el("chartTitle").textContent}">
    ${grid}${band}${thrLines}
    <path d="${path(s.obs)}" fill="none" stroke="${css("--series-obs")}" stroke-width="2"/>
    <path d="${path(s.forecast)}" fill="none" stroke="${css("--series-fc")}" stroke-width="2"/>
    <line id="dayLine" x1="${cx}" x2="${cx}" y1="${m.t}" y2="${H - m.b}" stroke="${css("--text-primary")}" stroke-width="1"/>
    <line id="hoverLine" x1="0" x2="0" y1="${m.t}" y2="${H - m.b}" stroke="${css("--text-secondary")}" stroke-width="1" visibility="hidden"/>
    <rect id="hit" x="${m.l}" y="${m.t}" width="${W - m.l - m.r}" height="${H - m.t - m.b}" fill="transparent"/>
  </svg><div class="tip" id="tip"></div>`;

  const svg = wrap.querySelector("svg"), tip = el("tip"), hl = el("hoverLine");
  const idxAt = (evt) => {
    const r = svg.getBoundingClientRect();
    const px = ((evt.clientX - r.left) / r.width) * W;
    return Math.max(0, Math.min(n - 1, Math.round(((px - m.l) / (W - m.l - m.r)) * (n - 1))));
  };
  el("hit").addEventListener("mousemove", (evt) => {
    const i = idxAt(evt);
    hl.setAttribute("x1", x(i)); hl.setAttribute("x2", x(i)); hl.setAttribute("visibility", "visible");
    const range = s.lower[i] !== null ? `<br>80 % range ${fmt(s.lower[i])} to ${fmt(s.upper[i])}` : "";
    tip.innerHTML = `<strong>${fmtDate(DATA.days[i])}</strong><br>Measured ${fmt(s.obs[i])}<br>Forecast ${fmt(s.forecast[i])}${range}`;
    const r = svg.getBoundingClientRect();
    const left = evt.clientX - r.left + 12;
    tip.style.left = `${Math.min(left, r.width - 170)}px`;
    tip.style.top = "8px";
    tip.style.display = "block";
  });
  el("hit").addEventListener("mouseleave", () => { tip.style.display = "none"; hl.setAttribute("visibility", "hidden"); });
  el("hit").addEventListener("click", (evt) => setDay(idxAt(evt)));

  // table view
  let t = `<table><thead><tr><th>Day</th><th>Measured</th><th>Forecast</th><th>80 % range</th></tr></thead><tbody>`;
  DATA.days.forEach((d, i) => {
    if (s.obs[i] === null && s.forecast[i] === null) return;
    const range = s.lower[i] !== null ? `${fmt(s.lower[i])} to ${fmt(s.upper[i])}` : "–";
    t += `<tr><td>${d}</td><td>${fmt(s.obs[i])}</td><td>${fmt(s.forecast[i])}</td><td>${range}</td></tr>`;
  });
  el("tableWrap").innerHTML = t + "</tbody></table>";
}

function setDay(i) {
  state.day = i;
  el("dateSlider").value = i;
  el("dateInput").value = DATA.days[i];
  render();
}

function render() {
  drawMap();
  drawPanel();
  drawChart();
}


// Live forecast issued each day at 10 UTC (data/live.json, written by pipeline/live_forecast.py).
async function drawLive() {
  let L;
  try {
    const res = await fetch("data/live.json", { cache: "no-store" });
    if (!res.ok) return;
    L = await res.json();
  } catch (e) { return; }
  const issued = new Date(L.issued_utc);
  el("liveMeta").textContent = `Issued ${issued.toLocaleString("en-GB", { timeZone: "Europe/Istanbul", dateStyle: "medium", timeStyle: "short" })} Istanbul time (${L.issued_utc}). ${L.note}`;
  el("liveDistricts").innerHTML = Object.entries(L.districts).map(([d, leads]) =>
    `<div class="district"><h3>${d}</h3>` + Object.entries(leads).map(([k, v]) =>
      `<p class="msg">${fmtDate(v.target_day)} (${k}): ${v.level >= 0 ? pill(v.level) : pill(null)}</p>`).join("") + `</div>`).join("");
  const rows = L.forecasts.map((f) => `<tr><td>${f.station}</td><td>${POL_NAMES[f.pollutant]}</td><td>${fmtDate(f.target_day)}</td><td>+${f.lead_day} d</td><td>${fmt(f.forecast)}</td><td>${f.upper80 === null ? "–" : fmt(f.upper80)}</td><td>${METHOD_NAMES[f.method] || f.method}</td></tr>`).join("");
  el("liveTable").innerHTML = `<table><thead><tr><th>Station</th><th>Pollutant</th><th>Day</th><th>Lead</th><th>Forecast µg/m³</th><th>Possible high</th><th>Method</th></tr></thead><tbody>${rows}</tbody></table>`;
  if (L.history.length) {
    const h = L.history.slice().sort((a, b) => (a.target_day < b.target_day ? 1 : -1)).map((r) => `<tr><td>${r.station}</td><td>${POL_NAMES[r.pollutant]}</td><td>${fmtDate(r.target_day)}</td><td>+${r.lead_day} d</td><td>${fmt(r.forecast)}</td><td>${fmt(r.observed)}</td></tr>`).join("");
    el("liveHistory").innerHTML = `<h3 class="meta">Earlier live forecasts and what was measured</h3><table><thead><tr><th>Station</th><th>Pollutant</th><th>Day</th><th>Lead</th><th>Forecast</th><th>Measured</th></tr></thead><tbody>${h}</tbody></table>`;
  }
  el("live").hidden = false;
}

async function main() {
  drawLive();
  try {
    const res = await fetch("data/forecasts.json");
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    DATA = await res.json();
  } catch (err) {
    el("panel").innerHTML = `<p class="msg">The forecast data could not be loaded (${err.message}). Run pipeline/export_dashboard.py and publish dashboard/data/forecasts.json.</p>`;
    return;
  }
  const n = DATA.days.length;
  const slider = el("dateSlider");
  slider.min = 0; slider.max = n - 1;
  el("dateInput").min = DATA.days[0]; el("dateInput").max = DATA.days[n - 1];
  const sel = el("stationSelect");
  for (const st of DATA.stations) sel.add(new Option(st.name, st.name));
  state.station = DATA.stations[0].name;
  initMap();
  slider.addEventListener("input", () => setDay(Number(slider.value)));
  el("dateInput").addEventListener("change", (e) => { const i = DATA.days.indexOf(e.target.value); if (i >= 0) setDay(i); });
  el("leadSelect").addEventListener("change", (e) => { state.lead = e.target.value; render(); });
  el("polSelect").addEventListener("change", (e) => { state.pol = e.target.value; render(); });
  sel.addEventListener("change", (e) => { state.station = e.target.value; drawChart(); });
  window.addEventListener("resize", drawChart);
  window.matchMedia("(prefers-color-scheme: dark)").addEventListener("change", render);
  setDay(n - 1);
}

main();
