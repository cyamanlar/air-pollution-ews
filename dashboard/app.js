// SPDX-FileCopyrightText: 2026 cyamanlar
// SPDX-License-Identifier: LicenseRef-cyamanlar-All-Rights-Reserved
// Map dashboard for the Istanbul air pollution forecast (step 8).
// Reads data/forecasts.json, written by pipeline/export_dashboard.py. Its words are in i18n.js.
"use strict";

const POL_NAMES = { pm25: "PM2.5", pm10: "PM10", no2: "NO2", o3: "O3" };
const LEVEL_ICONS = ["●", "▲", "◆", "✖"];
const method = (m) => W.methods[m] || m;
const polName = (pol) => (pol === "o3" ? W.o3 : POL_NAMES[pol]);
const levelClass = (lv) => (lv === null || lv === undefined ? "lnone" : `l${lv}`);
const levelIcon = (lv) => (lv === null || lv === undefined ? "–" : LEVEL_ICONS[lv]);
const levelText = (lv) => (lv === null || lv === undefined ? W.noData : W.levels[lv]);
const fmt = (v) => (v === null || v === undefined ? "–" : v.toFixed(0));
const fmtDate = (s) => new Date(s + "T12:00:00Z").toLocaleDateString(W.locale, { weekday: "short", day: "numeric", month: "short", year: "numeric", timeZone: "UTC" });

let DATA, map, districtLayer, stationLayer;
const state = { view: "past", day: 0, lead: "1", pol: "no2", station: null };
const el = (id) => document.getElementById(id);

// Current forecast (LIVE) or a past day of the test year (DATA): the map, list and table ask here.
let LIVE = null;
const today = () => new Date().toLocaleDateString("en-CA", { timeZone: "Europe/Istanbul" });
const near = (day) => W.near[Math.max(-1, Math.round((Date.parse(day) - Date.parse(today())) / 864e5))];
const liveDay = (lead) => LIVE.forecasts.find((f) => f.lead_day === Number(lead)).target_day;
const liveLeads = () => (LIVE ? [...new Set(LIVE.forecasts.map((f) => f.lead_day))].sort().filter((l) => liveDay(l) >= today()) : []);
// National network (SIM) stations and PM2.5 are live only on days when that network can be read.
const livePm25 = () => LIVE.forecasts.some((f) => f.pollutant === "pm25");
const liveSim = () => LIVE.forecasts.some((f) => f.station.startsWith("SIM"));
const issuedAt = () => new Date(LIVE.issued_utc).toLocaleString(W.locale, { timeZone: "Europe/Istanbul", dateStyle: "medium", timeStyle: "short" });

// Lowest daily value measured at each live station, January 2019 to December 2026, µg/m³.
// A live forecast below it is not believable (the bias correction can subtract too much), so the
// page does not show it and leaves it out of the level. data/live_log.csv keeps the number as issued.
const LOWEST_MEASURED = {
  "İBB Sultangazi 1": { pm10: 4.79 },
  "İBB Sultangazi 2": { pm10: 12.34 },
  "İBB Ümraniye 1": { pm10: 3.34, no2: 3.92, o3: 1.35 },
  "SIM Sultangazi": { pm25: 2.79, pm10: 8.18, no2: 3.72, o3: 0.93 },
  "SIM Ümraniye": { pm25: 2.84, pm10: 5.7, no2: 5.65 },
};
function believable(f) {
  const low = (LOWEST_MEASURED[f.station] || {})[f.pollutant];
  return Number.isFinite(f.forecast) && f.forecast >= 0 && (low === undefined || f.forecast >= low);
}

