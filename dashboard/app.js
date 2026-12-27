// SPDX-FileCopyrightText: 2026 cyamanlar
// SPDX-License-Identifier: LicenseRef-cyamanlar-All-Rights-Reserved
// Map dashboard for the Istanbul air pollution forecast (step 8).
// Reads data/forecasts.json, written by pipeline/export_dashboard.py.
"use strict";

const POL_NAMES = { pm25: "PM2.5", pm10: "PM10", no2: "NO2", o3: "O3 (8 h)" };
const LEVEL_NAMES = ["Low", "Moderate", "High", "Very high"];
const LEVEL_ICONS = ["●", "▲", "◆", "✖"];
const METHOD_NAMES = { model: "gradient boosting model", persistence: "persistence baseline", "raw CAMS": "raw CAMS baseline", "CAMS bias corrected": "CAMS with 30 day bias correction", "CAMS Kalman filter": "CAMS with Kalman filter bias correction", "linear MOS": "linear correction of CAMS (MOS)" };
// Draft messages, pending clinical review (docs/07-alert-rules.md, section 4).
const MESSAGES = [
  "Air quality is expected to be good. Enjoy your usual activities.",
  "Air pollution is expected to be above the WHO guideline level. If you notice symptoms, consider cutting down on hard exercise outdoors. Keep following your usual treatment plan.",
  "Air pollution is expected to be high. Consider cutting down on physical activity, especially outdoors, if you notice symptoms. Plan outdoor tasks for times and places with less traffic. Keep your reliever medicine with you and follow the action plan from your doctor or nurse. If your breathing gets much worse, or your reliever does not help, get medical help at once (call 112).",
  "Air pollution is expected to be very high. Cut down on physical activity outdoors. Stay away from busy roads where you can. Keep your reliever medicine with you and follow your action plan. If your breathing gets much worse, or your reliever does not help, get medical help at once (call 112).",
];

const levelClass = (lv) => (lv === null || lv === undefined ? "lnone" : `l${lv}`);
const levelIcon = (lv) => (lv === null || lv === undefined ? "–" : LEVEL_ICONS[lv]);
const levelText = (lv) => (lv === null || lv === undefined ? "no data" : LEVEL_NAMES[lv]);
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

function pill(lv) {
  return `<span class="pill ${levelClass(lv)}"><span aria-hidden="true">${levelIcon(lv)}</span>${levelText(lv)}</span>`;
}

// Table that scrolls inside its own box, so the page never scrolls sideways. The box takes keyboard focus.
function table(caption, head, rows) {
  const cells = (r) => r.map((c, i) => (i ? `<td>${c}</td>` : `<th scope="row">${c}</th>`)).join("");
  return `<div class="scroll" tabindex="0" role="region" aria-label="${caption}"><table><caption>${caption}</caption><thead><tr>${head.map((h) => `<th scope="col">${h}</th>`).join("")}</tr></thead><tbody>${rows.map((r) => `<tr>${cells(r)}</tr>`).join("")}</tbody></table></div>`;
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
  if (!window.L) {
    el("map").innerHTML = `<p class="msg">The map could not be loaded. The list and the table on this page show the same information.</p>`;
    return;
  }
  map = L.map("map", { scrollWheelZoom: false, zoomSnap: 0.25, zoomControl: false }).fitBounds(DATA.stations.map((s) => [s.lat, s.lon]), { padding: [75, 70] });
  L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxZoom: 18,
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
  }).addTo(map);
  L.control.zoom({ position: "topright" }).addTo(map);
  districtLayer = L.layerGroup().addTo(map);
  stationLayer = L.layerGroup().addTo(map);
}

