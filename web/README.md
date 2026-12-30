# web

The demo. Plain files, nothing to build: `python3 -m http.server 8000` and open http://localhost:8000.

| File | Job |
|---|---|
| `index.html`, `style.css` | The page |
| `app.mjs` | Fields, scores and messages |
| `viewer.mjs` | The zoomable slide |
| `fields.mjs` | Counting under a circle, the twin of `src/slidemap/fields.py` |
| `charts.mjs`, `results.mjs` | Charts and the results section |
| `data/` | Slide tiles, cells and results |
| `vercel.json` | Security headers |
