# Project Requirements

## Objective
Compare COCOMO I and COCOMO II through a software project case study and add AI estimation as a third approach.

## Functional requirements

| # | Requirement | Model (`models/`) | Backend | Frontend |
| --- | --- | --- | --- | --- |
| FR1 | Enter project size as LOC or KLOC, as function points (counts and 14 GSC ratings, converted to LOC with a documented language factor) or as object points | Done | Done | Done |
| FR2 | Enter COCOMO parameters (mode, cost drivers, scale factors, reuse) and the cost per person-month | Done | Done | Done |
| FR3 | Calculate effort (person-months and person-hours), schedule (months), average team size (people) and labor cost, including cost per LOC and per FP | Done | Done | Done |
| FR4 | Support COCOMO I (Basic, Intermediate, Detailed) and COCOMO II (Application Composition, Early Design, Post-Architecture) with documented coefficients and assumptions | Done | Done | Done |
| FR5 | Estimate effort with trained AI models: formula surrogates (`engine='ai'`) and historical models (`ai_nasa`, `ai_china`); derive other values only with documented assumptions | Done | Done | Done |
| FR6 | Compare estimates for the same project in a table and charts | Done | Done | Done |
| FR7 | Validate inputs and show understandable errors, unavailable values (null) and warnings | Done | Done | Done |
| FR8 | Optional: export results | - | - | Done (CSV) |

All calculations are performed by `models/course_estimation.py`. The backend makes them available over HTTP
and the frontend displays them. Inputs, outputs and errors are listed in [api-contract.md](api-contract.md).

## Non-functional requirements
- One source of truth: all estimation equations are implemented once, in `models/course_estimation.py`. The backend and frontend call it and do not repeat the equations or contain fixed results.
- Consistent units: effort in person-months and person-hours (default 152 hours per person-month), duration in months, cost in the currency of the supplied rate.
- The estimation module needs only Python 3.10+ and NumPy, and its results are JSON-compatible.
- Unavailable values are returned as null and shown as "—", never as zero or invented values.
- The whole application starts with one command (`python -m uvicorn backend.main:app`).

## Constraints
Python AI model, FastAPI backend, HTML/CSS/JavaScript frontend. No database or authentication required. Keep implementation simple and follow AGENTS.md.

## Evidence and deliverables
Document dataset provenance, preprocessing, model evaluation, formula sources, case-study inputs and comparison results. Distinguish measured values, estimates and synthetic data. Report limitations and include references. Prepare a working demonstration and a combined report.

The model component's evidence is in [AI_TRAINING_REPORT.txt](AI_TRAINING_REPORT.txt), [course_v2_evaluation.json](course_v2_evaluation.json),
[course_v2_nested_folds.csv](course_v2_nested_folds.csv) and [library_case_study.json](library_case_study.json).
