# Dashboard

Map web demo (step 8). One static page, no build step. It shows the pilot districts and stations on a map with the forecast alert level, the draft health message, and a chart of forecast against measurement for each station.

This version replays the test year (December 2025 to November 2026). It is not a live forecast. Alert levels and messages are a draft, pending clinical review.

| File | Content |
|---|---|
| `index.html`, `style.css`, `app.js` | The page |
| `data/forecasts.json` | Forecasts, measurements and levels, written by `pipeline/export_dashboard.py` |
| Leaflet 1.9.4 | Map library, loaded from the unpkg CDN (BSD 2-clause licence) |

Run locally:

```
cd dashboard
python -m http.server 8000
```

Then open http://localhost:8000. The map library and the map tiles (OpenStreetMap) load from the internet.

Published with GitHub Pages by `.github/workflows/pages.yml`.
