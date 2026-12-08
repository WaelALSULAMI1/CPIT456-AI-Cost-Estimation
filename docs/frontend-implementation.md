# Frontend Implementation Documentation

## 1. Overview

Estima is the web interface of the CPIT456 AI Cost Estimation project. It lets a user enter project
information, run any of the 11 estimation methods with the formula or the learned (AI) engine, compare
methods for the same project, and view the University Library case study.

The frontend uses plain HTML, CSS and JavaScript, without frameworks or libraries. It collects inputs and
displays results; every calculation is performed by the backend's estimation engine
(`models/course_estimation.py`). The frontend contains no estimation formulas and no fixed results.

**Status:** implemented and connected to the FastAPI backend. All pages were tested against the real backend.

## 2. Files

```text
frontend/
├── index.html   page structure
├── styles.css   visual design and responsive layouts
├── app.js       forms, API requests, results, charts, case study, history
└── README.md    how to run the frontend
```

## 3. Pages

### 3.1 Overview
Summary cards (function points, size, COCOMO I Intermediate and COCOMO II Post-Architecture results) and an
effort chart for the Library case study. The values come from `GET /case-study`.

### 3.2 New estimation
A form for one estimate:
- method and engine (only the engines supported by the selected method are offered);
- method-specific inputs: size, development mode, cost drivers and scale factors with readable rating names
  (for example "Very Low"), function-point counts and GSC ratings, object-point counts, reuse, phase shares,
  adapted code and automatic translation;
- optional number of developers or known schedule;
- cost per person-month (in the user's currency) and hours per person-month (default 152).

The result shows effort, duration, labor cost, average team size, software size, the calculation basis,
provenance (formula, learned surrogate or learned historical model) and any model warnings.

### 3.3 Compare models
Runs several methods for the same KLOC, function points, mode and rate in one request, with nominal ratings.
The table and chart show each method's effort, duration, team and cost. A method that cannot be used (for
example the NASA93 model for organic projects) is listed by name with the reason.

### 3.4 Library case study
All 15 case-study estimates, a chart, the size and assumptions, and the methods that are not applicable.
The results are calculated by the application through `GET /case-study` and are marked as hypothetical
planning assumptions, not observed outcomes.

### 3.5 Estimation history
The last 30 estimates, stored in the browser (`localStorage`). No database is used. Damaged history data is
ignored instead of stopping the page.

### 3.6 Method guide and API settings
A short description of each method, and the API address with a connection test. The menu labels can be
switched to Arabic; the page content remains in English.

## 4. Use of the API

| Request | Used for |
| --- | --- |
| `GET /health` | Connection check |
| `GET /metadata` | Building the forms: engines per method, rating levels, modes, language tables, object-point productivity |
| `POST /estimate` | New estimation |
| `POST /estimate/compare` | Compare models |
| `GET /case-study` | Overview and Library case study |

Request and response formats are defined in `docs/api-contract.md`.

## 5. Validation and error handling

- The browser checks required fields and number ranges before sending a request.
- Phase shares and phase EAFs must be numbers separated by commas; a non-numeric entry is reported instead of being ignored.
- The backend reports every error as `{"detail": "message"}`; the message is shown in the result area.
- Unavailable values (`null`) are shown as "—".
- When the API cannot be reached, the forms are disabled and the case-study pages show that results are unavailable. No numbers are shown in that case.

## 6. Running

From the repository root:

```bash
pip install -r backend/requirements.txt
python -m uvicorn backend.main:app
```

Open <http://127.0.0.1:8000>. For separate frontend development, see `frontend/README.md`.