// Level of a district in the live forecast, the pollutant behind it, the level the upper end of
// the 80 % range could reach, and the pollutants without a usable forecast.
function liveDistrict(name, lead) {
  const names = DATA.stations.filter((s) => s.district === name).map((s) => s.name);
  const good = LIVE.forecasts.filter((f) => names.includes(f.station) && f.lead_day === Number(lead) && believable(f));
  const limit = (f) => DATA.levels.thresholds[f.pollutant];
  let main = null, possible = null;
  for (const f of good) {
    const lv = levelOf(f.forecast, f.pollutant), share = f.forecast / limit(f)[Math.max(0, lv - 1)];
    if (!main || lv > main.lv || (lv === main.lv && share > main.share)) main = { lv, share, pol: f.pollutant, station: f.station };
    const up = levelOf(f.upper80, f.pollutant);
    if (up !== null && (possible === null || up > possible)) possible = up;
  }
  return { level: main ? main.lv : null, main, possible, missing: Object.keys(POL_NAMES).filter((p) => !good.some((f) => f.pollutant === p)) };
}

// Level as a word. Without PM2.5 a Low level is only known for the pollutants that have a forecast.
const partial = (d) => d.level === 0 && d.missing.includes("pm25");
const liveLevelText = (d) => (partial(d) ? W.lowPartial : levelText(d.level));
const livePill = (d) => (partial(d) ? `<span class="pill partial"><span aria-hidden="true">${levelIcon(0)}</span>${W.lowPartial}</span>` : pill(d.level));
function liveDetails(d) {
  const lines = [];
  if (d.possible !== null && d.possible > d.level) lines.push(W.possible(W.levels[d.possible]));
  if (d.main) lines.push(W.main(polName(d.main.pol), d.main.station));
  if (d.missing.length) lines.push(W.missing(d.missing.map(polName).join(", ")));
  return lines.map((t) => `<p class="meta">${t}</p>`).join("");
}

function districtLevel(name) {
  if (state.view === "past") return DATA.districts[name][state.lead].level_forecast[state.day];
  return liveDistrict(name, state.lead).level;
}
const districtText = (name) => (state.view === "past" ? levelText(districtLevel(name)) : liveLevelText(liveDistrict(name, state.lead)));

function valueAt(station, pol) {
  if (state.view === "past") return seriesAt(station, pol, state.lead, state.day);
  const f = LIVE.forecasts.find((x) => x.station === station.name && x.pollutant === pol && x.lead_day === Number(state.lead));
  return f ? { fc: believable(f) ? f.forecast : null, hi: f.upper80, method: f.method } : null;
}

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
    el("map").innerHTML = `<p class="msg">${W.noMap}</p>`;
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
  const live = state.view === "live";
  for (const name of Object.keys(DATA.districts)) {
    const lv = districtLevel(name);
    L.circleMarker(districtCentre(name), {
      radius: 34, weight: 2, color: "#191919", fillColor: ["#0aac23", "#fbb315", "#f18a59", "#b3261e"][lv] || "#c2c2c2", fillOpacity: live && partial(liveDistrict(name, state.lead)) ? 0.12 : 0.35, interactive: false,
    }).bindTooltip(`${name} ${levelIcon(lv)} ${live && partial(liveDistrict(name, state.lead)) ? W.lowShort : levelText(lv)}`, { permanent: true, direction: "top", offset: [0, -30] })
      .addTo(districtLayer);
  }
  for (const st of DATA.stations) {
    const v = valueAt(st, state.pol);
    const lv = v ? levelOf(v.fc, state.pol) : null;
    const m = L.marker([st.lat, st.lon], {
      icon: L.divIcon({ className: `marker ${levelClass(lv)}`, html: `<span aria-hidden="true">${levelIcon(lv)}</span>`, iconSize: [26, 26] }),
    });
    const where = st.approximate_location ? `<br><em>${W.approx}</em>` : "";
    const none = live ? W.liveNone(polName(state.pol)) : W.notHere(polName(state.pol));
    let body = none;
    if (v && live) body = W.livePopup(polName(state.pol), { fc: fmt(v.fc), hi: v.hi === null ? null : fmt(v.hi), method: method(v.method) });
    if (v && live && v.fc === null) body = W.unreliable(polName(state.pol));
    if (v && !live) body = W.popup(polName(state.pol), { fc: fmt(v.fc), obs: fmt(v.obs), method: method(v.method) }, v.lo !== null ? [fmt(v.lo), fmt(v.hi)] : null);
    m.bindPopup(`<strong>${st.name}</strong><br>${W.networks[st.network] || st.network}${where}<br>${body}`);
    m.on("click", () => { state.station = st.name; el("stationSelect").value = st.name; drawChart(); });
    m.addTo(stationLayer);
    m.getElement().setAttribute("aria-label", live && v && v.fc === null ? `${st.name}, ${W.unreliable(polName(state.pol))}` : v ? W.marker(st.name, polName(state.pol), fmt(v.fc), levelText(lv)) : `${st.name}, ${none}`);
  }
}

