# System Architecture

```mermaid
flowchart TD
    U[User] --> F[Frontend: HTML CSS JavaScript]
    F <-->|REST JSON| B[Backend: FastAPI, backend/main.py]
    B -->|estimate| E[Estimation engine: models/course_estimation.py]
    E --> FE[Formula estimation: COCOMO I, COCOMO II, FP, object points]
    E --> LE[Learned estimation: formula surrogates, NASA93 and China models]
    W[Trained weights: models/course_estimation.json] --> LE
    D[Datasets] --> T[Offline training and evaluation: training/course_study.py]
    T --> W
```

## Components
- **Frontend** (`frontend/`) collects inputs, sends requests to the backend and displays estimates, comparisons, charts, the case study and a browser-local history. It builds its forms from `GET /metadata`, so rating levels and engines are not copied into JavaScript. It contains no estimation formulas and no fixed results.
- **Backend** (`backend/main.py`) receives HTTP requests, checks the request format, calls `estimate()` from the estimation engine and returns its results as JSON. It turns invalid inputs into HTTP 422 responses with a readable message and also serves the frontend files. It does not implement the equations again.
- **Estimation engine** (`models/course_estimation.py`) is the single source of truth for all calculations. One function, `estimate(method, size, engine, **inputs)`, provides:
  - formula estimation (`engine='formula'`): SLOC, function points, object points, COCOMO I Basic, Intermediate and Detailed, COCOMO II Application Composition, Early Design and Post-Architecture, including reuse;
  - learned estimation (`engine='ai'`): six surrogate models that learned the equations, and the historical models `ai_nasa` and `ai_china` trained on real projects.
  It validates every input, returns size, effort, duration, team size and cost, and needs only NumPy.
- **Trained weights** (`models/course_estimation.json`) hold all learned parameters. The engine reads them at runtime; no machine learning library is needed for inference.
- **Training** is offline. `training/course_study.py` reads `datasets/`, trains and evaluates the models, runs the regression tests and replaces the weights only when every check passes.

## Use cases
```mermaid
flowchart LR
    U[User]
    subgraph S[Software Estimation System]
        A([Enter project details])
        B([Calculate FP, LOC and object points])
        C([Estimate using COCOMO I and II])
        D([Estimate using AI])
        E([Compare results])
        G([View the Library case study])
        F([Export results - optional])
    end
    U --> A & B & C & D & E & G & F
```

## Request flow
1. The user opens <http://127.0.0.1:8000>. The backend sends the frontend files.
2. The frontend requests `GET /metadata` and builds the input forms, then `GET /case-study` for the overview and case-study pages.
3. When the user submits a form, the frontend sends `POST /estimate` (or `POST /estimate/compare`) with the method, size, engine and inputs.
4. The backend calls `estimate()`. The engine evaluates the formula or the learned model and returns one result dictionary.
5. The backend returns the result as JSON, or HTTP 422 with `{"detail": "message"}`. The frontend displays the values, warnings or the message.

The request and response formats are documented in [api-contract.md](api-contract.md). Usage examples for the engine are in [AI_MODEL_README.txt](AI_MODEL_README.txt).
