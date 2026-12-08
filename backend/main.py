
from pathlib import Path
import sys
from typing import Any

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from fastapi.middleware.cors import CORSMiddleware
# Locate the existing estimation model
PROJECT_ROOT = Path(__file__).resolve().parent.parent

MODEL_DIRS = [
    PROJECT_ROOT / "models",
    PROJECT_ROOT / "frontend" / "models",
]

MODELS_DIR = next(
    (
        folder for folder in MODEL_DIRS
        if (folder / "course_estimation.py").is_file()
    ),
    None,
)

if MODELS_DIR is None:
    raise RuntimeError(
        "course_estimation.py was not found in the models folders"
    )

sys.path.insert(0, str(MODELS_DIR))

import course_estimation as ce


# FastAPI application
app = FastAPI(
    title="CPIT456 AI Cost Estimation API",
    version="1.0.0",
    description="Software effort and cost estimation API"
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:8081",
        "http://localhost:8081",
        "http://127.0.0.1:5501",
        "http://localhost:5501",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Request models
class EstimatePayload(BaseModel):
    method: str
    size: float | None = None
    engine: str | None = None
    inputs: dict[str, Any] = Field(default_factory=dict)


class ComparePayload(BaseModel):
    estimates: list[EstimatePayload]


# Shared estimation function
def run_estimate(payload: EstimatePayload):
    reserved = {"method", "size", "engine"} & payload.inputs.keys()

    if reserved:
        raise ValueError(
            f"Do not put {sorted(reserved)} inside inputs"
        )

    return ce.estimate(
        payload.method,
        payload.size,
        engine=payload.engine,
        **payload.inputs
    )


# 1. Health check
@app.get("/health")
def health():
    return {"status": "ok"}


# 2. API metadata
@app.get("/metadata")
def metadata():

    size_units = {
        "sloc": "LOC",
        "fp": "adjusted FP",
        "object": "gross object points",
        "cocomo2_app": "gross object points",
        "basic": "KLOC",
        "intermediate": "KLOC",
        "detailed": "KLOC",
        "cocomo2_early": "new KLOC",
        "cocomo2_post": "new KLOC",
        "ai_nasa": "KLOC",
        "ai_china": "adjusted FP",
    }

    methods = {}

    for name, (_, accepted, engines) in ce.METHODS.items():
        methods[name] = {
            "size_unit": size_units[name],
            "engines": list(engines),
            "inputs": sorted(
                accepted | {"rate", "hours_per_pm"}
            ),
        }

    return {
        "methods": methods,
        "modes": list(ce.MODES),
        "rating_levels": list(ce.LEVELS),
        "rating_aliases": ce.RATING_NAMES,
        "language_tables": {
            name: list(table.keys())
            for name, table in ce.LANGUAGE_TABLES.items()
        },
        "hours_per_pm_default": ce.HOURS_PER_PM,
        "result_fields": list(ce.RESULT_KEYS),
        "units": {
            "effort_pm": "person-months",
            "effort_hours": "person-hours",
            "duration_months": "calendar months",
            "rate": "currency per person-month",
        },
    }


# 3. Single estimation
@app.post("/estimate")
def estimate_endpoint(payload: EstimatePayload):

    try:
        return run_estimate(payload)

    except ValueError as error:
        raise HTTPException(
            status_code=422,
            detail=str(error)
        ) from error


# 4. Compare multiple estimation methods
@app.post("/estimate/compare")
def compare_endpoint(payload: ComparePayload):

    results = []

    for item in payload.estimates:
        try:
            results.append(run_estimate(item))

        except ValueError as error:
            results.append({
                "detail": str(error)
            })

    return {"estimates": results}