// Panel and station table of the current forecast. It shows levels only: the draft health
// messages stay with the past days until a clinician has reviewed them.
function drawLivePanel() {
  let html = `<h3 class="visually-hidden">${W.panelTitle}</h3><p class="msg">${W.liveIssued(issuedAt(), liveSim())}</p>`;
  for (const name of Object.keys(DATA.districts)) {
    const d = liveDistrict(name, state.lead);
    html += `<div class="district"><h4>${name} ${livePill(d)}</h4>${liveDetails(d)}<p class="draft">${W.draft}</p></div>`;
  }
  el("panel").innerHTML = html;
  const rows = LIVE.forecasts.filter((f) => f.lead_day === Number(state.lead))
    .map((f) => (believable(f) ? [f.station, polName(f.pollutant), fmt(f.forecast), levelText(levelOf(f.forecast, f.pollutant)), fmt(f.upper80)]
      : [f.station, polName(f.pollutant), W.noValue, "–", "–"]));
  el("stationTable").innerHTML = table(W.liveMapTable, [W.head.station, W.head.pollutant, W.head.forecast, W.head.level, W.head.high], rows)
    + (LIVE.forecasts.every((f) => f.lead_day !== Number(state.lead) || believable(f)) ? "" : `<p class="meta">${W.noValueNote}</p>`);
}

function drawPanel() {
  if (state.view === "live") return drawLivePanel();
  const i = state.day;
  const issue = new Date(DATA.days[i] + "T12:00:00Z");
  issue.setUTCDate(issue.getUTCDate() - Number(state.lead));
  let html = `<h3 class="visually-hidden">${W.panelTitle}</h3><p class="msg">${W.forDay(fmtDate(DATA.days[i]), fmtDate(issue.toISOString().slice(0, 10)), state.lead)}</p>`;
  for (const [name, leads] of Object.entries(DATA.districts)) {
    const d = leads[state.lead];
    const lv = d.level_forecast[i], obs = d.level_observed[i], up = d.level_upper[i];
    const drv = driver(name, i);
    html += `<div class="district"><h4>${name} ${pill(lv)}</h4>`;
    if (lv !== null) {
      html += `<p class="msg">${W.messages[lv]}</p>`;
      if (drv && lv > 0) html += `<p class="meta">${W.main(polName(drv.pol), drv.station)}</p>`;
      if (up !== null && up > lv) html += `<p class="meta">${W.possible(W.levels[up])}</p>`;
    }
    html += `<p class="meta">${W.measuredLevel(levelText(obs))}</p>`;
    html += `<p class="draft">${W.draft}</p></div>`;
  }
  // station table for the selected day
  const rows = [];
  for (const st of DATA.stations) {
    for (const pol of Object.keys(POL_NAMES)) {
      const v = seriesAt(st, pol, state.lead, i);
      if (v) rows.push([st.name, polName(pol), fmt(v.fc), levelText(levelOf(v.fc, pol)), fmt(v.obs)]);
    }
  }
  el("stationTable").innerHTML = table(W.stationTable, [W.head.station, W.head.pollutant, W.head.forecast, W.head.level, W.head.measured], rows);
  el("panel").innerHTML = html;
}