function drawMap() {
  if (!map) return;
  districtLayer.clearLayers();
  stationLayer.clearLayers();
  const i = state.day;
  for (const [name, leads] of Object.entries(DATA.districts)) {
    const lv = leads[state.lead].level_forecast[i];
    L.circleMarker(districtCentre(name), {
      radius: 34, weight: 2, color: "#191919", fillColor: ["#0aac23", "#fbb315", "#f18a59", "#b3261e"][lv] || "#c2c2c2", fillOpacity: 0.35, interactive: false,
    }).bindTooltip(`${name} ${levelIcon(lv)} ${levelText(lv)}`, { permanent: true, direction: "top", offset: [0, -30] })
      .addTo(districtLayer);
  }
  for (const st of DATA.stations) {
    const v = seriesAt(st, state.pol, state.lead, i);
    const lv = v ? levelOf(v.fc, state.pol) : null;
    const m = L.marker([st.lat, st.lon], {
      icon: L.divIcon({ className: `marker ${levelClass(lv)}`, html: `<span aria-hidden="true">${levelIcon(lv)}</span>`, iconSize: [26, 26] }),
    });
    const where = st.approximate_location ? "<br><em>Approximate location</em>" : "";
    const body = v
      ? `${POL_NAMES[state.pol]} forecast ${fmt(v.fc)} µg/m³` + (v.lo !== null ? ` (80 %: ${fmt(v.lo)} to ${fmt(v.hi)})` : "") +
        `<br>Measured ${fmt(v.obs)} µg/m³<br>Source: ${METHOD_NAMES[v.method] || v.method}`
      : `${POL_NAMES[state.pol]} not measured here`;
    m.bindPopup(`<strong>${st.name}</strong><br>${st.network}${where}<br>${body}`);
    m.on("click", () => { state.station = st.name; el("stationSelect").value = st.name; drawChart(); });
    m.addTo(stationLayer);
    m.getElement().setAttribute("aria-label", `${st.name}, ${POL_NAMES[state.pol]} ${v ? `forecast ${fmt(v.fc)} µg/m³, ${levelText(lv)}` : "not measured here"}`);
  }
}

