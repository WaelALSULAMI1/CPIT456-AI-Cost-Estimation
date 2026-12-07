# System Architecture

```mermaid
flowchart TD
    U[User] --> F[Frontend: HTML CSS JavaScript]
    F <-->|REST JSON| B[Backend: FastAPI]
    B -->|estimate| E[Estimation engine: models/course_estimation.py]
    E --> FE[Formula estimation: COCOMO I, COCOMO II, FP, object points]
    E --> LE[Learned estimation: formula surrogates, NASA93 and China models]
    W[Trained weights: models/course_estimation.json] --> LE
    D[Datasets] --> T[Offline training and evaluation: training/course_study.py]
    T --> W
```

## Components
- **Frontend** collects inputs and displays estimates and comparisons. It does not contain estimation formulas.
- **Backend** receives requests, calls `estimate()` from the estimation engine, and returns its results as JSON with consistent units. It does not implement the equations again.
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
        F([Export results - optional])
    end
    U --> A & B & C & D & E & F
```

## Integration
The frontend calls the backend only. The backend imports `models/course_estimation.py` and calls `estimate()` for every estimate, including the comparison of several methods. Input names, units, engines and result fields are defined by the engine and documented in [api-contract.md](api-contract.md). Usage examples are in [AI_MODEL_README.txt](AI_MODEL_README.txt).
