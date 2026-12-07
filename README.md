# CPIT456 AI Cost Estimation

A CPIT456 group project at King Abdulaziz University. We are building a software project
estimation system that compares COCOMO I and COCOMO II on a case study and adds trained AI
models for effort and cost estimation.

## Objectives

- Estimate software size, effort, duration, average team size and labor cost.
- Compare COCOMO I and COCOMO II for the same project (University Library Management System).
- Add AI estimation: models that learned the COCOMO equations, and models trained on real
  project data (NASA93 and China datasets).
- Provide a simple web interface that shows and compares the estimates.

## Estimation methods

All methods are implemented in one Python module, `models/course_estimation.py`, and are called
through a single function, `estimate()`.

| Method | Description | Engines |
| --- | --- | --- |
| `sloc` | Effort from lines of code and productivity | formula |
| `fp` | Function points (counts and 14 GSC ratings), with conversion to LOC | formula, ai |
| `object`, `cocomo2_app` | Object points with reuse (COCOMO II Application Composition) | formula, ai |
| `basic` | COCOMO I Basic | formula, ai |
| `intermediate` | COCOMO I Intermediate with 15 cost drivers | formula, ai |
| `detailed` | COCOMO I Detailed (phase-based) | formula |
| `cocomo2_early` | COCOMO II Early Design with reuse | formula, ai |
| `cocomo2_post` | COCOMO II Post-Architecture with reuse | formula, ai |
| `ai_nasa` | Historical model trained on NASA93 projects | ai |
| `ai_china` | Historical model trained on China function point projects | ai |

The `formula` engine evaluates the published equations. The `ai` engine uses learned parameters:
six formula surrogates trained on 24,000 synthetic cases reproduce the equations within 3% on all
6,000 independent test cases, and the two historical models were trained and evaluated on real
projects. The detailed results are in the [training report](docs/AI_TRAINING_REPORT.txt).

## Project status

| Component | Status |
| --- | --- |
| Datasets and preparation (`datasets/`) | Completed |
| AI estimation model, COCOMO I/II calculations and tests (`models/`, `training/`) | Completed |
| University Library case study results (`docs/library_case_study.json`) | Completed |
| FastAPI backend (`backend/`) | Planned |
| Web frontend and comparison dashboard (`frontend/`) | Planned |
| Full integration, final report and demonstration | Planned |

## Repository structure

```text
models/     estimation module (course_estimation.py) and trained weights (course_estimation.json)
training/   training and evaluation script, regression tests, requirements.txt
datasets/   NASA93 and China datasets with attribution (CC BY 4.0)
docs/       requirements, architecture, API contract, tasks, model guide, training report and results
backend/    FastAPI service (planned)
frontend/   HTML, CSS and JavaScript interface (planned)
notebooks/  optional exploration notebooks
```

## Installation and usage

Python 3.10 or later is required. The estimation module needs only NumPy; training also needs
pandas and scikit-learn.

```bash
pip install -r training/requirements.txt
python training/test_course_estimation.py
```

Example, run from the repository root:

```python
import sys
sys.path.insert(0, 'models')
import course_estimation as ce

intermediate = ce.estimate('intermediate', 5.7222, mode='organic',
                           drivers={name: 'n' for name in ce.COCOMO1_EM}, rate=800)
print(round(intermediate['effort_pm'], 2), round(intermediate['duration_months'], 2))  # 19.98 7.8

china = ce.estimate('ai_china', 190.74, rate=800)
print(round(china['effort_hours']), round(china['labor_cost'], 2))  # 1455 7659.8
```

## Documentation

- [Model user and integration guide](docs/AI_MODEL_README.txt)
- [AI model training report](docs/AI_TRAINING_REPORT.txt)
- [Requirements](docs/requirements.md), [architecture](docs/architecture.md),
  [API contract](docs/api-contract.md) and [tasks](docs/tasks.md)
- [Dataset attribution and licence](datasets/ATTRIBUTION_AND_CHANGES.txt)

AI-generated estimates may contain errors. Verify your inputs and review the results before
using them for project planning.
