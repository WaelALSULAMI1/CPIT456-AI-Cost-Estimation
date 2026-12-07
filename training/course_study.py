"""Train, validate and promote models/course_estimation.json (version 2).

1. Surrogates learn the course equations from unique formula-generated examples and
   are scored on disjoint unique synthetic tests (equation recovery only).
2. NASA93 and China historical models are chosen by nested validation on real
   development projects. Frozen holdouts are scored once afterwards, never for choices.
3. Candidate weights are written separately, tested in this process, in a fresh
   process and in a relocated copy, and promoted only when every check passes.
Run: python course_study.py   (needs numpy, pandas and scikit-learn; see requirements.txt)
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.linear_model import HuberRegressor, LinearRegression, Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error, median_absolute_error, r2_score
from sklearn.model_selection import GroupKFold, KFold, LeaveOneGroupOut, RepeatedKFold

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'models'))
import course_estimation as ce  # noqa: E402
import test_course_estimation as tests  # noqa: E402

DATA, DOCS = ROOT / 'datasets', ROOT / 'docs'
ACTIVE = ROOT / 'models' / 'course_estimation.json'
CANDIDATE = ROOT / 'models' / 'course_estimation_candidate.json'
EVALUATION = DOCS / 'course_v2_evaluation.json'
SEED = 20261207
N_TRAIN, N_TEST = 4000, 1000
NASA_GRID = ([('additive', {}), ('ratio', {})]
             + [(kind, {'alpha': a}) for kind in ('residual_ridge', 'learned_cocomo') for a in (0.3, 3.0, 30.0)]
             + [('residual_gbm', {'n_estimators': n, 'max_depth': d}) for n in (50, 150) for d in (1, 2)])
CHINA_GRID = ([('power_law', {}), ('huber_power_law', {})]
              + [('gbm', {'n_estimators': n, 'max_depth': d}) for n in (100, 300) for d in (1, 2)])
NASA_BASIS = {
    'additive': 'Intermediate COCOMO I plus a learned additive offset (NASA93)',
    'ratio': 'Intermediate COCOMO I times a learned calibration ratio (NASA93)',
    'residual_ridge': 'Intermediate COCOMO I times a ridge-regression residual correction (NASA93)',
    'learned_cocomo': 'Ridge log-linear effort model on size, mode and EAF (NASA93)',
    'residual_gbm': 'Intermediate COCOMO I times a gradient-boosted residual correction (NASA93)',
}
CHINA_BASIS = {
    'power_law': 'Least-squares power law of effort hours on adjusted FP (China)',
    'huber_power_law': 'Huber-robust power law of effort hours on adjusted FP (China)',
    'gbm': 'Gradient-boosted trees on log adjusted FP (China)',
}


# ---------------------------------------------------------------- data

def load_nasa(part):
    """NASA93 frozen split (part = 'development' or 'holdout'); effort converted at 152 h/PM."""
    frame = pd.read_csv(DATA / f'nasa93_{part}.csv').rename(columns={'equivphyskloc': 'size_kloc'})
    frame['effort_hours'] = (frame.act_effort * ce.HOURS_PER_PM).round(6)  # 10.8 x 152 -> 1641.6, not ...6000000001
    return frame


def load_china(part):
    """China frozen split, Resource code 1 only: effort reported for the development team alone."""
    frame = pd.read_csv(DATA / f'china_{part}.csv')
    frame = frame[frame.Resource == 1].reset_index(drop=True)
    return frame.rename(columns={'AFP': 'size_fp', 'Effort': 'effort_hours'})


def scores(actual, predicted):
    actual, predicted = np.asarray(actual, float), np.asarray(predicted, float)
    relative = np.abs(predicted - actual) / actual
    result = dict(MAE=float(mean_absolute_error(actual, predicted)),
                  RMSE=float(np.sqrt(mean_squared_error(actual, predicted))),
                  R2=float(r2_score(actual, predicted)) if len(actual) > 1 else float('nan'),
                  MAPE=float(np.mean(relative) * 100), MedAE=float(median_absolute_error(actual, predicted)))
    result.update({f'{name}_PM152': result[name] / ce.HOURS_PER_PM for name in ('MAE', 'RMSE', 'MedAE')})
    result.update(MdMRE=float(100 * np.median(relative)), PRED25=float(100 * np.mean(relative <= 0.25)))
    return result


# ---------------------------------------------------------------- surrogates of the course equations

def log_uniform(rng, low, high):
    return float(np.exp(rng.uniform(np.log(low), np.log(high))))


def random_levels(table, rng):
    return {name: str(rng.choice(list(levels))) for name, levels in table.items()}


def random_case(method, rng):
    if method in ('basic', 'intermediate'):
        call = dict(method=method, size=log_uniform(rng, 0.5, 1000), mode=str(rng.choice(ce.MODES)))
        if method == 'intermediate':
            call['drivers'] = random_levels(ce.COCOMO1_EM, rng)
        return call
    if method in ('cocomo2_early', 'cocomo2_post'):
        table = ce.EARLY_EM if method == 'cocomo2_early' else ce.POST_EM
        return dict(method=method, size=log_uniform(rng, 0.5, 1000),
                    scale_ratings=random_levels(ce.SCALE_VALUES, rng), drivers=random_levels(table, rng))
    if method == 'fp':
        counts = rng.integers(0, int(rng.integers(1, 60)) + 1, (5, 3))
        counts[rng.integers(5), rng.integers(3)] += 1
        return dict(method='fp', counts=counts.tolist(), factors=rng.integers(0, 6, 14).tolist(),
                    productivity=round(float(rng.uniform(2, 30)), 2))
    return dict(method='object', object_counts=rng.integers(0, 20, 7).tolist(), reuse=int(rng.integers(0, 100)),
                productivity=str(rng.choice(list(ce.OBJECT_PROD))))


def model_inputs(method, result):
    """Effort features, schedule features and size exactly as the runtime surrogate sees them."""
    d = result['details']
    if method in ('basic', 'intermediate'):
        return (ce.cocomo1_features(result['kloc'], d['mode'], d['driver_levels']),
                ce.cocomo1_schedule_features(d['mode'], result['effort_pm']), result['kloc'])
    if method in ('cocomo2_early', 'cocomo2_post'):
        return (ce.cocomo2_features(result['kloc'], d['scale_levels'], d['driver_levels']),
                ce.cocomo2_schedule_features(d['nominal_schedule_pm'], d['scale_levels'], d['driver_levels']['sced']),
                result['kloc'])
    if method == 'fp':
        return ce.ratio_features(result['function_points'], d['productivity_fp_per_pm']), None, result['function_points']
    return ce.ratio_features(result['new_object_points'], d['productivity_op_per_pm']), None, result['new_object_points']


def draw(method, rng, n, exclude=frozenset()):
    """n cases with unique effective model inputs, none of which appear in exclude."""
    rows, keys = [], set()
    while len(rows) < n:
        call = random_case(method, rng)
        result = ce.estimate(**call)
        if result['effort_pm'] <= 0:
            continue
        features, schedule, size = model_inputs(method, result)
        key = tuple(sorted((name, round(value, 9)) for name, value in features.items()))
        if key in keys or key in exclude:
            continue
        keys.add(key)
        rows.append(dict(call=call, result=result, features=features, schedule=schedule, size=size))
    return rows, keys


def fit_head(feature_rows, targets):
    """Least squares of log(target) on the features: one learned coefficient per feature."""
    names = sorted(set().union(*feature_rows))
    x = np.array([[row.get(name, 0.0) for name in names] for row in feature_rows])
    coef, _, rank, _ = np.linalg.lstsq(x, np.log(targets), rcond=None)
    if rank < len(names):
        raise RuntimeError(f'Surrogate design is rank deficient: {rank} < {len(names)}')
    return {'features': names, 'coef': coef.tolist()}


def train_surrogates(rng):
    surrogates, keys = {}, {}
    for method in ce.SURROGATE_METHODS:
        rows, keys[method] = draw(method, rng, N_TRAIN)
        sizes = [row['size'] for row in rows]
        model = dict(effort=fit_head([r['features'] for r in rows], [r['result']['effort_pm'] for r in rows]),
                     size_range=[min(sizes), max(sizes)], training_cases=len(rows))
        if rows[0]['schedule'] is not None:
            model['schedule'] = fit_head([r['schedule'] for r in rows], [r['result']['duration_months'] for r in rows])
        surrogates[method] = model
    return surrogates, keys


def relative_summary(expected, predicted):
    expected, predicted = np.asarray(expected), np.asarray(predicted)
    relative = np.abs(predicted / expected - 1)
    return dict(cases=int(len(expected)),
                within_percent={str(t): float(100 * np.mean(relative <= t / 100)) for t in (1, 3, 5, 10)},
                mean_relative_error_percent=float(100 * relative.mean()),
                max_relative_error_percent=float(100 * relative.max()),
                mae=float(np.mean(np.abs(predicted - expected))))


def evaluate_surrogates(train_keys, rng):
    report = {}
    for method in ce.SURROGATE_METHODS:
        rows, test_keys = draw(method, rng, N_TEST, exclude=train_keys[method])
        assert len(test_keys) == N_TEST and not test_keys & train_keys[method]
        learned = [ce.estimate(**row['call'], engine='ai') for row in rows]
        report[method] = dict(
            unique_test_inputs=len(test_keys), overlap_with_training=0,
            effort_pm=relative_summary([r['result']['effort_pm'] for r in rows], [p['effort_pm'] for p in learned]))
        if rows[0]['schedule'] is not None:
            report[method]['duration_months'] = relative_summary(
                [r['result']['duration_months'] for r in rows], [p['duration_months'] for p in learned])
    return report


# ---------------------------------------------------------------- historical models (real projects)

def export_tree(tree):
    return dict(feature=tree.feature.tolist(), threshold=tree.threshold.tolist(), left=tree.children_left.tolist(),
                right=tree.children_right.tolist(), value=tree.value[:, 0, 0].tolist())


def ridge_model(x, y, alpha):
    mean, scale = x.mean(axis=0), x.std(axis=0)
    scale[scale == 0] = 1.0
    ridge = Ridge(alpha=alpha).fit((x - mean) / scale, y)
    coef = ridge.coef_ / scale
    model = dict(intercept=float(ridge.intercept_ - coef @ mean), coef=coef.tolist())
    assert np.allclose(model['intercept'] + x @ coef, ridge.predict((x - mean) / scale))
    return model


def boosted_model(x, y, params):
    gbm = GradientBoostingRegressor(n_estimators=params['n_estimators'], max_depth=params['max_depth'],
                                    learning_rate=0.05, subsample=0.8, min_samples_leaf=4, random_state=SEED).fit(x, y)
    model = dict(intercept=float(gbm.init_.constant_.ravel()[0]), coef=[0.0] * x.shape[1], learning_rate=0.05,
                 trees=[export_tree(e.tree_) for e in gbm.estimators_[:, 0]])
    assert np.allclose([ce.log_score(model, row) for row in x], gbm.predict(x), rtol=1e-9, atol=1e-9)
    return model


def nasa_data(frame):
    levels = [ce.driver_levels(ce.COCOMO1_EM, {d: row[d] for d in ce.COCOMO1_EM}) for _, row in frame.iterrows()]
    eaf = np.array([ce.multiplier_product(ce.COCOMO1_EM, level) for level in levels])
    kloc, mode = frame.size_kloc.to_numpy(float), frame['mode'].to_numpy(str)
    baseline = np.array([ce.cocomo1_effort(k, m, e) for k, m, e in zip(kloc, mode, eaf)])
    return dict(kloc=kloc, mode=mode, eaf=eaf, baseline=baseline, hours=frame.effort_hours.to_numpy(float),
                x=np.array([ce.nasa_vector(k, m, e) for k, m, e in zip(kloc, mode, eaf)]),
                groups=frame.projectname.to_numpy(str))


def fit_nasa(config, data, idx):
    kind, params = config
    x, pm, base = data['x'][idx], data['hours'][idx] / ce.HOURS_PER_PM, data['baseline'][idx]
    model = dict(kind=kind, params=params, anchor='none' if kind == 'learned_cocomo' else 'intermediate',
                 intercept=0.0, coef=[0.0] * x.shape[1])
    if kind == 'additive':
        model['offset_pm'] = float(np.median(pm - base))
    elif kind == 'ratio':
        model['intercept'] = float(np.mean(np.log(pm / base)))
    elif kind == 'residual_gbm':
        model.update(boosted_model(x, np.log(pm / base), params))
    else:
        model.update(ridge_model(x, np.log(pm) if kind == 'learned_cocomo' else np.log(pm / base), params['alpha']))
    return model


def predict_nasa(model, data, idx):
    return np.array([ce.nasa_effort(model, data['kloc'][i], data['mode'][i], data['eaf'][i])[0]
                     for i in idx]) * ce.HOURS_PER_PM


def china_data(frame):
    size = frame.size_fp.to_numpy(float)
    return dict(size=size, x=np.log(size)[:, None], hours=frame.effort_hours.to_numpy(float))


def fit_china(config, data, idx):
    kind, params = config
    x, y = data['x'][idx], np.log(data['hours'][idx])
    model = dict(kind=kind, params=params)
    if kind == 'gbm':
        model.update(boosted_model(x, y, params))
    else:
        regressor = HuberRegressor(max_iter=1000) if kind == 'huber_power_law' else LinearRegression()
        regressor.fit(x, y)
        model.update(intercept=float(regressor.intercept_), coef=regressor.coef_.tolist())
    return model


def predict_china(model, data, idx):
    return np.exp([ce.log_score(model, data['x'][i]) for i in idx])


def select(grid, fit, predict, data, idx, inner):
    """Choose the configuration with the lowest pooled inner out-of-fold MAE (hours)."""
    table = []
    for config in grid:
        predicted = np.empty(len(idx))
        for train, valid in inner(idx):
            predicted[valid] = predict(fit(config, data, idx[train]), data, idx[valid])
        table.append(dict(kind=config[0], params=config[1],
                          inner_mae_hours=float(np.mean(np.abs(predicted - data['hours'][idx])))))
    best = min(table, key=lambda row: row['inner_mae_hours'])
    return (best['kind'], best['params']), table


def nested(name, grid, fit, predict, data, outer, inner, baseline=None):
    folds, out_of_fold = [], []
    for fold, (train, valid) in enumerate(outer):
        config, _ = select(grid, fit, predict, data, train, inner)
        predicted = predict(fit(config, data, train), data, valid)
        actual = data['hours'][valid]
        row = dict(dataset=name, fold=fold, training=len(train), validation=len(valid),
                   selected=f'{config[0]} {json.dumps(config[1])}', **scores(actual, predicted))
        if baseline is not None:
            row.update({f'baseline_{k}': v for k, v in scores(actual, baseline[valid]).items()})
        folds.append(row)
        out_of_fold.append((actual, predicted, None if baseline is None else baseline[valid]))
    frame = pd.DataFrame(folds)
    keys = ['MAE', 'RMSE', 'R2', 'MedAE', 'MAPE', 'MdMRE', 'PRED25']
    summary = dict(fold_mean={k: float(frame[k].mean()) for k in keys}, fold_sd={k: float(frame[k].std()) for k in keys},
                   pooled=scores(np.concatenate([a for a, _, _ in out_of_fold]),
                                 np.concatenate([p for _, p, _ in out_of_fold])),
                   selections=frame.selected.value_counts().to_dict())
    if baseline is not None:
        summary['baseline_fold_mean'] = {k: float(frame[f'baseline_{k}'].mean()) for k in keys}
        summary['baseline_pooled'] = scores(np.concatenate([a for a, _, _ in out_of_fold]),
                                            np.concatenate([b for _, _, b in out_of_fold]))
    return summary, frame


def fixed_config_diagnostics(grid, fit, predict, data, outer):
    """Every configuration on the outer folds. Optimistic if used for choosing; reported for context."""
    rows = []
    for config in grid:
        maes = [np.mean(np.abs(predict(fit(config, data, t), data, v) - data['hours'][v])) for t, v in outer]
        rows.append(dict(kind=config[0], params=config[1], outer_fold_mean_mae_hours=float(np.mean(maes))))
    return rows


def nasa_study():
    frame = load_nasa('development')
    data = nasa_data(frame)
    outer = list(GroupKFold(3).split(frame, groups=frame.projectname))
    for train, valid in outer:
        assert not set(data['groups'][train]) & set(data['groups'][valid])

    def inner(idx):
        return list(LeaveOneGroupOut().split(idx, groups=data['groups'][idx]))

    baseline = data['baseline'] * ce.HOURS_PER_PM
    summary, folds = nested('NASA93', NASA_GRID, fit_nasa, predict_nasa, data, outer, inner, baseline)
    every = np.arange(len(frame))
    config, final_table = select(NASA_GRID, fit_nasa, predict_nasa, data, every, inner)
    model = fit_nasa(config, data, every)
    model.update(supported_modes=sorted(set(data['mode'])), size_range=[float(data['kloc'].min()), float(data['kloc'].max())],
                 basis=NASA_BASIS[config[0]], training_records=int(len(frame)), hours_per_pm=ce.HOURS_PER_PM,
                 nested_validation=dict(outer='GroupKFold(3) by project family (study_data.splits)',
                                        inner='LeaveOneGroupOut over training families', **summary))
    diagnostics = dict(final_selection_table=final_table,
                       fixed_configurations=fixed_config_diagnostics(NASA_GRID, fit_nasa, predict_nasa, data, outer))
    return model, folds, diagnostics


def china_study():
    frame = load_china('development')
    data = china_data(frame)
    outer = list(RepeatedKFold(n_splits=3, n_repeats=3, random_state=SEED).split(frame))

    def inner(idx):
        return list(KFold(5, shuffle=True, random_state=SEED).split(idx))

    summary, folds = nested('China', CHINA_GRID, fit_china, predict_china, data, outer, inner)
    every = np.arange(len(frame))
    config, final_table = select(CHINA_GRID, fit_china, predict_china, data, every, inner)
    model = fit_china(config, data, every)
    model.update(size_range=[float(data['size'].min()), float(data['size'].max())], basis=CHINA_BASIS[config[0]],
                 training_records=int(len(frame)), target='person-hours',
                 nested_validation=dict(outer='RepeatedKFold(3 folds x 3 repeats) (study_data.splits)',
                                        inner='KFold(5) inside each outer training part', **summary))
    diagnostics = dict(final_selection_table=final_table,
                       fixed_configurations=fixed_config_diagnostics(CHINA_GRID, fit_china, predict_china, data, outer))
    return model, folds, diagnostics


def holdout_scores():
    """Scored once after selection with the weights in ce.ARTIFACT. No choice depends on them."""
    nasa = load_nasa('holdout')
    supported = nasa[nasa['mode'].isin(ce.load_model()['historical']['nasa']['supported_modes'])]
    data = nasa_data(supported)
    learned = [ce.estimate('ai_nasa', k, mode=m, eaf=e)['effort_hours']
               for k, m, e in zip(data['kloc'], data['mode'], data['eaf'])]
    china = load_china('holdout')
    return dict(
        note='Previously revealed holdouts; scored after selection was frozen; not a fresh confirmation.',
        nasa_supported_modes=dict(records=len(supported), excluded_organic=int(len(nasa) - len(supported)),
                                  v2_ai_nasa=scores(data['hours'], learned),
                                  intermediate_cocomo=scores(data['hours'], data['baseline'] * ce.HOURS_PER_PM)),
        china=dict(records=len(china), v2_ai_china=scores(
            china.effort_hours, [ce.estimate('ai_china', s)['effort_hours'] for s in china.size_fp])))


# ---------------------------------------------------------------- validation and promotion

def relocated_check(weights):
    """Run the case study from a copy of the two runtime files, with only NumPy importable."""
    code = ("import sys, course_estimation as ce\nfrom pathlib import Path\n"
            "assert ce.ARTIFACT.parent == Path.cwd().resolve()\n"
            "case = ce.library_case_study()\n"
            "assert not {'pandas', 'sklearn', 'scipy'} & set(sys.modules), 'runtime imported training libraries'\n"
            "print(len(case['estimates']), 'rows')\n")
    with tempfile.TemporaryDirectory() as folder:
        shutil.copy2(Path(ce.__file__), Path(folder) / 'course_estimation.py')
        shutil.copy2(weights, Path(folder) / 'course_estimation.json')
        env = dict(os.environ, PYTHONPATH=str(Path(np.__file__).resolve().parents[1]))
        done = subprocess.run([sys.executable, '-c', code], capture_output=True, text=True, cwd=folder, env=env)
    return dict(returncode=done.returncode, output=(done.stdout + done.stderr).strip()[-2000:])


def run_checks(weights, surrogate_report):
    checks = {'tests_in_process': tests.run(weights)}
    ce.ARTIFACT = weights
    checks['case_study_rows'] = len(json.loads(json.dumps(ce.library_case_study(), allow_nan=False))['estimates'])
    fresh = subprocess.run([sys.executable, tests.__file__, str(weights)],
                           capture_output=True, text=True, cwd=tempfile.gettempdir(), env=dict(os.environ))
    checks['tests_fresh_process'] = dict(returncode=fresh.returncode, output=(fresh.stdout + fresh.stderr).strip()[-2000:])
    checks['relocated_runtime'] = relocated_check(weights)
    checks['surrogate_97_within_3'] = all(
        head['within_percent']['3'] >= 97 for method in surrogate_report.values()
        for head in method.values() if isinstance(head, dict))
    passed = (not checks['tests_in_process'] and checks['tests_fresh_process']['returncode'] == 0
              and checks['relocated_runtime']['returncode'] == 0 and checks['surrogate_97_within_3'])
    return passed, checks


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def promote():
    """Keep a copy of the current weights in preservation/ unless already kept, then activate the candidate."""
    preserved = ROOT / 'preservation'
    candidate = json.loads(CANDIDATE.read_text(encoding='utf-8'))
    active = json.loads(ACTIVE.read_text(encoding='utf-8')) if ACTIVE.exists() else None
    if active and active != candidate and not any(json.loads(p.read_text(encoding='utf-8')) == active
                                                  for p in preserved.glob('course_estimation_*.json')):
        preserved.mkdir(exist_ok=True)
        shutil.copy2(ACTIVE, preserved / f'course_estimation_before_{date.today():%Y%m%d}.json')
    shutil.copy2(CANDIDATE, ACTIVE)
    failures = tests.run(ACTIVE)
    if failures:
        raise RuntimeError(f'Promoted weights failed tests: {failures}')
    CANDIDATE.unlink()


def run():
    rng = np.random.default_rng(SEED)
    surrogates, train_keys = train_surrogates(rng)
    nasa, nasa_folds, nasa_diagnostics = nasa_study()
    china, china_folds, china_diagnostics = china_study()
    CANDIDATE.write_text(json.dumps(dict(
        version=2, created=str(date.today()), hours_per_pm=ce.HOURS_PER_PM, surrogates=surrogates,
        historical=dict(nasa=nasa, china=china),
        notes='Surrogates reproduce course equations; historical models are learned from real projects.'),
        indent=1, default=float), encoding='utf-8')
    ce.ARTIFACT = CANDIDATE
    surrogate_report = evaluate_surrogates(train_keys, np.random.default_rng(SEED + 1))
    holdout = holdout_scores()
    passed, checks = run_checks(CANDIDATE, surrogate_report)
    candidate_sha = sha256(CANDIDATE)
    DOCS.mkdir(exist_ok=True)
    if passed:
        promote()
        ce.ARTIFACT = ACTIVE
        (DOCS / 'library_case_study.json').write_text(json.dumps(ce.library_case_study(), indent=2), encoding='utf-8')
    pd.concat([nasa_folds, china_folds]).to_csv(DOCS / 'course_v2_nested_folds.csv', index=False)
    EVALUATION.write_text(json.dumps(dict(
        candidate_sha256=candidate_sha, promoted=passed, checks=checks, surrogates=surrogate_report,
        nasa=dict(selected=f"{nasa['kind']} {json.dumps(nasa['params'])}", nested=nasa['nested_validation'], **nasa_diagnostics),
        china=dict(selected=f"{china['kind']} {json.dumps(china['params'])}", nested=china['nested_validation'],
                   **china_diagnostics),
        holdout=holdout), indent=2, default=float), encoding='utf-8')
    print(json.dumps(dict(promoted=passed, nasa=nasa['kind'], china=china['kind'], checks=checks), indent=2, default=str))
    if not passed:
        raise SystemExit('Candidate weights were NOT promoted; see ' + str(EVALUATION))


if __name__ == '__main__':
    run()
