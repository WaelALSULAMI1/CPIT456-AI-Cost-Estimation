# System Architecture

```mermaid
flowchart TD
    U[User] --> F[Frontend: HTML CSS JavaScript]
    F <-->|REST JSON| B[Backend: FastAPI]
    B --> C[COCOMO I and II engine]
    B --> M[ML inference]
    D[Datasets] --> T[Training and evaluation]
    T --> A[Saved model and preprocessing]
    A --> M
```

## Responsibilities
- Frontend collects inputs and displays estimates and comparisons; it does not duplicate estimation formulas.
- Backend validates requests, calls estimation functions and ML inference, and returns consistent units.
- ML training is offline; inference loads the saved preprocessing and model artifact.
- Shared calculations and API contracts must have one source of truth.

## Use cases
```mermaid
flowchart LR
    U[User]
    subgraph S[Software Estimation System]
        A([Enter project details])
        B([Calculate FP and LOC])
        C([Estimate using COCOMO])
        D([Estimate using AI])
        E([Compare results])
        F([Export results - optional])
    end
    U --> A & B & C & D & E & F
```

## Integration
The frontend calls the backend only. The backend calls reusable COCOMO and ML functions. Agree on feature names, units and model artifact format before final integration. See api-contract.md.
