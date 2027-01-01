// SPDX-FileCopyrightText: 2026 cyamanlar
// SPDX-License-Identifier: LicenseRef-cyamanlar-All-Rights-Reserved
// Words of the page in English and Turkish.
//
// PAGE.tr replaces the English text that stands in index.html (elements with data-i18n, and
// aria-labels with data-i18n-label). WORDS holds what app.js writes, in both languages.
// When you change an English text, change the Turkish one too, and keep every warning in both.
"use strict";

const REPO = "https://github.com/cyamanlar/air-pollution-ews";

const PAGE = {
  tr: {
    title: "İstanbul hava kirliliği tahmin haritası",
    h1: "İstanbul hava kirliliği tahmini",
    sub: "Astımı veya KOAH'ı (uzun süreli akciğer hastalığı) olan yetişkinler için ilçe uyarıları. Pilot ilçeler: Sultangazi ve Ümraniye.",
    bannerFull: "<strong>Bu sayfa güncel tahminle açılır.</strong> \"Geçmiş günler\" ayrı bir görünümdür: sistemin Aralık 2025 ile Kasım 2026 arasında vereceği tahminleri, ölçülen değerlerle yan yana gösterir. Uyarı düzeyleri ve mesajlar <strong>taslaktır, klinik incelemeyi beklemektedir</strong>. Sağlık kararları için kullanmayın.",
    bannerPlain: "<strong>Önce en yeni tahmini görürsünüz.</strong> Eski günleri görmek için \"Geçmiş günler\" düğmesine basın. Orada Aralık 2025 ile Kasım 2026 arasında sistemimizin ne diyeceğini ve havanın gerçekte nasıl olduğunu görürsünüz. Uyarı düzeylerini ve mesajları henüz hiçbir doktor incelemedi. Bunlar <strong>taslaktır</strong>. Sağlığınızla ilgili karar verirken kullanmayın.",
    liveTitle: "Canlı tahmin",
    liveMore: "İstasyon tahminleri ve son kontroller",
    mapTitle: "Harita",
    views: "Güncel veya geçmiş",
    viewLive: "Güncel tahmin",
    viewPast: "Geçmiş günler (Aralık 2025 - Kasım 2026)",
    controls: "Neyin gösterileceğini seçin",
    day: "Gün",
    slider: "Deneme yılının günü",
    forecast: "Tahmin",
    pollutant: "Kirletici",
    pm25: "PM2.5 (ince toz)",
    pm10: "PM10 (toz)",
    no2: "NO2 (çoğu trafikten)",
    o3: "O3 (ozon, 8 saat)",
    map: "Pilot ilçelerin ve istasyonların haritası",
    mapNote: "Haritadaki her bilgi bu sayfadaki listede ve tabloda da var. İşaretler: ● Düşük, ▲ Orta, ◆ Yüksek, ✖ Çok yüksek, – veri yok.",
    station: "İstasyon",
    asTable: "Tablo olarak göster",
    footFull: `<p><strong>Nasıl çalışır?</strong> Tahmin, CAMS Avrupa hava kalitesi tahmininden başlar ve onu istasyonların son ölçümleriyle düzeltir. Her istasyon, kirletici ve tahmin günü için 2025'te hatası en düşük olan yöntem kullanılır: gradyan artırma modeli, CAMS için Kalman filtresi veya kayan yanlılık düzeltmesi, doğrusal düzeltme (MOS) ya da "yarın bugün gibi olur" yöntemi. Bu seçimde deneme yılı kullanılmadı. Ayrıntılar İngilizce belgelerde: <a href="${REPO}/blob/main/docs/06-model-card.md">model kartı</a> ve <a href="${REPO}/blob/main/docs/07-alert-rules.md">taslak uyarı kuralları</a>.</p>
    <p><strong>Sınırlar.</strong> Uyarılar, kirliliğin yüksek olduğu günlerin çoğunu kaçırıyor. Bütün değerler istasyonun bulunduğu yer içindir, ilçenin tamamı için değildir.</p>
    <p><strong>Düzeyler</strong>, Dünya Sağlık Örgütü'nün 2021 hava kalitesi kılavuzuna ve Avrupa Hava Kalitesi İndeksi aralıklarına dayanır ve günlük değerlere uygulanır. Bu sayfa tıbbi cihaz değildir.</p>`,
    footPlain: `<p><strong>Nasıl çalışır?</strong> CAMS adlı bir Avrupa hizmeti bütün Avrupa'nın havasını tahmin eder. Biz bu tahmini İstanbul'daki ölçüm istasyonlarıyla karşılaştırıp düzeltiyoruz. Düzeltmek için birkaç yol denedik. Her istasyonda 2025'te en iyi sonuç veren yolu kullanıyoruz. Seçerken deneme yılına bakmadık. Ayrıntılar İngilizce belgelerde: <a href="${REPO}/blob/main/docs/06-model-card.md">model kartı</a> ve <a href="${REPO}/blob/main/docs/07-alert-rules.md">taslak uyarı kuralları</a>.</p>
    <p><strong>Neyi yapamaz?</strong> Uyarılar, kirliliğin yüksek olduğu günlerin çoğunu kaçırıyor. Bir sayı, istasyonun bulunduğu yer için doğrudur. Sizin sokağınızın havası farklı olabilir.</p>
    <p><strong>Düzeyler.</strong> Düzeyler, Dünya Sağlık Örgütü'nün 2021 önerilerinden ve Avrupa Hava Kalitesi İndeksi'nden gelir. Bunları günlük değerlerde kullanıyoruz. Bu sayfa tıbbi cihaz değildir.</p>`,
    data: `<strong>Veriler.</strong> Değiştirilmiş Copernicus Atmosfer İzleme Servisi bilgisi içerir, 2023 ile 2026 arası (CAMS Avrupa hava kalitesi tahminleri, CC BY lisansı). Bu bilginin kullanımından Avrupa Komisyonu da ECMWF de sorumlu değildir. İstasyon verileri: İstanbul Büyükşehir Belediyesi açık veri portalı ve Çevre, Şehircilik ve İklim Değişikliği Bakanlığı ulusal hava kalitesi izleme ağı. Harita verileri © <a href="https://www.openstreetmap.org/copyright">OpenStreetMap katkıda bulunanları</a>. Ulusal ağ istasyonlarının yerleri yaklaşıktır.`,
    a11yTitle: "Erişilebilirlik bildirimi",
    a11yText: `Bu sayfa 27 Aralık 2026'da WCAG 2.2 AA düzeyine göre otomatik bir araçla ve klavyeyle kontrol edildi. Henüz ekran okuyucuyla veya engelli kullanıcılarla denenmedi. Bilinen eksikler: arka plandaki harita OpenStreetMap görselidir ve yüksek kontrast onu değiştirmez. Yakınlaştırana kadar haritadaki istasyon işaretleri üst üste gelebilir (aynı değerler istasyon listesinde ve tabloda var). Fareyle grafiğin üzerinde görünen değerler, klavye kullananlar için yalnız tablodadır. Bağlantı verilen belgeler İngilizcedir. "Erişilebilirlik" düğmesindeki ayarlarınız ve dil seçiminiz tarayıcınızda kalır. Sorun bildirmek için <a href="${REPO}/issues">GitHub</a>'da bir kayıt açın.`,
    rights: "Tüm hakları saklıdır",
  },
};

