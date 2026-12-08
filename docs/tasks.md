# Team Tasks

| Owner | Responsibilities | Main paths |
| --- | --- | --- |
| Wael | Dataset collection, preprocessing, training, evaluation, model export, estimation module and its interface | datasets/, notebooks/, training/, models/ |
| Backend member | FastAPI service that exposes `estimate()` from `models/course_estimation.py`, request handling, error responses and metadata | backend/ |
| Mohammed Bahassn  & Hamad Binafif | Input form, results, charts, comparison and API integration | frontend/ |
| All members | Integration, case study, documentation and final demonstration | docs/ and shared components |

The COCOMO I/II, FP/LOC, effort, time, cost and team calculations were implemented once in `models/course_estimation.py`. This keeps a single source of truth (AGENTS.md, section 5), so the backend reuses them instead of implementing them again.

## Progress

| Task | Issue | Status |
| --- | --- | --- |
| Collect and prepare datasets (NASA93, China; sources, units, attribution, frozen holdout) | #1 | Done |
| Train and evaluate the AI models, export weights, document the inference interface | #2 | Done |
| COCOMO I/II estimation engine (Basic, Intermediate, Detailed, Application Composition, Early Design, Post-Architecture; FP/LOC; effort, time, team, cost) | #3 | Done in `models/course_estimation.py`; backend review pending |
| FastAPI service that calls the estimation module | #4 | Pending |
| Frontend form, results, comparison table and charts | #5 | In progress (UI implemented; API integration pending) |
| End-to-end integration and verification of the case study through the application | #6 | Pending (model case-study results are done: docs/library_case_study.json) |
| Combined project report and demonstration | #7 | Pending (model training report is done: docs/AI_TRAINING_REPORT.txt) |

## Work order
1. ~~Inspect datasets and agree on the model input schema.~~ Done; see docs/api-contract.md.
2. ~~Train and evaluate the AI model.~~ Done.
3. Review the model interface and API contract together.
4. Implement the backend endpoints and the frontend, both using the estimation module.
5. Verify the case study through the complete application and complete the report.

Use separate feature branches when practical: feature/ai-estimation-model, feature/backend, feature/frontend. Shared files may be modified for integration; coordinate breaking changes. Read AGENTS.md before implementation. Do not duplicate existing functions.

Each member documents their own work. No automated CI or additional infrastructure is required.
