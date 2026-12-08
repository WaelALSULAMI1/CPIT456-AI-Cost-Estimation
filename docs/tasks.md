# Team Tasks

| Owner | Responsibilities | Main paths |
| --- | --- | --- |
| Wael | Dataset collection, preprocessing, training, evaluation, model export, estimation module and its interface | datasets/, training/, models/ |
| Backend member | FastAPI service that exposes `estimate()` from `models/course_estimation.py`, request handling, error responses and metadata | backend/ |
| Mohammed Bahassn  & Hamad Binafif | Input form, results, charts, comparison and API integration | frontend/ |
| All members | Integration, case study, documentation and final demonstration | docs/ and shared components |

The COCOMO I/II, FP/LOC, effort, time, cost and team calculations were implemented once in `models/course_estimation.py`. This keeps a single source of truth (AGENTS.md, section 5), so the backend reuses them instead of implementing them again.

## Progress

| Task | Issue | Status |
| --- | --- | --- |
| Collect and prepare datasets (NASA93, China; sources, units, attribution, frozen holdout) | #1 | Done |
| Train and evaluate the AI models, export weights, document the inference interface | #2 | Done |
| COCOMO I/II estimation engine (Basic, Intermediate, Detailed, Application Composition, Early Design, Post-Architecture; FP/LOC; effort, time, team, cost) | #3 | Done in `models/course_estimation.py`, used by the backend |
| FastAPI service that calls the estimation module | #4 | Done (`backend/main.py`, `backend/test_main.py`) |
| Frontend form, results, comparison table and charts | #5 | Done (`frontend/`) |
| End-to-end integration and verification of the case study through the application | #6 | Done: all 15 case-study rows calculated by the application match docs/library_case_study.json |
| Combined project report and demonstration | #7 | In progress (model training report: docs/AI_TRAINING_REPORT.txt) |

The frontend and backend were first committed by mbahasn (commits 9c7a8e5 and ec99d69) and then integrated and corrected on the feature/final-integration branch.

## Work order
1. ~~Inspect datasets and agree on the model input schema.~~ Done; see docs/api-contract.md.
2. ~~Train and evaluate the AI model.~~ Done.
3. ~~Implement the backend endpoints and the frontend, both using the estimation module.~~ Done.
4. ~~Verify the case study through the complete application.~~ Done.
5. Complete the combined report and prepare the demonstration.

Use separate feature branches when practical. Shared files may be modified for integration; coordinate breaking changes. Read AGENTS.md before implementation. Do not duplicate existing functions.

Each member documents their own work. No automated CI or additional infrastructure is required.
