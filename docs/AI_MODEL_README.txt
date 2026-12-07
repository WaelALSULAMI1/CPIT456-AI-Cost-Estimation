CPIT456 AI ESTIMATION MODEL — USER AND INTEGRATION GUIDE

1. OVERVIEW

Our AI estimation model calculates software size, effort, duration, average team size
and labor cost with the COCOMO I and COCOMO II methods studied in CPIT456. It is the
estimation engine of our group's software estimation system: the backend calls it, and
the frontend displays its results.

The model offers two kinds of estimation through one function, estimate():
- Formula estimation evaluates the published COCOMO and course equations.
- Learned (AI) estimation uses parameters learned from data. Six formula surrogates
  learned the equations from 24,000 synthetic examples, and two historical models
  learned effort from real projects in the NASA93 and China datasets.

Supported methods:
 sloc            effort from lines of code and productivity
 fp              function points (from counts or an adjusted FP value), with conversion to LOC
 object          object points with reuse
 cocomo2_app     COCOMO II Application Composition (object points)
 basic           COCOMO I Basic
 intermediate    COCOMO I Intermediate (15 cost drivers)
 detailed        COCOMO I Detailed (course phase method)
 cocomo2_early   COCOMO II Early Design (7 effort multipliers, reuse)
 cocomo2_post    COCOMO II Post-Architecture (17 effort multipliers, reuse)
 ai_nasa         historical model trained on NASA93 projects (semidetached and embedded)
 ai_china        historical model trained on China projects (function points)

The design, training and evaluation are described in AI_TRAINING_REPORT.txt. The full
parameter reference and the proposed REST API are in api-contract.md.


2. FILES

 models/course_estimation.py         the estimation module (single source of truth)
 models/course_estimation.json       trained weights; must stay next to the module
 training/course_study.py            training, evaluation and validation script
 training/test_course_estimation.py  regression tests
 training/requirements.txt           Python dependencies
 datasets/                           NASA93 and China data with attribution
 docs/                               this guide, the training report and the results


3. SETUP

The module needs Python 3.10 or later and NumPy. Training also needs pandas and
scikit-learn. From the repository root:

    pip install -r training/requirements.txt


4. USAGE EXAMPLES

Run from the repository root. The comments show the printed output.

    import json
    import sys

    sys.path.insert(0, 'models')
    import course_estimation as ce

    scale_ratings = {'prec': 'n', 'flex': 'n', 'resl': 'n', 'team': 'n', 'pmat': 'n'}
    post_drivers = {name: 'n' for name in ce.POST_EM}          # all 17 drivers nominal
    cocomo1_drivers = {name: 'n' for name in ce.COCOMO1_EM}    # all 15 drivers nominal

    # Conventional formula estimation (the default engine)
    post = ce.estimate('cocomo2_post', 5.7222, scale_ratings=scale_ratings, drivers=post_drivers, rate=800)
    print(round(post['effort_pm'], 2), round(post['duration_months'], 2),
          round(post['average_team'], 2), round(post['labor_cost'], 2))        # 20.02 9.52 2.1 16015.09

    # Learned estimation: the trained surrogate of the same method
    learned = ce.estimate('cocomo2_post', 5.7222, engine='ai', scale_ratings=scale_ratings,
                          drivers=post_drivers, rate=800)
    print(learned['provenance'], round(learned['effort_pm'], 2))               # learned_surrogate 20.02

    # Historical AI models learned from real projects
    china = ce.estimate('ai_china', 190.74, rate=800)
    print(china['provenance'], round(china['effort_hours']), round(china['effort_pm'], 2))  # learned_historical 1455 9.57
    nasa = ce.estimate('ai_nasa', 40, mode='semidetached', drivers={**cocomo1_drivers, 'cplx': 'h'}, rate=800)
    print(round(nasa['effort_pm'], 2), round(nasa['details']['intermediate_cocomo_pm'], 2),
          round(nasa['duration_months'], 2))                                   # 224.45 214.85 16.63

    # Function points from counts, converted to lines of code
    fp = ce.estimate('fp', counts=[[0, 12, 0], [0, 7, 0], [0, 10, 0], [0, 5, 0], [0, 2, 0]],
                     factors=[3, 3, 2, 3, 2, 4, 2, 3, 3, 2, 4, 2, 1, 3], productivity=6.5,
                     language='Object-oriented languages', language_table='library_tool')
    print(round(fp['function_points'], 2), round(fp['loc'], 1), round(fp['effort_pm'], 2),
          fp['duration_months'])                                               # 190.74 5722.2 29.34 None

    # Comparing methods for the same project; None means "not available from these inputs"
    calls = [
        ('COCOMO I Basic', 'basic', dict(mode='organic')),
        ('COCOMO I Intermediate', 'intermediate', dict(mode='organic', drivers=cocomo1_drivers)),
        ('COCOMO II Post-Architecture', 'cocomo2_post', dict(scale_ratings=scale_ratings, drivers=post_drivers)),
    ]
    for label, method, inputs in calls:
        result = ce.estimate(method, 5.7222, rate=800, **inputs)
        months = '-' if result['duration_months'] is None else round(result['duration_months'], 2)
        print(f"{label}: {result['effort_pm']:.2f} PM, {months} months, {result['labor_cost']:.2f} USD")
    # COCOMO I Basic: 14.98 PM, 6.99 months, 11987.88 USD
    # COCOMO I Intermediate: 19.98 PM, 7.8 months, 15983.84 USD
    # COCOMO II Post-Architecture: 20.02 PM, 9.52 months, 16015.09 USD

    # Invalid input raises ValueError with a readable message
    try:
        ce.estimate('ai_nasa', 5.7222, mode='organic', drivers=cocomo1_drivers)
    except ValueError as error:
        print('Error:', error)   # Error: ai_nasa supports ['embedded', 'semidetached'] only; ...

    # Results are JSON-compatible and can be returned by an API as they are
    print(json.dumps(post, allow_nan=False)[:40])                             # {"method": "cocomo2_post", "engine": "fo


