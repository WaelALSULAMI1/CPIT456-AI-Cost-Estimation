# API Contract

This contract has two parts:

1. **Python estimation interface**, implemented in `models/course_estimation.py` (version 2).
2. **REST API**, implemented in `backend/main.py` (FastAPI) and used by the frontend.

The REST API passes requests to the Python interface, so both parts use the same names, units and rules.
Coordinate any contract changes with all members.

## 1. Python estimation interface

```python
import sys
sys.path.insert(0, 'models')          # run from the repository root
import course_estimation as ce

result = ce.estimate(method, size=None, engine=None, **inputs)
```

`course_estimation.json` must stay in the same folder as `course_estimation.py`.

### Methods and inputs

"a | b" means exactly one of a or b is required.

| Method | `size` (unit) | Required inputs | Optional inputs | Engines (default first) |
| --- | --- | --- | --- | --- |
| `sloc` | LOC | `productivity` (LOC per person-month) | `developers` \| `schedule` | formula |
| `fp` | adjusted FP, or omit and give `counts` and `factors` | `productivity` (FP per person-month) \| `hours_per_fp` | `language` (+ `language_table`) \| `loc_per_fp`; `developers` \| `schedule` | formula, ai |
| `object`, `cocomo2_app` | gross object points, or omit and give `object_counts` | `productivity` (object points per person-month, or rating `vl`, `l`, `n`, `h`, `vh` = 4, 7, 13, 25, 50) | `reuse` (0-100 %); `developers` \| `schedule` | formula, ai |
| `basic` | KLOC | `mode` | `function_points` | formula, ai |
| `intermediate` | KLOC | `mode`; `drivers` (15) \| `eaf` | `function_points` | formula, ai |
| `detailed` | KLOC | `mode`; `phase_shares` (percentages totalling 100); `phase_eafs` \| `phase_drivers` (one per phase) | `function_points` | formula |
| `cocomo2_early` | new KLOC (0 or omitted if `adapted` is given) | `scale_ratings` (5) \| `scale_sum`; `drivers` (7) | `adapted`, `revl` (0-100 %), `function_points` | formula, ai |
| `cocomo2_post` | new KLOC (0 or omitted if `adapted` is given) | `scale_ratings` (5) \| `scale_sum`; `drivers` (17) | `adapted`, `revl`, `function_points` | formula, ai |
| `ai_nasa` | KLOC | `mode` (`semidetached` or `embedded`); `drivers` (15) \| `eaf` | `function_points` | ai |
| `ai_china` | adjusted FP | - | `developers` \| `schedule` | ai |

All methods also accept:
- `rate`: cost per person-month, 0 or more, in the user's currency. The model does not convert currencies.
- `hours_per_pm`: hours per person-month, default 152 (the COCOMO definition).

`function_points` on KLOC-based methods is used only to calculate `cost_per_fp`. `developers` is a number of people and `schedule` is a number of months; they determine the duration for methods without a schedule equation.

### Input values
- `mode`: `organic`, `semidetached` (also `semi-detached`) or `embedded`.
- Ratings: `xl`, `vl`, `l`, `n`, `h`, `vh`, `xh`, or the words `extra low`, `very low`, `low`, `nominal` (or `average`), `high`, `very high`, `extra high`. Each driver accepts only the levels defined in its COCOMO table.
- COCOMO I `drivers` (15): `rely data cplx time stor virt turn acap aexp pcap vexp lexp modp tool sced`. The course aliases (`RSR`, `DBS`, `SPC`, `ETC`, `MSC`, `VMV`, `CTT`, `AC`, `AE`, `PC`, `VME`, `PLE`, `MPP`, `RDS`) are also accepted.
- COCOMO II `scale_ratings` (5): `prec flex resl team pmat`. `scale_sum` is the sum of the five values (0 to 31.62).
- Early Design `drivers` (7): `pers rcpx pdif prex fcil ruse sced`.
- Post-Architecture `drivers` (17): `rely data cplx ruse docu time stor pvol acap pcap pcon apex plex ltex tool site sced`.
- `counts`: 5 x 3 list. The rows are EI, EO, EQ, ILF and EIF; the columns are simple, average and complex. `factors`: the 14 GSC ratings, each 0-5.
- `language_table`: `fp_sheet` (default) or `library_tool`. `ce.language_table(name)` lists the languages in each table.
- `object_counts`: 7 numbers: simple, medium and difficult screens; simple, medium and difficult reports; 3GL components.
- `adapted`: `{"adapted_kloc": required, "dm", "cm", "at": 0-100 %, "im": %, "aa": 0-8, "su": 0-50, "unfm": 0-1}`. Automatic translation uses 2,400 SLOC per person-month.

### Engines
- `formula` evaluates the published equations. It is the default for the course methods.
- `ai` must be requested explicitly for the course methods, and uses the trained surrogate models. It needs ratings, so `scale_sum` and `eaf` are not accepted with it, except that `ai_nasa` accepts `eaf`.
- `ai_nasa` and `ai_china` use their learned historical models; `ai` is their only engine.
- `sloc` and `detailed` support only `formula`. Any other engine value is rejected.

### Result fields
Every call returns a dictionary with these 20 fields. A field is `None` (JSON `null`) when the inputs do not determine it; `null` means "not available", not zero.

