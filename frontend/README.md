# CPIT456 Frontend — Estima

Responsive HTML/CSS/JavaScript web interface of the CPIT456 AI Cost Estimation project, developed by the
frontend team (see `docs/tasks.md`). It contains no estimation formulas: every result comes from the
FastAPI backend, which calls the estimation engine in `models/course_estimation.py`.

## Files

- `index.html` — page structure: overview, new estimation, compare models, Library case study, history,
  method guide and API settings.
- `styles.css` — layout and visual design, including the tablet and mobile layouts.
- `app.js` — forms, API requests, results, comparison tables, charts, case study, browser-local history and CSV export.

## Run

The backend serves this folder. From the repository root:

```bash
pip install -r backend/requirements.txt
python -m uvicorn backend.main:app
```

Open <http://127.0.0.1:8000>. The page uses the same address for the API automatically.

During frontend development the folder can also be served separately, for example:

```bash
python -m http.server 5500 --directory frontend
```

Open <http://127.0.0.1:5500>, keep the backend running on port 8000, and enter `http://127.0.0.1:8000` in
**API settings**. The backend allows requests from `localhost` and `127.0.0.1` on any port.

The full description of the pages, the API usage and the error handling is in `docs/frontend-implementation.md`.