5. FORMULA AND LEARNED ESTIMATION

The engine argument selects how an estimate is calculated:
- engine='formula' is the default for the course methods. It evaluates the equations
  directly.
- engine='ai' must be requested explicitly for the course methods basic, intermediate,
  cocomo2_early, cocomo2_post, fp, object and cocomo2_app. The estimate is then
  calculated from the learned coefficients in course_estimation.json.
- ai_nasa and ai_china always use their learned models, so their engine is 'ai'.
- sloc and detailed are formula methods only.
The provenance field of each result shows what produced it: formula, learned_surrogate
or learned_historical. Any other engine value raises a ValueError.


6. RESULTS

Each call returns a dictionary with the same 20 fields. The main fields are:
 effort_pm, effort_hours       effort in person-months and person-hours
 duration_months               schedule in calendar months
 average_team                  average number of people (effort / duration)
 labor_cost                    effort x rate (rate = cost per person-month)
 cost_per_loc, cost_per_fp     labor cost per line of code and per function point
 loc, kloc, function_points    size used by the method
 warnings                      messages to show to the user, such as sizes outside the training range
 details                       intermediate values such as EAF, exponents and driver levels
The default is 152 hours per person-month (the COCOMO definition); pass hours_per_pm to
use another value. A field is None when the inputs do not determine it: there is no cost
without a rate, and no duration for sloc, fp, object or ai_china without developers or
schedule. The complete list of inputs, outputs and errors is in api-contract.md.

For integration, the backend should:
- call estimate() and return the result, instead of implementing the equations again;
- show ValueError messages as validation errors;
- display None values as "not available";
- display warnings next to the estimate.


7. TESTING AND TRAINING

    python training/test_course_estimation.py     # runs the 14 regression test groups
    python training/course_study.py               # retrains and re-evaluates all models

The tests use the trained weights and need only NumPy. The training script fits all
models (about 20 seconds), runs the tests on the new weights and replaces
models/course_estimation.json only if every check passes. Retraining is not needed to
use the model.


8. EVALUATION SUMMARY

- Formula surrogates: all 6,000 unseen synthetic test cases are within 3% of the
  equations. This shows that the models learned the equations correctly.
- Historical models, cross-validation on real projects: the NASA model estimates 62% of
  projects within 25% of the actual effort (Intermediate COCOMO: 59%). The China model
  estimates 20% of projects within 25%.
- University Library case study: COCOMO I Intermediate and COCOMO II Post-Architecture
  give 19.98 and 20.02 person-months, with schedules of 7.80 and 9.52 months.
The detailed results and their discussion are in AI_TRAINING_REPORT.txt.

AI-generated estimates may contain errors. Verify your inputs and review the results
before using them for project planning. Estimates support planning; they do not
guarantee actual project outcomes.
