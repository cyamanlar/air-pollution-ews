// SPDX-FileCopyrightText: 2026 cyamanlar
// SPDX-License-Identifier: LicenseRef-cyamanlar-All-Rights-Reserved
// Accessibility panel. Settings stay in this browser and are never sent.
(() => {
  const root = document.documentElement, box = document.getElementById('a11y');
  const btn = box.querySelector('button'), panel = document.getElementById('a11y-panel');
  const words = {
    en: {name:'Accessibility', legend:'Show this page my way', size:'Text size', contrast:'High contrast', spacing:'More space between letters and lines', still:'Stop animations', plain:'Plain language', tables:'Open the data table of every chart', reset:'Reset'},
    tr: {name:'Erişilebilirlik', legend:'Sayfayı bana göre göster', size:'Yazı boyutu', contrast:'Yüksek kontrast', spacing:'Harf ve satır arasını aç', still:'Hareketi durdur', plain:'Sade dil', tables:'Her grafiğin veri tablosunu aç', reset:'Sıfırla'}
  };
  let s = {};
  try { s = JSON.parse(localStorage.getItem('a11y')) || {}; } catch {}
  const has = q => document.querySelector(q);
  function apply() {
    root.style.fontSize = s.size ? s.size + '%' : '';
    for (const k of ['contrast','spacing','still','plain']) root.toggleAttribute('data-' + k + '-on', !!s[k]);
    document.querySelectorAll('details[data-chart-table]').forEach(d => { d.open = !!s.tables; });
    if (s.still) document.querySelectorAll('video,audio').forEach(m => m.pause());
    try { localStorage.setItem('a11y', JSON.stringify(s)); } catch {}
    document.dispatchEvent(new CustomEvent('a11ychange', {detail: {...s}})); // canvas and script animations listen here
  }
  function draw() {
    const t = words[(root.lang || 'en').slice(0, 2)] || words.en;
    box.setAttribute('aria-label', t.name); btn.textContent = t.name;
    const keys = ['contrast','spacing','still', has('[data-plain]') && 'plain', has('[data-chart-table]') && 'tables'].filter(Boolean);
    panel.innerHTML = `<fieldset><legend>${t.legend}</legend><label>${t.size} <select>${[100,125,150,200].map(v => `<option value="${v}">${v}%</option>`).join('')}</select></label>` +
      keys.map(k => `<label><input type="checkbox" data-key="${k}"> ${t[k]}</label>`).join('') + `<button type="button">${t.reset}</button></fieldset>`;
    const sel = panel.querySelector('select'), boxes = panel.querySelectorAll('input');
    const sync = () => { sel.value = s.size || 100; boxes.forEach(b => { b.checked = !!s[b.dataset.key]; }); };
    sel.onchange = () => { s.size = +sel.value; apply(); };
    boxes.forEach(b => { b.onchange = () => { s[b.dataset.key] = b.checked; apply(); }; });
    panel.querySelector('button').onclick = () => { s = {}; apply(); sync(); };
    sync();
  }
  const open = on => { panel.hidden = !on; btn.setAttribute('aria-expanded', on); };
  btn.onclick = () => open(panel.hidden);
  box.addEventListener('keydown', e => { if (e.key === 'Escape' && !panel.hidden) { open(false); btn.focus(); } });
  const start = () => { draw(); apply(); };
  document.readyState === 'loading' ? document.addEventListener('DOMContentLoaded', start) : start();
  new MutationObserver(draw).observe(root, {attributes: true, attributeFilter: ['lang']});
})();