| Field | Meaning (unit) |
| --- | --- |
| `method`, `engine` | method and engine used |
| `provenance` | `formula`, `learned_surrogate` or `learned_historical` |
| `basis`, `duration_basis` | description of the effort and duration calculation |
| `loc`, `kloc` | size in lines of code and thousands of lines |
| `function_points` | adjusted function points |
| `object_points`, `new_object_points` | object points before and after reuse |
| `effort_pm`, `effort_hours` | effort in person-months and person-hours |
| `hours_per_pm` | hours per person-month used for the conversion |
| `duration_months` | schedule in calendar months |
| `average_team` | average number of people (effort / duration) |
| `labor_cost` | effort x rate (currency) |
| `cost_per_loc`, `cost_per_fp` | labor cost per line of code and per function point |
| `details` | intermediate values (EAF, exponents, driver levels, reuse, phases) |
| `warnings` | list of messages to show to the user |

Notes:
- Without `rate` there is no cost.
- `sloc`, `fp`, `object`, `cocomo2_app` and `ai_china` have no duration unless `developers` or `schedule` is given.
- For COCOMO II, `average_team` uses development effort only. If the project contains only automatically translated code, the effort is returned, while `duration_months` and `average_team` are `null` because COCOMO II defines no schedule for translation.

### Errors and warnings
- Invalid requests raise `ValueError` with a readable message. This includes:
  - unknown methods, engines or input names, and inputs that a method does not use;
  - missing required inputs, and contradictory inputs (for example both `eaf` and `drivers`);
  - unknown ratings, numbers outside their range, non-numeric values and wrongly shaped lists;
  - `ai_nasa` with the `organic` mode, because the NASA93 training data has no organic projects;
  - results that exceed the numeric range.
- Passing `None` for an optional input is the same as omitting it.
- `warnings` are returned with a valid result, for example when a size is outside the training range of a learned model. They should be shown to the user.

## 2. REST API

Start the application from the repository root with `python -m uvicorn backend.main:app`. The API and the
frontend are then available at <http://127.0.0.1:8000>; interactive API documentation is at `/docs`.

| Method | Path | Purpose |
| --- | --- | --- |
| GET | /health | Service availability: `{"status": "ok"}` |
| GET | /metadata | Supported methods (size unit, engines, inputs), modes, rating levels per driver, object-point productivity, language tables, default hours per PM, result fields and units |
| POST | /estimate | One estimate: calls `estimate()` once |
| POST | /estimate/compare | Several estimates for the same project: calls `estimate()` for each item |
| GET | /case-study | The University Library case study, calculated by `library_case_study()` from its documented assumptions |

The frontend builds its forms from `/metadata` and its case-study page from `/case-study`, so it does not
copy rating tables or results from the engine.

### POST /estimate

Request:
```json
{
  "method": "basic",
  "size": 5.7222,
  "engine": "formula",
  "inputs": {"mode": "organic", "rate": 800, "function_points": 190.74}
}
```

Response (200), the `estimate()` result returned unchanged:
```json
{
  "method": "basic",
  "engine": "formula",
  "provenance": "formula",
  "basis": "COCOMO I basic: 2.4 x KLOC^1.05",
  "loc": 5722.2,
  "kloc": 5.7222,
  "function_points": 190.74,
  "object_points": null,
  "new_object_points": null,
  "effort_pm": 14.984850911344257,
  "effort_hours": 2277.697338524327,
  "hours_per_pm": 152.0,
  "duration_months": 6.99339293884487,
  "duration_basis": "2.5 x PM^0.38",
  "average_team": 2.142715423312017,
  "labor_cost": 11987.880729075405,
  "cost_per_loc": 2.0949775836348614,
  "cost_per_fp": 62.84932750904584,
  "details": {"mode": "organic", "eaf": 1.0, "driver_levels": {}},
  "warnings": []
}
```

Learned historical estimate, request `{"method": "ai_china", "size": 190.74, "inputs": {"rate": 800, "developers": 2}}`, main response fields:
```json
{
  "method": "ai_china",
  "engine": "ai",
  "provenance": "learned_historical",
  "effort_pm": 9.574754279819572,
  "effort_hours": 1455.3626505325751,
  "duration_months": 4.787377139909786,
  "duration_basis": "effort / developers",
  "average_team": 2.0,
  "labor_cost": 7659.8034238556575,
  "cost_per_fp": 40.15834866234485,
  "warnings": []
}
```

`size` must be a number or `null`; values such as `true` or `"5"` are rejected rather than converted.
The keys `method`, `size` and `engine` belong at the top level, not inside `inputs`.

Every error is HTTP 422 with one readable message in `detail`:
```json
{"detail": "ai_nasa supports ['embedded', 'semidetached'] only; NASA93 training data has no organic projects"}
```
This applies both to invalid inputs reported by `estimate()` and to malformed requests (for example a missing
`method` gives `{"detail": "method: Field required"}`).

### POST /estimate/compare

The request has an `estimates` array of `/estimate` request bodies. The response has an `estimates` array with one result or one `{"detail": ...}` error per item, in the same order.

### GET /case-study

Returns `project`, `status`, `assumptions`, `size` (UFC, VAF, FP, LOC, KLOC), `object_points`, `estimates`
(15 rows: label, method, engine, provenance, effort, hours, duration, team and costs) and `not_applicable`
(methods that cannot be used for the project, with the reason). The values are identical to
[library_case_study.json](library_case_study.json).

### Rules shared by the backend and frontend
- `estimate()` performs every calculation. The backend and frontend do not repeat formulas or contain fixed results.
- Result fields keep their names and units. `rate` is in the user's currency; no currency conversion is performed.
- `null` values are shown as unavailable ("—"), never replaced with zero, and `warnings` are shown to the user.
- An AI estimate of duration exists only where the result provides one. For example, `ai_china` gives a duration only when `developers` or `schedule` is supplied.
- CORS: the frontend is served by the backend (same origin). For development, a frontend served separately from
  `localhost` or `127.0.0.1` on any port is also allowed.