function drawChart() {
  const st = DATA.stations.find((s) => s.name === state.station);
  const s = st.series[state.pol] && st.series[state.pol][state.lead];
  el("chartTitle").textContent = W.chartTitle(polName(state.pol), st.name, state.lead);
  const wrap = el("chart");
  if (!s) {
    wrap.innerHTML = `<p class="meta">${W.notAtStation(polName(state.pol))}</p>`;
    el("legend").innerHTML = "";
    el("tableWrap").innerHTML = "";
    el("chartSummary").textContent = "";
    return;
  }
  el("chartSummary").textContent = summary(s);
  const key = (cls) => `<svg aria-hidden="true" viewBox="0 0 28 12">${cls === "s-band" ? `<rect class="s-band" width="28" height="12"/>` : `<line class="${cls}" x2="28" y1="6" y2="6"/>`}</svg>`;
  el("legend").innerHTML =
    `<span>${key("s-obs")}${W.legend.obs}</span>` +
    `<span>${key("s-fc")}${W.legend.fc(method(s.method))}</span>` +
    (s.lower.some((v) => v !== null) ? `<span>${key("s-band")}${W.legend.band}</span>` : "") +
    `<span>${key("s-thr")}${W.legend.thr}</span>`;

  // Text in the chart grows with the page text, so margins and height grow too.
  const em = parseFloat(getComputedStyle(document.documentElement).fontSize) / 16;
  const width = wrap.clientWidth || 800, narrow = width < 560 * em;
  const H = 260 * Math.min(em, 1.5), m = { l: 34 * em, r: narrow ? 8 : 104 * em, t: 14 * em, b: 24 * em };
  const n = DATA.days.length;
  const vals = [...s.obs, ...s.forecast, ...s.upper].filter((v) => v !== null);
  const thr = DATA.levels.thresholds[state.pol];
  const ymax = Math.max(thr[0] * 1.2, ...vals) * 1.05;
  const x = (i) => m.l + (i / (n - 1)) * (width - m.l - m.r);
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
    grid += `<line x1="${m.l}" x2="${width - m.r}" y1="${y(v)}" y2="${y(v)}" class="${v === 0 ? "s-axis" : "s-grid"}"/>`;
    grid += `<text x="${m.l - 6}" y="${y(v) + 4}" text-anchor="end">${v}</text>`;
  }
  // month ticks
  const every = Math.ceil((12 * 34 * em) / (width - m.l - m.r));
  DATA.days.filter((d) => d.endsWith("-01")).forEach((d, k) => {
    const i = DATA.days.indexOf(d);
    if (k % every === 0) {
      const label = new Date(d + "T12:00:00Z").toLocaleDateString(W.locale, { month: "short", timeZone: "UTC" });
      grid += `<text x="${x(i)}" y="${H - 6}">${label}</text>`;
    }
  });
  // alert thresholds (level 1 and 2) as labelled hairlines
  let thrLines = "";
  thr.slice(0, 2).forEach((t, k) => {
    if (t < ymax) {
      thrLines += `<line x1="${m.l}" x2="${width - m.r}" y1="${y(t)}" y2="${y(t)}" class="s-thr"/>`;
      thrLines += `<text x="${narrow ? width - m.r : width - m.r + 4}" y="${y(t) + (narrow ? -4 : 4)}" text-anchor="${narrow ? "end" : "start"}">${W.levels[k + 1]} &gt;${t}</text>`;
    }
  });
  const cx = x(state.day);
  wrap.innerHTML = `<svg viewBox="0 0 ${width} ${H}" role="img" aria-labelledby="chartTitle" aria-describedby="chartSummary">
    ${grid}${band}${thrLines}
    <path d="${path(s.obs)}" class="s-obs"/>
    <path d="${path(s.forecast)}" class="s-fc"/>
    <line id="dayLine" x1="${cx}" x2="${cx}" y1="${m.t}" y2="${H - m.b}" class="s-day"/>
    <line id="hoverLine" x1="0" x2="0" y1="${m.t}" y2="${H - m.b}" class="s-axis" visibility="hidden"/>
    <rect id="hit" x="${m.l}" y="${m.t}" width="${width - m.l - m.r}" height="${H - m.t - m.b}" fill="transparent"/>
  </svg><div class="tip" id="tip"></div>`;

  const svg = wrap.querySelector("svg"), tip = el("tip"), hl = el("hoverLine");
  const idxAt = (evt) => {
    const r = svg.getBoundingClientRect();
    const px = ((evt.clientX - r.left) / r.width) * width;
    return Math.max(0, Math.min(n - 1, Math.round(((px - m.l) / (width - m.l - m.r)) * (n - 1))));
  };
  el("hit").addEventListener("mousemove", (evt) => {
    const i = idxAt(evt);
    hl.setAttribute("x1", x(i)); hl.setAttribute("x2", x(i)); hl.setAttribute("visibility", "visible");
    tip.innerHTML = `<strong>${fmtDate(DATA.days[i])}</strong><br>${W.tip(fmt(s.obs[i]), fmt(s.forecast[i]), s.lower[i] !== null ? [fmt(s.lower[i]), fmt(s.upper[i])] : null)}`;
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
    rows.push([d, fmt(s.obs[i]), fmt(s.forecast[i]), s.lower[i] !== null ? W.to(fmt(s.lower[i]), fmt(s.upper[i])) : "–"]);
  });
  el("tableWrap").innerHTML = table(`${el("chartTitle").textContent}, µg/m³`, [W.head.day, W.head.measured, W.head.forecast, W.head.range], rows);
}

