# Dashboard

Map web demo (step 8). One static page, no build step. It shows the pilot districts and stations on a map with the forecast alert level, the draft health message, and a chart of forecast against measurement for each station.

The page opens with the current live forecast (`data/live.json`): alert levels without health messages. National network stations and PM2.5 are missing on days when that network cannot be read or a series fails its data check. "Past days" is a separate view that replays the test year (December 2025 to November 2026) with measurements, draft messages and the chart. A live forecast below the lowest daily value ever measured at its station is shown as "no reliable value" and left out of the level (`LOWEST_MEASURED` in `app.js`). The log keeps the number. When the live forecast is out of date, the page says so and shows only the past days. Alert levels and messages are a draft, pending clinical review.

| File | Content |
|---|---|
| `index.html`, `style.css`, `app.js` | The page |
| `i18n.js` | All words of the page in English and Turkish. `?lang=tr` opens the page in Turkish |
| `a11y.js` | The Accessibility button: text size, contrast, spacing, plain language, chart tables. Settings stay in the browser |
| `data/forecasts.json` | Forecasts, measurements and levels, written by `pipeline/export_dashboard.py` |
| Leaflet 1.9.4 | Map library, loaded from the unpkg CDN (BSD 2-clause licence) |

Run locally:

```
cd dashboard
python -m http.server 8000
```

Then open http://localhost:8000. The map library and the map tiles (OpenStreetMap) load from the internet.

## Accessibility

The target is WCAG 2.2 level AA without opening the Accessibility panel. The accessibility statement with the known gaps is at the bottom of the page.

- Colours are defined once at the top of `style.css`, for light, dark and high contrast. Do not write colours anywhere else, except on the map.
- An alert level is always a sign and a word, never colour alone.
- Every chart has a text summary and a table. Everything on the map is also in the list and the table.
- When you change an English text, change the Turkish one in `i18n.js` too.
- When you change a passage marked `data-full`, change its `data-plain` version too, and keep every warning in both.

When `style.css` or a script changes, raise the `?v=` number in `index.html`. Otherwise a browser can mix old and new files for some minutes.

After a change, run an automatic checker such as axe, then use the page with the keyboard only, then look at it 320 px wide with 200 % text.

Published with GitHub Pages by `.github/workflows/pages.yml`.

---

[© 2026 cyamanlar · github.com/cyamanlar/air-pollution-ews](https://github.com/cyamanlar/air-pollution-ews) · All rights reserved · air-pollution-ews v0.2