function drawPanel() {
  const i = state.day;
  const leadText = state.lead === "1" ? "tomorrow" : "the day after tomorrow";
  const issue = new Date(DATA.days[i] + "T12:00:00Z");
  issue.setUTCDate(issue.getUTCDate() - Number(state.lead));
  let html = `<h3 class="visually-hidden">District alerts and station values</h3><p class="msg">Forecast for <strong>${fmtDate(DATA.days[i])}</strong>, issued ${fmtDate(issue.toISOString().slice(0, 10))} for ${leadText}.</p>`;
  for (const [name, leads] of Object.entries(DATA.districts)) {
    const d = leads[state.lead];
    const lv = d.level_forecast[i], obs = d.level_observed[i], up = d.level_upper[i];
    const drv = driver(name, i);
    html += `<div class="district"><h4>${name} ${pill(lv)}</h4>`;
    if (lv !== null) {
      html += `<p class="msg">${MESSAGES[lv]}</p>`;
      if (drv && lv > 0) html += `<p class="meta">Main pollutant: ${POL_NAMES[drv.pol]} at ${drv.station}.</p>`;
      if (up !== null && up > lv) html += `<p class="meta">Possible: ${LEVEL_NAMES[up]} (upper end of the 80 % range).</p>`;
    }
    html += `<p class="meta">Measured level that day: ${levelText(obs)}</p>`;
    html += `<p class="draft">Draft, pending clinical review.</p></div>`;
  }
  // station table for the selected day
  const rows = [];
  for (const st of DATA.stations) {
    for (const pol of Object.keys(POL_NAMES)) {
      const v = seriesAt(st, pol, state.lead, i);
      if (v) rows.push([st.name, POL_NAMES[pol], fmt(v.fc), levelText(levelOf(v.fc, pol)), fmt(v.obs)]);
    }
  }
  el("stationTable").innerHTML = table("Station values, µg/m³, daily mean (O3: highest 8 hour mean)", ["Station", "Pollutant", "Forecast", "Forecast level", "Measured"], rows);
  el("status").textContent = `${fmtDate(DATA.days[i])}, forecast: ${Object.entries(DATA.districts).map(([name, leads]) => `${name} ${levelText(leads[state.lead].level_forecast[i])}`).join(", ")}.`;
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
    el("chartSummary").textContent = "";
    return;
  }
  el("chartSummary").textContent = summary(s);
  const key = (cls) => `<svg aria-hidden="true" viewBox="0 0 28 12">${cls === "s-band" ? `<rect class="s-band" width="28" height="12"/>` : `<line class="${cls}" x2="28" y1="6" y2="6"/>`}</svg>`;
  el("legend").innerHTML =
    `<span>${key("s-obs")}Measured (solid line)</span>` +
    `<span>${key("s-fc")}Forecast (dashed line, ${METHOD_NAMES[s.method] || s.method})</span>` +
    (s.lower.some((v) => v !== null) ? `<span>${key("s-band")}80 % range</span>` : "") +
    `<span>${key("s-thr")}Alert level starts here</span>`;

  // Text in the chart grows with the page text, so margins and height grow too.
  const em = parseFloat(getComputedStyle(document.documentElement).fontSize) / 16;
  const W = wrap.clientWidth || 800, narrow = W < 560 * em;
  const H = 260 * Math.min(em, 1.5), m = { l: 34 * em, r: narrow ? 8 : 104 * em, t: 14 * em, b: 24 * em };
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
      band += `<path d="M${seg.map((i) => `${x(i).toFixed(1)},${y(s.upper[i]).toFixed(1)}`).join("L")}L${seg.slice().reverse().map((i) => `${x(i).toFixed(1)},${y(s.lower[i]).toFixed(1)}`).join("L")}Z" class="s-band"/>`;
    }
    seg = [];
  };
  s.upper.forEach((v, i) => { if (v === null || s.lower[i] === null) flush(); else seg.push(i); });
  flush();

  // gridlines and axis ticks
  let grid = "";
  const step = ymax > 150 ? 50 : ymax > 60 ? 20 : 10;
  for (let v = 0; v <= ymax; v += step) {
    grid += `<line x1="${m.l}" x2="${W - m.r}" y1="${y(v)}" y2="${y(v)}" class="${v === 0 ? "s-axis" : "s-grid"}"/>`;
    grid += `<text x="${m.l - 6}" y="${y(v) + 4}" text-anchor="end">${v}</text>`;
  }
  // month ticks
  const every = Math.ceil((12 * 34 * em) / (W - m.l - m.r));
  DATA.days.filter((d) => d.endsWith("-01")).forEach((d, k) => {
    const i = DATA.days.indexOf(d);
    if (k % every === 0) {
      const label = new Date(d + "T12:00:00Z").toLocaleDateString("en-GB", { month: "short", timeZone: "UTC" });
      grid += `<text x="${x(i)}" y="${H - 6}">${label}</text>`;
    }
  });
  // alert thresholds (level 1 and 2) as labelled hairlines
  let thrLines = "";
  thr.slice(0, 2).forEach((t, k) => {
    if (t < ymax) {
      thrLines += `<line x1="${m.l}" x2="${W - m.r}" y1="${y(t)}" y2="${y(t)}" class="s-thr"/>`;
      thrLines += `<text x="${narrow ? W - m.r : W - m.r + 4}" y="${y(t) + (narrow ? -4 : 4)}" text-anchor="${narrow ? "end" : "start"}">${LEVEL_NAMES[k + 1]} &gt;${t}</text>`;
    }
  });
  const cx = x(state.day);
  wrap.innerHTML = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-labelledby="chartTitle" aria-describedby="chartSummary">
    ${grid}${band}${thrLines}
    <path d="${path(s.obs)}" class="s-obs"/>
    <path d="${path(s.forecast)}" class="s-fc"/>
    <line id="dayLine" x1="${cx}" x2="${cx}" y1="${m.t}" y2="${H - m.b}" class="s-day"/>
    <line id="hoverLine" x1="0" x2="0" y1="${m.t}" y2="${H - m.b}" class="s-axis" visibility="hidden"/>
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
  const rows = [];
  DATA.days.forEach((d, i) => {
    if (s.obs[i] === null && s.forecast[i] === null) return;
    rows.push([d, fmt(s.obs[i]), fmt(s.forecast[i]), s.lower[i] !== null ? `${fmt(s.lower[i])} to ${fmt(s.upper[i])}` : "–"]);
  });
  el("tableWrap").innerHTML = table(`${el("chartTitle").textContent}, µg/m³`, ["Day", "Measured", "Forecast", "80 % range"], rows);
}