// One or two sentences that say what the chart shows, worked out from the same numbers.
function summary(s) {
  const pairs = s.obs.map((o, i) => [o, s.forecast[i]]).filter(([o, f]) => o !== null && f !== null);
  if (!pairs.length) return "";
  const obs = pairs.map(([o]) => o), limit = DATA.levels.thresholds[state.pol][1];
  const high = pairs.filter(([o]) => o > limit), hit = high.filter(([, f]) => f > limit);
  const mae = pairs.reduce((a, [o, f]) => a + Math.abs(o - f), 0) / pairs.length;
  const one = mae.toLocaleString(W.locale, { minimumFractionDigits: 1, maximumFractionDigits: 1 });
  return W.summary(pairs.length, fmt(Math.min(...obs)), fmt(Math.max(...obs)), one, high.length, hit.length, limit);
}

function setDay(i) {
  state.day = i;
  el("dateSlider").value = i;
  el("dateSlider").setAttribute("aria-valuetext", fmtDate(DATA.days[i]));
  el("dateInput").value = DATA.days[i];
  render();
}

// What the page shows now, in words: above the map and for screen readers.
function drawWhen() {
  const live = state.view === "live";
  document.querySelector("main").dataset.viewNow = state.view;
  document.querySelectorAll("[data-view]").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.view === state.view)));
  const day = live ? liveDay(state.lead) : DATA.days[state.day];
  const text = live ? W.whenLive(fmtDate(day), near(day)) : W.whenPast(fmtDate(day));
  el("when").textContent = text;
  el("when").className = live ? "when" : "when past";
  el("status").textContent = W.status(text, Object.keys(DATA.districts).map((name) => `${name} ${districtText(name)}`).join(", "));
  const leads = live ? liveLeads().map((l) => [l, `${near(liveDay(l))}, ${fmtDate(liveDay(l))}`]) : W.leads.map((t, k) => [k + 1, t]);
  el("leadSelect").replaceChildren(...leads.map(([v, t]) => new Option(t, v, false, String(v) === state.lead)));
  el("polSelect").querySelector("[value=pm25]").disabled = live && !livePm25();
}

function setView(view) {
  state.view = view;
  if (view === "live") {
    if (!liveLeads().includes(Number(state.lead))) state.lead = String(liveLeads()[0]);
    if (state.pol === "pm25" && !livePm25()) state.pol = "pm10";
    el("polSelect").value = state.pol;
  }
  render();
}

