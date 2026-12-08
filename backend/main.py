"""FastAPI backend of the CPIT456 software estimation system.

The backend receives HTTP requests, passes them to estimate() in models/course_estimation.py,
which performs every calculation, and returns the results as JSON. It also serves the frontend,
so the whole application runs with one command from the repository root:

    python -m uvicorn backend.main:app
"""
import sys
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "models"))
import course_estimation as ce  # noqa: E402

SIZE_UNITS = {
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
RATING_TABLES = {
    "cocomo1": ce.COCOMO1_EM,
    "scale_factors": ce.SCALE_VALUES,
    "early_design": ce.EARLY_EM,
    "post_architecture": ce.POST_EM,
}

app = FastAPI(
    title="CPIT456 AI Cost Estimation API",
    version="1.0.0",
    description="Software size, effort, duration and cost estimation with COCOMO I, COCOMO II and AI models",
)

# The frontend is normally served by this app (same origin, no CORS needed). This rule also allows a
# frontend served separately on this computer, for example by VS Code Live Server during development.
app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"http://(localhost|127\.0\.0\.1)(:\d+)?",
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


class EstimateRequest(BaseModel):
    method: str
    # strict: a number or null; true or "5" are rejected instead of being converted
    size: float | None = Field(default=None, strict=True)
    engine: str | None = None
    inputs: dict[str, Any] = Field(default_factory=dict)


class CompareRequest(BaseModel):
    estimates: list[EstimateRequest]


def run_estimate(request: EstimateRequest) -> dict:
    """Call the estimation engine. Invalid inputs raise ValueError with a readable message."""
    reserved = {"method", "size", "engine"} & request.inputs.keys()
    if reserved:
        raise ValueError(f"{sorted(reserved)} must be top-level request fields, not inside inputs")
    return ce.estimate(request.method, request.size, engine=request.engine, **request.inputs)


@app.exception_handler(RequestValidationError)
def report_request_error(request: Request, error: RequestValidationError) -> JSONResponse:
    """Return request-format errors as one readable message, in the same form as estimate() errors."""
    messages = []
    for problem in error.errors():
        field = ".".join(str(part) for part in problem["loc"][1:])
        messages.append(problem["msg"] if problem["type"] == "json_invalid" else f"{field}: {problem['msg']}")
    return JSONResponse(status_code=422, content={"detail": "; ".join(messages)})


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/metadata")
def metadata():
    """Methods, engines, inputs, rating levels and units supported by the estimation engine."""
    methods = {
        name: {
            "size_unit": SIZE_UNITS[name],
            "engines": list(engines),
            "inputs": sorted(accepted | {"rate", "hours_per_pm"}),
        }
        for name, (_, accepted, engines) in ce.METHODS.items()
    }
    return {
        "methods": methods,
        "modes": list(ce.MODES),
        "ai_nasa_modes": ce.load_model()["historical"]["nasa"]["supported_modes"],
        "ratings": {
            group: {driver: list(levels) for driver, levels in table.items()}
            for group, table in RATING_TABLES.items()
        },
        "object_productivity": ce.OBJECT_PROD,
        "language_tables": {name: list(table) for name, table in ce.LANGUAGE_TABLES.items()},
        "hours_per_pm_default": ce.HOURS_PER_PM,
        "result_fields": list(ce.RESULT_KEYS),
        "units": {
            "effort_pm": "person-months",
            "effort_hours": "person-hours",
            "duration_months": "calendar months",
            "rate": "currency per person-month",
        },
    }


@app.post("/estimate")
def estimate_endpoint(request: EstimateRequest):
    try:
        return run_estimate(request)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error


@app.post("/estimate/compare")
def compare_endpoint(request: CompareRequest):
    """Run several estimates; a failed item returns {"detail": message} in its position."""
    results = []
    for item in request.estimates:
        try:
            results.append(run_estimate(item))
        except ValueError as error:
            results.append({"detail": str(error)})
    return {"estimates": results}


@app.get("/case-study")
def case_study():
    """University Library case study, calculated by the estimation engine from its documented assumptions."""
    return ce.library_case_study()


# Registered last, so the API routes above take priority over the frontend files.
app.mount("/", StaticFiles(directory=PROJECT_ROOT / "frontend", html=True), name="frontend")
