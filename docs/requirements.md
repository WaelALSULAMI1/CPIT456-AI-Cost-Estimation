# Project Requirements

## Objective
Compare COCOMO I and COCOMO II through a software project case study and add a machine-learning effort estimator as a third approach.

## Functional requirements
- Enter project size in LOC or KLOC, or estimate LOC from function points using a documented language conversion factor.
- Enter relevant COCOMO model parameters and monthly cost per person.
- Calculate effort (person-months), schedule (months), average team size (people), and estimated labor cost.
- Support COCOMO I and COCOMO II with documented model variants, coefficients and assumptions.
- Predict effort using a trained ML model and derive additional estimates only using documented assumptions.
- Compare estimates for the same project in a table and charts.
- Validate inputs and display understandable errors or unavailable estimates.
- Optional: export results.

## Constraints
Python ML, FastAPI backend, HTML/CSS/JavaScript frontend. No database or authentication required. Keep implementation simple and follow AGENTS.md.

## Evidence and deliverables
Document dataset provenance, preprocessing, model evaluation, formula sources, case-study inputs and comparison results. Distinguish measured values, estimates and synthetic data. Report limitations and include references. Prepare a working demonstration and a combined report.