const WORDS = {
  en: {
    locale: "en-GB",
    levels: ["Low", "Moderate", "High", "Very high"],
    noData: "no data",
    o3: "O3 (8 h)",
    methods: { model: "gradient boosting model", persistence: "persistence baseline", "raw CAMS": "raw CAMS baseline", "CAMS bias corrected": "CAMS with 30 day bias correction", "CAMS Kalman filter": "CAMS with Kalman filter bias correction", "linear MOS": "linear correction of CAMS (MOS)" },
    networks: {},
    // Draft messages, pending clinical review (docs/07-alert-rules.md, section 4).
    messages: [
      "Air quality is expected to be good. Enjoy your usual activities.",
      "Air pollution is expected to be above the WHO guideline level. If you notice symptoms, consider cutting down on hard exercise outdoors. Keep following your usual treatment plan.",
      "Air pollution is expected to be high. Consider cutting down on physical activity, especially outdoors, if you notice symptoms. Plan outdoor tasks for times and places with less traffic. Keep your reliever medicine with you and follow the action plan from your doctor or nurse. If your breathing gets much worse, or your reliever does not help, get medical help at once (call 112).",
      "Air pollution is expected to be very high. Cut down on physical activity outdoors. Stay away from busy roads where you can. Keep your reliever medicine with you and follow your action plan. If your breathing gets much worse, or your reliever does not help, get medical help at once (call 112).",
    ],
    draft: "Draft, pending clinical review.",
    noMap: "The map could not be loaded. The list and the table on this page show the same information.",
    approx: "Approximate location",
    popup: (pol, v, range) => `${pol} forecast ${v.fc} µg/m³${range ? ` (80 %: ${range[0]} to ${range[1]})` : ""}<br>Measured ${v.obs} µg/m³<br>Source: ${v.method}`,
    notHere: (pol) => `${pol} not measured here`,
    marker: (name, pol, fc, level) => `${name}, ${pol} ${fc === null ? "not measured here" : `forecast ${fc} µg/m³, ${level}`}`,
    panelTitle: "District alerts",
    forDay: (day, issued, lead) => `Forecast for <strong>${day}</strong>, issued ${issued} for ${lead === "1" ? "tomorrow" : "the day after tomorrow"}.`,
    main: (pol, station) => `Main pollutant: ${pol} at ${station}.`,
    possible: (level) => `Possible: ${level} (upper end of the 80 % range).`,
    measuredLevel: (level) => `Measured level that day: ${level}`,
    lowPartial: "Low for the pollutants forecast, PM2.5 unknown",
    lowShort: "Low, PM2.5 unknown",
    missing: (list) => `No usable forecast here for: ${list}. The real level can be higher.`,
    noValue: "no reliable value",
    noValueNote: "No reliable value: the forecast was lower than any daily value measured at that station since 2019, so it is not shown and not used for the level. The public log keeps the number.",
    unreliable: (pol) => `no reliable ${pol} forecast here`,
    stationTable: "Station values, µg/m³, daily mean (O3: highest 8 hour mean)",
    head: { station: "Station", pollutant: "Pollutant", forecast: "Forecast", level: "Forecast level", measured: "Measured", day: "Day", range: "80 % range", issued: "Issued", high: "Possible high", method: "Method" },
    status: (day, list) => `${day}, forecast: ${list}.`,
    chartTitle: (pol, station, lead) => `${pol} at ${station}, forecast ${lead === "1" ? "+1 day" : "+2 days"}`,
    notAtStation: (pol) => `${pol} is not measured at this station. Pick another pollutant or station.`,
    legend: { obs: "Measured (solid line)", fc: (m) => `Forecast (dashed line, ${m})`, band: "80 % range", thr: "Alert level starts here" },
    tip: (o, f, range) => `Measured ${o}<br>Forecast ${f}${range ? `<br>80 % range ${range[0]} to ${range[1]}` : ""}`,
    to: (a, b) => `${a} to ${b}`,
    summary: (n, lo, hi, mae, high, hit, limit) => `On ${n} days with both values, the measured value went from ${lo} to ${hi} µg/m³ and the forecast was off by ${mae} µg/m³ on average. ` +
      (high ? `${high} ${high === 1 ? "day" : "days"} went above the High level (${limit} µg/m³), and the forecast was also above it on ${hit} of them.` : `No day went above the High level (${limit} µg/m³).`),
    liveMeta: (when, note) => `Issued ${when} Istanbul time. ${note}`,
    liveNote: null, // English uses the note in live.json
    stale: (day) => `Out of date: the last forecast was for ${day}. There is no forecast for today.`,
    ahead: (k) => (k === 1 ? "1 day ahead" : `${k} days ahead`),
    near: { "-1": "past", 0: "today", 1: "tomorrow", 2: "the day after tomorrow" },
    leads: ["for tomorrow (+1 day)", "for the day after (+2 days)"],
    whenLive: (day, near) => `Current forecast for ${near}, ${day}`,
    whenPast: (day) => `Past day: ${day}. This is not a current forecast.`,
    liveIssued: (when, sim) => `Issued ${when} Istanbul time.${sim ? "" : " The national network stations have no live forecast today, so there is no PM2.5."}`,
    liveNone: (pol) => `no live ${pol} forecast here`,
    livePopup: (pol, v) => `${pol} forecast ${v.fc} µg/m³${v.hi === null ? "" : ` (possible high ${v.hi})`}<br>Source: ${v.method}`,
    liveMapTable: "Live station values, µg/m³, daily mean (O3: highest 8 hour mean)",
    liveTable: "Live station forecasts, µg/m³",
    liveHistory: "Earlier live forecasts and what was measured, µg/m³",
    loadError: (e) => `The forecast data could not be loaded (${e}). Run pipeline/export_dashboard.py and publish dashboard/data/forecasts.json.`,
  },
  tr: {
    locale: "tr-TR",
    levels: ["Düşük", "Orta", "Yüksek", "Çok yüksek"],
    noData: "veri yok",
    o3: "O3 (8 saat)",
    methods: { model: "gradyan artırma modeli", persistence: "yarın bugün gibi olur yöntemi", "raw CAMS": "düzeltilmemiş CAMS", "CAMS bias corrected": "30 günlük yanlılık düzeltmeli CAMS", "CAMS Kalman filter": "Kalman filtresiyle düzeltilmiş CAMS", "linear MOS": "doğrusal düzeltilmiş CAMS (MOS)" },
    networks: { "National (SIM)": "Ulusal ağ (SİM)", "Municipality (İBB)": "Belediye (İBB)" },
    // Draft translation of the draft messages, pending clinical review.
    messages: [
      "Hava kalitesinin iyi olması bekleniyor. Her zamanki etkinliklerinizi sürdürebilirsiniz.",
      "Hava kirliliğinin Dünya Sağlık Örgütü'nün önerdiği düzeyin üzerinde olması bekleniyor. Belirti fark ederseniz açık havada ağır egzersizi azaltmayı düşünün. Her zamanki tedavi planınızı uygulamaya devam edin.",
      "Hava kirliliğinin yüksek olması bekleniyor. Belirti fark ederseniz, özellikle açık havada, fiziksel etkinliği azaltmayı düşünün. Dışarıdaki işlerinizi trafiğin az olduğu saatlere ve yerlere göre planlayın. Rahatlatıcı (nefes açıcı) ilacınızı yanınızda bulundurun ve doktorunuzun veya hemşirenizin verdiği eylem planını uygulayın. Nefes darlığınız çok artarsa veya rahatlatıcı ilacınız işe yaramazsa hemen tıbbi yardım alın (112'yi arayın).",
      "Hava kirliliğinin çok yüksek olması bekleniyor. Açık havada fiziksel etkinliği azaltın. Elinizden geldiğince trafiği yoğun yollardan uzak durun. Rahatlatıcı (nefes açıcı) ilacınızı yanınızda bulundurun ve eylem planınızı uygulayın. Nefes darlığınız çok artarsa veya rahatlatıcı ilacınız işe yaramazsa hemen tıbbi yardım alın (112'yi arayın).",
    ],
    draft: "Taslak, klinik incelemeyi bekliyor.",
    noMap: "Harita yüklenemedi. Aynı bilgiler bu sayfadaki listede ve tabloda var.",
    approx: "Yaklaşık konum",
    popup: (pol, v, range) => `${pol} tahmini ${v.fc} µg/m³${range ? ` (%80 aralığı: ${range[0]} ile ${range[1]} arası)` : ""}<br>Ölçülen ${v.obs} µg/m³<br>Kaynak: ${v.method}`,
    notHere: (pol) => `${pol} burada ölçülmüyor`,
    marker: (name, pol, fc, level) => `${name}, ${pol} ${fc === null ? "burada ölçülmüyor" : `tahmini ${fc} µg/m³, ${level}`}`,
    panelTitle: "İlçe uyarıları",
    forDay: (day, issued, lead) => `<strong>${day}</strong> için tahmin. Verildiği gün: ${issued} (${lead === "1" ? "1 gün" : "2 gün"} önce).`,
    main: (pol, station) => `Başlıca kirletici: ${pol}, ${station} istasyonu.`,
    possible: (level) => `Olabilir: ${level} (%80 aralığının üst ucu).`,
    measuredLevel: (level) => `O gün ölçülen düzey: ${level}`,
    lowPartial: "Tahmin edilen kirleticiler için düşük, PM2.5 bilinmiyor",
    lowShort: "Düşük, PM2.5 bilinmiyor",
    missing: (list) => `Burada kullanılabilir tahmini olmayanlar: ${list}. Gerçek düzey daha yüksek olabilir.`,
    noValue: "güvenilir değer yok",
    noValueNote: "Güvenilir değer yok: tahmin, o istasyonda 2019'dan beri ölçülen bütün günlük değerlerden düşük çıktı. Bu yüzden gösterilmez ve düzeyde kullanılmaz. Herkese açık kayıt dosyasında sayı durur.",
    unreliable: (pol) => `burada güvenilir ${pol} tahmini yok`,
    stationTable: "İstasyon değerleri, µg/m³, günlük ortalama (O3: en yüksek 8 saatlik ortalama)",
    head: { station: "İstasyon", pollutant: "Kirletici", forecast: "Tahmin", level: "Tahmin düzeyi", measured: "Ölçülen", day: "Gün", range: "%80 aralığı", issued: "Verilişi", high: "Olası üst değer", method: "Yöntem" },
    status: (day, list) => `${day}, tahmin: ${list}.`,
    chartTitle: (pol, station, lead) => `${pol}, ${station}, ${lead === "1" ? "+1 gün" : "+2 gün"} tahmini`,
    notAtStation: (pol) => `${pol} bu istasyonda ölçülmüyor. Başka bir kirletici veya istasyon seçin.`,
    legend: { obs: "Ölçülen (düz çizgi)", fc: (m) => `Tahmin (kesikli çizgi, ${m})`, band: "%80 aralığı", thr: "Uyarı düzeyi buradan başlar" },
    tip: (o, f, range) => `Ölçülen ${o}<br>Tahmin ${f}${range ? `<br>%80 aralığı ${range[0]} ile ${range[1]} arası` : ""}`,
    to: (a, b) => `${a} ile ${b} arası`,
    summary: (n, lo, hi, mae, high, hit, limit) => `İki değerin de bulunduğu ${n} günde ölçülen değer ${lo} ile ${hi} µg/m³ arasında değişti, tahmin ortalama ${mae} µg/m³ yanıldı. ` +
      (high ? `${high} günde Yüksek düzeyi (${limit} µg/m³) aşıldı. Tahmin bu günlerin ${hit} tanesinde de bu düzeyin üzerindeydi.` : `Hiçbir gün Yüksek düzeyi (${limit} µg/m³) aşılmadı.`),
    liveMeta: (when, note) => `Verildiği zaman: ${when}, İstanbul saati. ${note}`,
    liveNote: (pm25) => `Sabitlenmiş yöntemle canlı tahmin.${pm25 ? "" : " Bugün PM2.5 yok."} Uyarı düzeyleri taslaktır, klinik incelemeyi beklemektedir.`,
    stale: (day) => `Güncel değil: son tahmin ${day} içindi. Bugün için tahmin yok.`,
    ahead: (k) => `${k} gün önceden`,
    near: { "-1": "geçti", 0: "bugün", 1: "yarın", 2: "öbür gün" },
    leads: ["yarın için (+1 gün)", "öbür gün için (+2 gün)"],
    whenLive: (day, near) => `Güncel tahmin, ${near}: ${day}`,
    whenPast: (day) => `Geçmiş bir gün: ${day}. Bu güncel bir tahmin değildir.`,
    liveIssued: (when, sim) => `Verildiği zaman: ${when}, İstanbul saati.${sim ? "" : " Ulusal ağ istasyonlarının bugün canlı tahmini yok, bu yüzden PM2.5 de yok."}`,
    liveNone: (pol) => `burada canlı ${pol} tahmini yok`,
    livePopup: (pol, v) => `${pol} tahmini ${v.fc} µg/m³${v.hi === null ? "" : ` (olası üst değer ${v.hi})`}<br>Kaynak: ${v.method}`,
    liveMapTable: "Canlı istasyon değerleri, µg/m³, günlük ortalama (O3: en yüksek 8 saatlik ortalama)",
    liveTable: "Canlı istasyon tahminleri, µg/m³",
    liveHistory: "Önceki canlı tahminler ve ölçülen değerler, µg/m³",
    loadError: (e) => `Tahmin verileri yüklenemedi (${e}).`,
  },
};