// One or two sentences that say what the chart shows, worked out from the same numbers.
function summary(s) {
  const pairs = s.obs.map((o, i) => [o, s.forecast[i]]).filter(([o, f]) => o !== null && f !== null);
  if (!pairs.length) return "";
  const obs = pairs.map(([o]) => o), limit = DATA.levels.thresholds[state.pol][1];
  const high = pairs.filter(([o]) => o > limit), hit = high.filter(([, f]) => f > limit);
  const mae = pairs.reduce((a, [o, f]) => a + Math.abs(o - f), 0) / pairs.length;
  return `On ${pairs.length} days with both values, the measured value went from ${fmt(Math.min(...obs))} to ${fmt(Math.max(...obs))} µg/m³ and the forecast was off by ${mae.toFixed(1)} µg/m³ on average. ` +
    (high.length ? `${high.length} ${high.length === 1 ? "day" : "days"} went above the High level (${limit} µg/m³), and the forecast was also above it on ${hit.length} of them.` : `No day went above the High level (${limit} µg/m³).`);
}

function setDay(i) {
  state.day = i;
  el("dateSlider").value = i;
  el("dateSlider").setAttribute("aria-valuetext", fmtDate(DATA.days[i]));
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
  // A forecast whose last day is over must not look like a current one.
  const today = new Date().toLocaleDateString("en-CA", { timeZone: "Europe/Istanbul" });
  const last = L.forecasts.map((f) => f.target_day).sort().pop();
  if (last < today) {
    el("liveStale").hidden = false;
    el("liveStale").className = "msg stale";
    el("liveStale").textContent = `Out of date: the last forecast was for ${fmtDate(last)}. There is no forecast for today.`;
  }
  const lead = (k) => (Number(k) === 1 ? "1 day ahead" : `${k} days ahead`);
  el("liveDistricts").innerHTML = Object.entries(L.districts).map(([d, leads]) =>
    `<div class="district"><h3>${d}</h3>` + Object.entries(leads).map(([k, v]) =>
      `<p class="msg">${fmtDate(v.target_day)} (${lead(parseInt(k, 10))}): ${pill(v.level >= 0 ? v.level : null)}</p>`).join("") + `</div>`).join("");
  el("liveTable").innerHTML = table("Live station forecasts, µg/m³", ["Station", "Pollutant", "Day", "Issued", "Forecast", "Possible high", "Method"],
    L.forecasts.map((f) => [f.station, POL_NAMES[f.pollutant], fmtDate(f.target_day), lead(f.lead_day), fmt(f.forecast), fmt(f.upper80), METHOD_NAMES[f.method] || f.method]));
  if (L.history.length) {
    el("liveHistory").innerHTML = table("Earlier live forecasts and what was measured, µg/m³", ["Station", "Pollutant", "Day", "Issued", "Forecast", "Measured"],
      L.history.slice().sort((a, b) => (a.target_day < b.target_day ? 1 : -1)).map((r) => [r.station, POL_NAMES[r.pollutant], fmtDate(r.target_day), lead(r.lead_day), fmt(r.forecast), fmt(r.observed)]));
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
  document.addEventListener("a11ychange", drawChart); // text size changes the chart layout
  document.addEventListener("keydown", (e) => { if (e.key === "Escape" && el("tip")) el("tip").style.display = "none"; });
  setDay(n - 1);
}

main();
