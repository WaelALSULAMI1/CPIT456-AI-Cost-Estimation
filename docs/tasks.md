# Team Tasks

| Owner | Responsibilities | Main paths |
| --- | --- | --- |
| Wael | Dataset collection, preprocessing, training, evaluation, model export and ML interface | datasets/, notebooks/, training/, models/ |
| Backend member | COCOMO I/II, FP/LOC conversion, effort/time/cost/team calculations, FastAPI and ML integration | backend/ |
| Mohammed Bahassn  & Hamad Binafif | Input form, results, charts, comparison and API integration | frontend/ |
| All members | Integration, case study, documentation and final demonstration | docs/ and shared components |

## Work order
1. Inspect datasets and agree on ML feature schema.
2. Train and evaluate the ML model while backend and frontend work in parallel using the proposed API contract.
3. Finalize model interface and API contract together.
4. Connect the trained model, backend and frontend.
5. Verify calculations and complete the comparison case study and report.

Use separate feature branches when practical: feature/ai-model, feature/backend, feature/frontend. Shared files may be modified for integration; coordinate breaking changes. Read AGENTS.md before implementation. Do not duplicate existing functions.

Each member documents their own work. No automated CI or additional infrastructure is required.
