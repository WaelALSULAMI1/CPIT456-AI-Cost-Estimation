# API Contract

Status: proposed initial contract. Final ML features depend on dataset inspection; coordinate changes before implementation.

| Method | Path | Purpose |
| --- | --- | --- |
| GET | /health | Service availability |
| GET | /metadata | Supported inputs, units, model variants and ML readiness |
| POST | /estimate/ai | ML estimate |
| POST | /estimate/cocomo | COCOMO estimate |
| POST | /estimate/compare | Compare COCOMO I, COCOMO II and ML |

## Common request fields
- size_kloc: positive number, thousands of source lines.
- monthly_cost_per_person: nonnegative number, in the selected currency.
- currency: currency code, e.g. SAR.
- cocomo_i: object containing mode and applicable cost drivers.
- cocomo_ii: object containing applicable scale factors and effort multipliers.
- ml_features: object containing model-specific inputs, to be finalized by the ML owner.

The metadata endpoint should describe required fields and allowed values. Each endpoint requires only its applicable fields. If function points are used, convert them with a documented factor and show the resulting size.

## Common estimate response
```json
{
  "method": "cocomo_i",
  "effort_person_months": null,
  "duration_months": null,
  "average_team_size": null,
  "estimated_cost": null,
  "currency": "SAR",
  "assumptions": []
}
```

Null means unavailable, not zero. The example is a schema illustration, not a calculated result. The comparison response contains an estimates array using this structure. Cost equals effort times monthly cost per person; average team size equals effort divided by duration when duration is available. ML duration must not be presented as directly predicted unless the model actually predicts it.

Use FastAPI validation errors for invalid inputs and a clear unavailable response when the model is not ready. Do not silently substitute fake predictions. Coordinate any contract changes with all three members.
