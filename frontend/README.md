# CPIT456 Front-End — Estima

This folder is a standalone, responsive HTML/CSS/JavaScript front end prepared for the
`CPIT456-AI-Cost-Estimation` repository.

## Important repository findings

At the time this front end was prepared:
- `models/course_estimation.py` and `models/course_estimation.json` exist.
- The model exposes the public `estimate(method, size, engine=None, **inputs)` function.
- `docs/api-contract.md` defines the proposed FastAPI routes.
- `backend/.gitkeep` and `frontend/.gitkeep` are placeholders; no FastAPI app or front-end files were present.
- The front end therefore targets the documented API contract and does not calculate estimates in JavaScript.

## Included files

- `index.html` — application structure and pages.
- `styles.css` — responsive dashboard styling.
- `app.js` — form rendering, API requests, charts, case-study reference table, browser-local history and CSV export.

## Run the front end

From the repository root, after copying these files into the existing `frontend/` directory:

```bash
python -m http.server 5500 --directory frontend
```

Open `http://127.0.0.1:5500`.

The default API URL is `http://127.0.0.1:8000`. It can be changed in **API settings**.

## API contract expected

The front end calls:
- `GET /health`
- `POST /estimate`
- `POST /estimate/compare`

The request bodies follow `docs/api-contract.md`:

```json
{
  "method": "basic",
  "size": 5.7222,
  "engine": "formula",
  "inputs": {
    "mode": "organic",
    "rate": 800,
    "hours_per_pm": 152
  }
}
```

For comparison:

```json
{
  "estimates": [
    {
      "method": "basic",
      "size": 5.7222,
      "engine": "formula",
      "inputs": {
        "mode": "organic",
        "rate": 800,
        "hours_per_pm": 152
      }
    }
  ]
}
```

## Backend requirements

The FastAPI service is not included in this front-end package. It must:
1. Import `models/course_estimation.py`.
2. Call `estimate()` for each request.
3. Return the result fields without replacing `null` values or hiding `warnings`.
4. Implement the proposed routes in `docs/api-contract.md`.
5. Enable CORS for the local front-end origin, e.g. `http://127.0.0.1:5500`.

## Notes

- The Library case-study screen displays the documented hypothetical planning assumptions from `docs/library_case_study.json` and `docs/AI_TRAINING_REPORT.txt`; it is clearly marked as non-observed reference data.
- Estimation history is stored in the current browser using `localStorage`. It is not uploaded to a server.
- No GitHub commit or push is performed by this package.