function render() {
  drawWhen();
  drawMap();
  drawPanel();
  if (state.view === "past") drawChart(); // the chart is hidden in the current view and has no width there
}


// Live forecast issued each day at 10 UTC (data/live.json, written by pipeline/live_forecast.py).
async function loadLive() {
  try {
    const res = await fetch("data/live.json", { cache: "no-store" });
    if (!res.ok) return;
    LIVE = await res.json();
  } catch (e) { return; }
}

function drawLive() {
  if (!LIVE) return;
  el("liveMeta").textContent = W.liveMeta(issuedAt(), W.liveNote ? W.liveNote(livePm25()) : LIVE.note);
  // A forecast whose last day is over must not look like a current one.
  const last = LIVE.forecasts.map((f) => f.target_day).sort().pop();
  if (last < today()) {
    el("liveStale").hidden = false;
    el("liveStale").className = "msg stale";
    el("liveStale").textContent = W.stale(fmtDate(last));
  }
  el("liveDistricts").innerHTML = Object.keys(DATA.districts).map((name) =>
    `<div class="district"><h3>${name}</h3>` + [...new Set(LIVE.forecasts.map((f) => f.lead_day))].sort().map((lead) => {
      const d = liveDistrict(name, lead);
      return `<p class="msg">${fmtDate(liveDay(lead))} (${near(liveDay(lead))}): ${livePill(d)}</p>${liveDetails(d)}`;
    }).join("") + `</div>`).join("");
  el("liveTable").innerHTML = table(W.liveTable, [W.head.station, W.head.pollutant, W.head.day, W.head.issued, W.head.forecast, W.head.high, W.head.method],
    LIVE.forecasts.map((f) => [f.station, polName(f.pollutant), fmtDate(f.target_day), W.ahead(f.lead_day), believable(f) ? fmt(f.forecast) : W.noValue, believable(f) ? fmt(f.upper80) : "–", method(f.method)]));
  if (LIVE.history.length) {
    el("liveHistory").innerHTML = table(W.liveHistory, [W.head.station, W.head.pollutant, W.head.day, W.head.issued, W.head.forecast, W.head.measured],
      LIVE.history.slice().sort((a, b) => (a.target_day < b.target_day ? 1 : -1)).map((r) => [r.station, polName(r.pollutant), fmtDate(r.target_day), W.ahead(r.lead_day), fmt(r.forecast), fmt(r.observed)]));
  }
  el("live").hidden = false;
}

async function main() {
  const live = loadLive();
  try {
    const res = await fetch("data/forecasts.json");
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    DATA = await res.json();
  } catch (err) {
    el("panel").innerHTML = `<p class="msg">${W.loadError(err.message)}</p>`;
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
  await live;
  drawLive();
  slider.addEventListener("input", () => setDay(Number(slider.value)));
  el("dateInput").addEventListener("change", (e) => { const i = DATA.days.indexOf(e.target.value); if (i >= 0) setDay(i); });
  el("leadSelect").addEventListener("change", (e) => { state.lead = e.target.value; render(); });
  el("polSelect").addEventListener("change", (e) => { state.pol = e.target.value; render(); });
  sel.addEventListener("change", (e) => { state.station = e.target.value; drawChart(); });
  document.addEventListener("langchange", () => { drawLive(); setDay(state.day); });
  window.addEventListener("resize", () => { if (state.view === "past") drawChart(); });
  document.addEventListener("a11ychange", render); // text size changes the chart layout
  document.addEventListener("keydown", (e) => { if (e.key === "Escape" && el("tip")) el("tip").style.display = "none"; });
  document.querySelectorAll("[data-view]").forEach((b) => b.addEventListener("click", () => setView(b.dataset.view)));
  // Open on the current forecast. If there is none for today or later, only the past days are left.
  if (liveLeads().length) { state.view = "live"; state.lead = String(liveLeads()[0]); state.pol = "pm10"; el("polSelect").value = "pm10"; }
  else el("views").hidden = true;
  setDay(n - 1);
}

main();