// Language: the address (?lang=tr) first, then the last choice, then the browser's language.
let LANG = "en", W = WORDS.en;
const EN = new Map(); // the English text of index.html, kept to switch back
function setLanguage(lang, remember) {
  LANG = WORDS[lang] ? lang : "en";
  W = WORDS[LANG];
  document.querySelectorAll("[data-i18n], [data-i18n-label]").forEach((node) => {
    const label = node.dataset.i18nLabel, key = node.dataset.i18n;
    if (!EN.has(node)) EN.set(node, { html: node.innerHTML, label: node.getAttribute("aria-label") });
    const own = PAGE[LANG] || {};
    if (key) node.innerHTML = own[key] ?? EN.get(node).html;
    if (label) node.setAttribute("aria-label", own[label] ?? EN.get(node).label);
  });
  document.documentElement.lang = LANG;
  document.querySelectorAll("[data-lang]").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.lang === LANG)));
  if (remember) try { localStorage.setItem("lang", LANG); } catch {}
  document.dispatchEvent(new CustomEvent("langchange"));
}
{
  let saved = null;
  try { saved = localStorage.getItem("lang"); } catch {}
  setLanguage(new URLSearchParams(location.search).get("lang") || saved || (navigator.language || "en").slice(0, 2));
  document.querySelectorAll("[data-lang]").forEach((b) => b.addEventListener("click", () => setLanguage(b.dataset.lang, true)));
}
