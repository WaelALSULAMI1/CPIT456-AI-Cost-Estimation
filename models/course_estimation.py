"""CPIT456 software estimation: size, effort, duration, team size and cost.

estimate(method, size, engine=None, **inputs) is the public entry point. It returns one
JSON-ready dict with the keys in RESULT_KEYS; outputs the inputs cannot determine are None.

method          size                    main inputs
sloc            LOC                     productivity (LOC/PM); developers or schedule
fp              adjusted FP             productivity (FP/PM) or hours_per_fp; or counts + factors
object          gross object points     productivity (OP/PM or rating vl..vh), reuse %; or object_counts
cocomo2_app     gross object points     same as object (COCOMO II Application Composition)
basic           KLOC                    mode
intermediate    KLOC                    mode, drivers (15 ratings) or eaf
detailed        KLOC                    mode, phase_shares, phase_eafs or phase_drivers
cocomo2_early   new KLOC                scale_ratings or scale_sum, drivers (7), adapted, revl
cocomo2_post    new KLOC                scale_ratings or scale_sum, drivers (17), adapted, revl
ai_nasa         KLOC                    mode (semidetached/embedded), drivers (15) or eaf
ai_china        adjusted FP             -

engine='formula' evaluates the course equations. engine='ai' uses the trained weights in
course_estimation.json beside this file: surrogates that learned the course equations,
and the ai_nasa and ai_china models learned from real projects (their only engine).
Every method also accepts rate (currency per PM) and hours_per_pm (default 152).
Needs Python 3.10+ and NumPy only.
"""
import json
from pathlib import Path

import numpy as np

ARTIFACT = Path(__file__).resolve().with_name('course_estimation.json')
HOURS_PER_PM = 152
ATPROD = 2400
MODES = ('organic', 'semidetached', 'embedded')
LEVELS = ('xl', 'vl', 'l', 'n', 'h', 'vh', 'xh')

BASIC_ABD = {'organic': (2.4, 1.05, 0.38), 'semidetached': (3.0, 1.12, 0.35), 'embedded': (3.6, 1.20, 0.32)}
INTERMEDIATE_A = {'organic': 3.2, 'semidetached': 3.0, 'embedded': 2.8}
COCOMO2_A, COCOMO2_B, COCOMO2_C, COCOMO2_D = 2.94, 0.91, 3.67, 0.28

FP_WEIGHTS = np.array([[3, 4, 6], [4, 5, 7], [3, 4, 6], [7, 10, 15], [5, 7, 10]], dtype=float)
FP_CATEGORIES = ('EI', 'EO', 'EQ', 'ILF', 'EIF')
LANGUAGE_TABLES = {
    'fp_sheet': {'Java': 46, 'C++': 64, 'COBOL': 106, 'Delphi': 18, 'HTML': 14, 'VB 6.0': 32, 'SQL': 12},
    'library_tool': {
        'Assembly': 320, 'C': 128, 'COBOL / Fortran': 105, 'Pascal': 90, 'Ada': 70, 'C++': 64,
        'Visual Basic': 32, 'Object-oriented languages': 30, 'Smalltalk': 22,
        'Code generators (PowerBuilder)': 15, 'SQL / Oracle': 12, 'Spreadsheets': 6,
        'Graphical languages (icons)': 4, 'Java': 46,
    },
}
OBJECT_WEIGHTS = np.array([1, 2, 3, 2, 5, 8, 10], dtype=float)
OBJECT_PROD = {'vl': 4, 'l': 7, 'n': 13, 'h': 25, 'vh': 50}

COCOMO1_EM = {
    'rely': {'vl': 0.75, 'l': 0.88, 'n': 1.00, 'h': 1.15, 'vh': 1.40},
    'data': {'l': 0.94, 'n': 1.00, 'h': 1.08, 'vh': 1.16},
    'cplx': {'vl': 0.70, 'l': 0.85, 'n': 1.00, 'h': 1.15, 'vh': 1.30, 'xh': 1.65},
    'time': {'n': 1.00, 'h': 1.11, 'vh': 1.30, 'xh': 1.66},
    'stor': {'n': 1.00, 'h': 1.06, 'vh': 1.21, 'xh': 1.56},
    'virt': {'l': 0.87, 'n': 1.00, 'h': 1.15, 'vh': 1.30},
    'turn': {'l': 0.87, 'n': 1.00, 'h': 1.07, 'vh': 1.15},
    'acap': {'vl': 1.46, 'l': 1.19, 'n': 1.00, 'h': 0.86, 'vh': 0.71},
    'aexp': {'vl': 1.29, 'l': 1.13, 'n': 1.00, 'h': 0.91, 'vh': 0.82},
    'pcap': {'vl': 1.42, 'l': 1.17, 'n': 1.00, 'h': 0.86, 'vh': 0.70},
    'vexp': {'vl': 1.21, 'l': 1.10, 'n': 1.00, 'h': 0.90},
    'lexp': {'vl': 1.14, 'l': 1.07, 'n': 1.00, 'h': 0.95},
    'modp': {'vl': 1.24, 'l': 1.10, 'n': 1.00, 'h': 0.91, 'vh': 0.82},
    'tool': {'vl': 1.24, 'l': 1.10, 'n': 1.00, 'h': 0.91, 'vh': 0.83},
    'sced': {'vl': 1.23, 'l': 1.08, 'n': 1.00, 'h': 1.04, 'vh': 1.10},
}
COCOMO1_ALIASES = {
    'rsr': 'rely', 'dbs': 'data', 'spc': 'cplx', 'etc': 'time', 'msc': 'stor', 'vmv': 'virt',
    'ctt': 'turn', 'ac': 'acap', 'ae': 'aexp', 'pc': 'pcap', 'vme': 'vexp', 'ple': 'lexp',
    'mpp': 'modp', 'rds': 'sced',
}
SCALE_VALUES = {
    'prec': {'vl': 6.20, 'l': 4.96, 'n': 3.72, 'h': 2.48, 'vh': 1.24, 'xh': 0.00},
    'flex': {'vl': 5.07, 'l': 4.05, 'n': 3.04, 'h': 2.03, 'vh': 1.01, 'xh': 0.00},
    'resl': {'vl': 7.07, 'l': 5.65, 'n': 4.24, 'h': 2.83, 'vh': 1.41, 'xh': 0.00},
    'team': {'vl': 5.48, 'l': 4.38, 'n': 3.29, 'h': 2.19, 'vh': 1.10, 'xh': 0.00},
    'pmat': {'vl': 7.80, 'l': 6.24, 'n': 4.68, 'h': 3.12, 'vh': 1.56, 'xh': 0.00},
}
SCED_PERCENT = {'vl': 75, 'l': 85, 'n': 100, 'h': 130, 'vh': 160}
POST_EM = {
    'rely': {'vl': 0.82, 'l': 0.92, 'n': 1.00, 'h': 1.10, 'vh': 1.26},
    'data': {'l': 0.90, 'n': 1.00, 'h': 1.14, 'vh': 1.28},
    'cplx': {'vl': 0.73, 'l': 0.87, 'n': 1.00, 'h': 1.17, 'vh': 1.34, 'xh': 1.74},
    'ruse': {'l': 0.95, 'n': 1.00, 'h': 1.07, 'vh': 1.15, 'xh': 1.24},
    'docu': {'vl': 0.81, 'l': 0.91, 'n': 1.00, 'h': 1.11, 'vh': 1.23},
    'time': {'n': 1.00, 'h': 1.11, 'vh': 1.29, 'xh': 1.63},
    'stor': {'n': 1.00, 'h': 1.05, 'vh': 1.17, 'xh': 1.46},
    'pvol': {'l': 0.87, 'n': 1.00, 'h': 1.15, 'vh': 1.30},
    'acap': {'vl': 1.42, 'l': 1.19, 'n': 1.00, 'h': 0.85, 'vh': 0.71},
    'pcap': {'vl': 1.34, 'l': 1.15, 'n': 1.00, 'h': 0.88, 'vh': 0.76},
    'pcon': {'vl': 1.29, 'l': 1.12, 'n': 1.00, 'h': 0.90, 'vh': 0.81},
    'apex': {'vl': 1.22, 'l': 1.10, 'n': 1.00, 'h': 0.88, 'vh': 0.81},
    'plex': {'vl': 1.19, 'l': 1.09, 'n': 1.00, 'h': 0.91, 'vh': 0.85},
    'ltex': {'vl': 1.20, 'l': 1.09, 'n': 1.00, 'h': 0.91, 'vh': 0.84},
    'tool': {'vl': 1.17, 'l': 1.09, 'n': 1.00, 'h': 0.90, 'vh': 0.78},
    'site': {'vl': 1.22, 'l': 1.09, 'n': 1.00, 'h': 0.93, 'vh': 0.86, 'xh': 0.80},
    'sced': {'vl': 1.43, 'l': 1.14, 'n': 1.00, 'h': 1.00, 'vh': 1.00},
}
EARLY_EM = {
    'pers': {'xl': 2.12, 'vl': 1.62, 'l': 1.26, 'n': 1.00, 'h': 0.83, 'vh': 0.63, 'xh': 0.50},
    'rcpx': {'xl': 0.49, 'vl': 0.60, 'l': 0.83, 'n': 1.00, 'h': 1.33, 'vh': 1.91, 'xh': 2.72},
    'pdif': {'l': 0.87, 'n': 1.00, 'h': 1.29, 'vh': 1.81, 'xh': 2.61},
    'prex': {'xl': 1.59, 'vl': 1.33, 'l': 1.12, 'n': 1.00, 'h': 0.87, 'vh': 0.74, 'xh': 0.62},
    'fcil': {'xl': 1.43, 'vl': 1.30, 'l': 1.10, 'n': 1.00, 'h': 0.87, 'vh': 0.73, 'xh': 0.62},
    'ruse': {'l': 0.95, 'n': 1.00, 'h': 1.07, 'vh': 1.15, 'xh': 1.24},
    'sced': {'vl': 1.43, 'l': 1.14, 'n': 1.00, 'h': 1.00, 'vh': 1.00},
}
RATING_NAMES = {
    'extra low': 'xl', 'very low': 'vl', 'low': 'l', 'nominal': 'n', 'average': 'n', 'high': 'h',
    'very high': 'vh', 'extra high': 'xh', **{level: level for level in LEVELS},
}
REUSE_INPUTS = ('adapted_kloc', 'dm', 'cm', 'im', 'aa', 'su', 'unfm', 'at')

RESULT_KEYS = (
    'method', 'engine', 'provenance', 'basis', 'loc', 'kloc', 'function_points', 'object_points',
    'new_object_points', 'effort_pm', 'effort_hours', 'hours_per_pm', 'duration_months',
    'duration_basis', 'average_team', 'labor_cost', 'cost_per_loc', 'cost_per_fp', 'details', 'warnings',
)
SURROGATE_METHODS = ('basic', 'intermediate', 'cocomo2_early', 'cocomo2_post', 'fp', 'object')

_MODEL_CACHE = {}


# ---------------------------------------------------------------- input validation

def _number(value, name):
    if isinstance(value, bool) or value is None:
        raise ValueError(f'{name} must be a number')
    try:
        value = float(value)
    except (TypeError, ValueError):
        raise ValueError(f'{name} must be a number') from None
    if not np.isfinite(value):
        raise ValueError(f'{name} must be finite')
    return value


def _positive(value, name):
    value = _number(value, name)
    if value <= 0:
        raise ValueError(f'{name} must be positive')
    return value


def _bounded(value, name, low=0.0, high=np.inf):
    value = _number(value, name)
    if not low <= value <= high:
        raise ValueError(f'{name} must be between {low} and {high}')
    return value


def _array(value, name):
    try:
        return np.asarray(value, dtype=float)
    except (TypeError, ValueError):
        raise ValueError(f'{name} must contain numbers only') from None


def _counts(value, shape, name):
    counts = _array(value, name)
    if counts.shape != shape or not np.isfinite(counts).all() or (counts < 0).any() or (counts % 1).any():
        raise ValueError(f'{name} must be {"x".join(map(str, shape))} nonnegative whole numbers')
    return counts


def _list(value, name):
    if isinstance(value, np.ndarray) and value.ndim == 1:
        return value.tolist()
    if not isinstance(value, (list, tuple)):
        raise ValueError(f'{name} must be a list')
    return list(value)


def _choice(value, options, name):
    if not isinstance(value, str) or value not in options:
        raise ValueError(f'{name} must be one of {list(options)}')
    return value


def _mode(mode):
    key = str(mode).strip().lower().replace('-', '').replace('_', '')
    key = 'semidetached' if key == 'semi' else key
    if key not in MODES:
        raise ValueError('mode must be organic, semidetached or embedded')
    return key


def _level(value, name):
    key = str(value).strip().lower()
    if key not in RATING_NAMES:
        raise ValueError(f'Unknown rating {value!r} for {name}')
    return RATING_NAMES[key]


def driver_levels(table, ratings, aliases=None):
    """Validate one rating for every driver in table; return {driver: level}."""
    if not isinstance(ratings, dict):
        raise ValueError(f'drivers must be a dict with ratings for {sorted(table)}')
    aliases = aliases or {}
    levels = {}
    for key, value in ratings.items():
        name = aliases.get(str(key).strip().lower(), str(key).strip().lower())
        if name in levels:
            raise ValueError(f'Driver {name} is rated twice')
        levels[name] = _level(value, name)
    missing, extra = sorted(set(table) - set(levels)), sorted(set(levels) - set(table))
    if missing or extra:
        raise ValueError(f'drivers must rate exactly {sorted(table)}; missing={missing} extra={extra}')
    for name, level in levels.items():
        if level not in table[name]:
            raise ValueError(f'{name} has no {level} rating; valid: {list(table[name])}')
    return levels


def multiplier_product(table, levels):
    return float(np.prod([table[name][level] for name, level in levels.items()]))


# ---------------------------------------------------------------- size measures

def language_table(name='fp_sheet'):
    return dict(LANGUAGE_TABLES[_choice(name, LANGUAGE_TABLES, 'language_table')])


def fp_to_loc(function_points, language=None, table='fp_sheet', loc_per_fp=None):
    """Backfiring: LOC = FP x LOC-per-FP of a named language or of a supplied ratio."""
    function_points = _bounded(function_points, 'function points')
    ratios = language_table(table)
    if (language is None) == (loc_per_fp is None):
        raise ValueError('Supply exactly one of language or loc_per_fp')
    if language is not None:
        loc_per_fp = ratios[_choice(language, ratios, f'language (from the {table} table)')]
    return function_points * _positive(loc_per_fp, 'loc_per_fp')


def function_size(counts, factors, language=None, table='fp_sheet', loc_per_fp=None):
    """Counts: rows EI, EO, EQ, ILF, EIF; columns simple, average, complex. Factors: 14 GSC 0..5."""
    counts = _counts(counts, (5, 3), 'counts (EI, EO, EQ, ILF, EIF x simple, average, complex)')
    factors = _array(factors, 'factors')
    if factors.shape != (14,) or not np.isin(factors, np.arange(6)).all():
        raise ValueError('factors must be 14 whole ratings from 0 to 5')
    ufc = float((counts * FP_WEIGHTS).sum())
    vaf = 0.65 + 0.01 * float(factors.sum())
    fp = ufc * vaf
    loc = None if language is None and loc_per_fp is None else fp_to_loc(fp, language, table, loc_per_fp)
    return dict(ufc=ufc, gsc_sum=float(factors.sum()), vaf=vaf, fp=fp, loc=loc,
                kloc=None if loc is None else loc / 1000,
                category_totals=dict(zip(FP_CATEGORIES, (counts * FP_WEIGHTS).sum(axis=1).tolist())))


def object_size(counts):
    """Counts: simple, medium, difficult screens; simple, medium, difficult reports; 3GL components."""
    return float(_counts(counts, (7,), 'object_counts') @ OBJECT_WEIGHTS)


def new_object_points(object_points, reuse=0):
    return _bounded(object_points, 'object points') * (1 - _bounded(reuse, 'reuse', 0, 100) / 100)


def three_point(optimistic, likely, pessimistic):
    values = [_bounded(v, 'three-point estimate') for v in (optimistic, likely, pessimistic)]
    if not values[0] <= values[1] <= values[2]:
        raise ValueError('Expected optimistic <= likely <= pessimistic')
    return (values[0] + 4 * values[1] + values[2]) / 6


def equivalent_size(adapted_kloc, dm=0, cm=0, im=0, aa=0, su=0, unfm=0, at=0):
    """COCOMO II.2000 reuse model (manual Eq. 4 and Eq. 6)."""
    adapted_kloc = _bounded(adapted_kloc, 'adapted KLOC')
    dm, cm, at = (_bounded(v, n, 0, 100) for v, n in ((dm, 'DM'), (cm, 'CM'), (at, 'AT')))
    im, aa = _bounded(im, 'IM'), _bounded(aa, 'AA', 0, 8)
    su, unfm = _bounded(su, 'SU', 0, 50), _bounded(unfm, 'UNFM', 0, 1)
    understanding = su * unfm if dm or cm else 0.0  # SU and UNFM do not apply to unmodified code
    aaf = 0.4 * dm + 0.3 * cm + 0.3 * im
    if aaf <= 50:
        aam = (aa + aaf * (1 + 0.02 * understanding)) / 100
    else:
        aam = (aa + aaf + understanding) / 100
    return dict(adapted_kloc=adapted_kloc, aaf=aaf, aam=aam,
                equivalent_kloc=adapted_kloc * (1 - at / 100) * aam,
                pm_auto=adapted_kloc * 1000 * (at / 100) / ATPROD)


def scale_exponent(scale_ratings=None, scale_sum=None):
    """E = B + 0.01 x sum of the five scale factors; returns (E, sum, levels or None)."""
    if (scale_ratings is None) == (scale_sum is None):
        raise ValueError('Supply exactly one of scale_ratings or scale_sum')
    if scale_sum is not None:
        total, levels = _bounded(scale_sum, 'scale_sum', 0, sum(max(v.values()) for v in SCALE_VALUES.values())), None
    else:
        levels = driver_levels(SCALE_VALUES, scale_ratings)
        total = sum(SCALE_VALUES[name][level] for name, level in levels.items())
    return COCOMO2_B + 0.01 * total, total, levels


# ---------------------------------------------------------------- learned models

def load_model(path=None):
    artifact = Path(path or ARTIFACT)
    if not artifact.exists():
        raise ValueError(f'Learned weights not found: {artifact}')
    stamp = (str(artifact.resolve()), artifact.stat().st_mtime_ns)
    if stamp not in _MODEL_CACHE:
        model = json.loads(artifact.read_text(encoding='utf-8'))
        if model.get('version') != 2:
            raise ValueError('course_estimation.json must be version 2')
        _MODEL_CACHE.clear()
        _MODEL_CACHE[stamp] = model
    return _MODEL_CACHE[stamp]


def cocomo1_features(kloc, mode, levels=None):
    features = {f'mode={mode}': 1.0, f'mode={mode}*log_size': float(np.log(kloc))}
    features.update({f'{name}={level}': 1.0 for name, level in (levels or {}).items() if level != 'n'})
    return features


def cocomo1_schedule_features(mode, effort_pm):
    return {f'mode={mode}': 1.0, f'mode={mode}*log_pm': float(np.log(effort_pm))}


def cocomo2_features(kloc, scale_levels, levels):
    log_size = float(np.log(kloc))
    features = {'const': 1.0, 'log_size': log_size}
    features.update({f'{n}={v}*log_size': log_size for n, v in scale_levels.items() if v != 'n'})
    features.update({f'{n}={v}': 1.0 for n, v in levels.items() if v != 'n'})
    return features


def cocomo2_schedule_features(nominal_pm, scale_levels, sced_level):
    log_pm = float(np.log(nominal_pm))
    features = {'const': 1.0, 'log_pm_ns': log_pm}
    features.update({f'{n}={v}*log_pm_ns': log_pm for n, v in scale_levels.items() if v != 'n'})
    if sced_level != 'n':
        features[f'sced={sced_level}'] = 1.0
    return features


def ratio_features(size, productivity):
    return {'const': 1.0, 'log_size': float(np.log(size)), 'log_productivity': float(np.log(productivity))}


def learned_value(head, features):
    """exp(sum of learned coefficient x feature): the surrogates are linear in log space."""
    return float(np.exp(sum(c * features.get(n, 0.0) for n, c in zip(head['features'], head['coef']))))


def _surrogate(method, features, size):
    model = load_model()['surrogates'][method]
    low, high = model['size_range']
    warnings = [] if low <= size <= high else [
        f'size {size:g} is outside the surrogate training range {low:g}..{high:g}']
    return model, learned_value(model['effort'], features), warnings


def _tree_value(tree, x):
    node = 0
    while tree['left'][node] >= 0:
        # scikit-learn trees compare float32 features; doing the same keeps exported trees exact
        branch = 'left' if np.float32(x[tree['feature'][node]]) <= tree['threshold'][node] else 'right'
        node = tree[branch][node]
    return tree['value'][node]


def log_score(model, x):
    """Linear part plus optional boosted trees, as exported by training/course_study.py."""
    score = model['intercept'] + float(np.dot(model['coef'], x))
    return score + model.get('learning_rate', 0.0) * sum(_tree_value(t, x) for t in model.get('trees', []))


def cocomo1_effort(kloc, mode, eaf=1.0, basic=False):
    a = BASIC_ABD[mode][0] if basic else INTERMEDIATE_A[mode]
    return a * kloc ** BASIC_ABD[mode][1] * eaf


def cocomo1_schedule(effort_pm, mode):
    return 2.5 * effort_pm ** BASIC_ABD[mode][2]


def nasa_vector(kloc, mode, eaf):
    embedded = float(mode == 'embedded')
    return np.array([np.log(kloc), embedded, embedded * np.log(kloc), np.log(eaf)])


def nasa_effort(model, kloc, mode, eaf):
    """Learned NASA93 effort (PM) and the Intermediate COCOMO baseline it corrects."""
    baseline = cocomo1_effort(kloc, mode, eaf)
    if model['kind'] == 'additive':
        return max(0.0, baseline + model['offset_pm']), baseline
    anchor = baseline if model['anchor'] == 'intermediate' else 1.0
    return anchor * float(np.exp(log_score(model, nasa_vector(kloc, mode, eaf)))), baseline


# ---------------------------------------------------------------- estimation methods
# Each method receives (method, size, engine, inputs) and returns a result from _result().

def _result(method, engine, provenance, basis, effort_pm, **values):
    result = dict.fromkeys(RESULT_KEYS)
    result.update(method=method, engine=engine, provenance=provenance, basis=basis,
                  effort_pm=float(effort_pm), details={}, warnings=[])
    result.update(values)
    return result


def _sloc(method, size, engine, inputs):
    loc = _positive(size, 'LOC')
    productivity = _positive(inputs.get('productivity'), 'productivity (LOC per person-month)')
    return _result(method, engine, 'formula', 'LOC / productivity', loc / productivity,
                   loc=loc, kloc=loc / 1000, details={'productivity_loc_per_pm': productivity})


def _fp(method, size, engine, inputs):
    language, ratio = inputs.get('language'), inputs.get('loc_per_fp')
    table = inputs.get('language_table', 'fp_sheet')
    if 'language_table' in inputs and language is None:
        raise ValueError('language_table is only used together with language')
    details = {}
    if 'counts' in inputs:
        if size is not None:
            raise ValueError('Supply adjusted FP as size or counts and factors, not both')
        details['function_size'] = function_size(inputs['counts'], inputs.get('factors'), language, table, ratio)
        fp, loc = details['function_size']['fp'], details['function_size']['loc']
    elif 'factors' in inputs:
        raise ValueError('factors are only used with counts; adjusted FP given as size is already adjusted')
    else:
        fp = _positive(size, 'adjusted FP')
        loc = None if language is None and ratio is None else fp_to_loc(fp, language, table, ratio)
    if fp <= 0:
        raise ValueError('Function points must be positive to estimate effort')
    if ('productivity' in inputs) == ('hours_per_fp' in inputs):
        raise ValueError('Supply exactly one of productivity (FP per PM) or hours_per_fp')
    hours = None
    if 'hours_per_fp' in inputs:
        hours = fp * _positive(inputs['hours_per_fp'], 'hours_per_fp')
        productivity = inputs['hours_per_pm'] * fp / hours
        basis = 'FP x hours per FP / hours per PM'
    else:
        productivity = _positive(inputs['productivity'], 'productivity (FP per person-month)')
        basis = 'adjusted FP / productivity'
    details['productivity_fp_per_pm'] = productivity
    values = dict(function_points=fp, loc=loc, kloc=None if loc is None else loc / 1000, details=details)
    if engine == 'ai':
        _, effort, warnings = _surrogate('fp', ratio_features(fp, productivity), fp)
        return _result(method, engine, 'learned_surrogate', 'surrogate trained on ' + basis, effort,
                       warnings=warnings, **values)
    return _result(method, engine, 'formula', basis, fp / productivity, effort_hours=hours, **values)


def _object(method, size, engine, inputs):
    if 'object_counts' in inputs:
        if size is not None:
            raise ValueError('Supply gross object points as size or object_counts, not both')
        size = object_size(inputs['object_counts'])
    gross = _bounded(size, 'object points')
    reuse = _bounded(inputs.get('reuse', 0), 'reuse', 0, 100)
    nop = new_object_points(gross, reuse)
    productivity = inputs.get('productivity')
    if isinstance(productivity, str):
        productivity = OBJECT_PROD[_choice(_level(productivity, 'productivity'), OBJECT_PROD, 'productivity rating')]
    productivity = _positive(productivity, 'productivity (object points per PM)')
    provenance, warnings = 'formula', []
    if engine == 'ai' and nop > 0:
        _, effort, warnings = _surrogate('object', ratio_features(nop, productivity), nop)
        provenance = 'learned_surrogate'
    else:
        effort = nop / productivity
        if engine == 'ai':
            warnings = ['No new object points remain after reuse; effort is zero and no model was needed']
    return _result(method, engine, provenance, 'NOP / productivity', effort, object_points=gross,
                   new_object_points=nop, warnings=warnings,
                   details={'reuse_percent': reuse, 'productivity_op_per_pm': productivity})


def _cocomo1_eaf(inputs, ratings_required=False):
    if ('drivers' in inputs) == ('eaf' in inputs):
        raise ValueError('Supply exactly one of drivers (15 ratings) or eaf')
    if 'eaf' in inputs:
        if ratings_required:
            raise ValueError('The AI surrogate needs the 15 driver ratings, not a numeric EAF')
        return _positive(inputs['eaf'], 'eaf'), None
    levels = driver_levels(COCOMO1_EM, inputs['drivers'], COCOMO1_ALIASES)
    return multiplier_product(COCOMO1_EM, levels), levels


def _cocomo1(method, size, engine, inputs):
    kloc, mode = _positive(size, 'KLOC'), _mode(inputs.get('mode'))
    basic = method == 'basic'
    eaf, levels = (1.0, {}) if basic else _cocomo1_eaf(inputs, ratings_required=engine == 'ai')
    a, b, d = (BASIC_ABD[mode][0] if basic else INTERMEDIATE_A[mode]), BASIC_ABD[mode][1], BASIC_ABD[mode][2]
    basis = f'COCOMO I {method}: {a} x KLOC^{b}' + ('' if basic else ' x EAF')
    if engine == 'ai':
        model, effort, warnings = _surrogate(method, cocomo1_features(kloc, mode, levels), kloc)
        duration = learned_value(model['schedule'], cocomo1_schedule_features(mode, effort))
        provenance, basis = 'learned_surrogate', 'surrogate trained on ' + basis
    else:
        effort = cocomo1_effort(kloc, mode, eaf, basic)
        duration, provenance, warnings = cocomo1_schedule(effort, mode), 'formula', []
    return _result(method, engine, provenance, basis, effort, kloc=kloc, loc=kloc * 1000,
                   duration_months=duration, duration_basis=f'2.5 x PM^{d}', warnings=warnings,
                   details={'mode': mode, 'eaf': eaf, 'driver_levels': levels})


def _detailed(method, size, engine, inputs):
    kloc, mode = _positive(size, 'KLOC'), _mode(inputs.get('mode'))
    shares = _array(inputs.get('phase_shares'), 'phase_shares')
    if shares.ndim != 1 or not shares.size or not np.isfinite(shares).all() or (shares < 0).any():
        raise ValueError('phase_shares must be a list of nonnegative percentages')
    if abs(shares.sum() - 100) > 1e-6:
        raise ValueError('phase_shares must total 100')
    if ('phase_eafs' in inputs) == ('phase_drivers' in inputs):
        raise ValueError('Supply exactly one of phase_eafs or phase_drivers')
    if 'phase_eafs' in inputs:
        eafs = [_positive(v, f'phase {i + 1} EAF') for i, v in enumerate(_list(inputs['phase_eafs'], 'phase_eafs'))]
    else:
        eafs = [multiplier_product(COCOMO1_EM, driver_levels(COCOMO1_EM, p, COCOMO1_ALIASES))
                for p in _list(inputs['phase_drivers'], 'phase_drivers')]
    if len(eafs) != shares.size:
        raise ValueError('Supply one EAF or one driver set per phase')
    nominal = cocomo1_effort(kloc, mode)
    phases = [dict(share=float(s), eaf=e, effort_pm=nominal * s / 100 * e) for s, e in zip(shares, eafs)]
    effort = sum(p['effort_pm'] for p in phases)
    return _result(method, engine, 'formula', 'sum of phase share x nominal Intermediate effort x phase EAF',
                   effort, kloc=kloc, loc=kloc * 1000, duration_months=cocomo1_schedule(effort, mode),
                   duration_basis=f'2.5 x PM^{BASIC_ABD[mode][2]}', details={'mode': mode, 'phases': phases})


def _reuse(adapted):
    if not isinstance(adapted, dict) or 'adapted_kloc' not in adapted or set(adapted) - set(REUSE_INPUTS):
        raise ValueError(f'adapted must be a dict with adapted_kloc and optionally {list(REUSE_INPUTS[1:])}')
    return equivalent_size(**adapted)


def _cocomo2(method, size, engine, inputs):
    new_kloc = _bounded(0 if size is None else size, 'new KLOC')
    reuse = _reuse(inputs['adapted']) if 'adapted' in inputs else None
    revl = _bounded(inputs.get('revl', 0), 'REVL', 0, 100)
    kloc = (1 + revl / 100) * (new_kloc + (reuse['equivalent_kloc'] if reuse else 0))
    pm_auto = reuse['pm_auto'] if reuse else 0.0
    if kloc <= 0 and pm_auto <= 0:
        raise ValueError('COCOMO II needs new KLOC, adapted code or automatically translated code')
    exponent, scale_total, scale_levels = scale_exponent(inputs.get('scale_ratings'), inputs.get('scale_sum'))
    table = EARLY_EM if method == 'cocomo2_early' else POST_EM
    levels = driver_levels(table, inputs.get('drivers'))
    sced = levels['sced']
    f = COCOMO2_D + 0.2 * (exponent - COCOMO2_B)
    name = 'Early Design' if method == 'cocomo2_early' else 'Post-Architecture'
    basis = f'COCOMO II.2000 {name}: 2.94 x Size^E x product(EM) + PM_auto'
    provenance, warnings = 'formula', []
    if kloc <= 0:
        # Manual section 2.6: translated code is a separate activity, excluded from PM_NS and the
        # schedule. With nothing else to develop there is no TDEV and no team size to report.
        development = nominal = 0.0
        duration = None
        warnings = ['Only automatically translated code: effort is PM_auto; COCOMO II gives no schedule for it']
    elif engine == 'ai':
        if scale_levels is None:
            raise ValueError('The AI surrogate needs the five scale_ratings, not scale_sum')
        features = cocomo2_features(kloc, scale_levels, levels)
        model, development, warnings = _surrogate(method, features, kloc)
        nominal = learned_value(model['effort'], {**features, f'sced={sced}': 0.0})  # PM_NS: without SCED
        duration = learned_value(model['schedule'], cocomo2_schedule_features(nominal, scale_levels, sced))
        provenance, basis = 'learned_surrogate', 'surrogate trained on ' + basis
    else:
        nominal = COCOMO2_A * kloc ** exponent * multiplier_product(table, levels) / table['sced'][sced]
        development = nominal * table['sced'][sced]
        duration = COCOMO2_C * nominal ** f * SCED_PERCENT[sced] / 100
    return _result(method, engine, provenance, basis, development + pm_auto, kloc=kloc, loc=kloc * 1000,
                   duration_months=duration, duration_basis='3.67 x PM_NS^F x SCED%/100',
                   average_team=None if duration is None else development / duration, warnings=warnings,
                   details=dict(new_kloc=new_kloc, reuse=reuse, revl=revl, scale_sum=scale_total,
                                exponent_e=exponent, schedule_exponent_f=f, nominal_schedule_pm=nominal,
                                pm_auto=pm_auto, scale_levels=scale_levels, driver_levels=levels))


def _ai_nasa(method, size, engine, inputs):
    model = load_model()['historical']['nasa']
    kloc, mode = _positive(size, 'KLOC'), _mode(inputs.get('mode'))
    if mode not in model['supported_modes']:
        raise ValueError(f'ai_nasa supports {model["supported_modes"]} only; NASA93 training data has no {mode} projects')
    eaf, levels = _cocomo1_eaf(inputs)
    effort, baseline = nasa_effort(model, kloc, mode, eaf)
    low, high = model['size_range']
    warnings = [] if low <= kloc <= high else [f'{kloc:g} KLOC is outside the NASA93 training range {low:g}..{high:g}']
    return _result(method, engine, 'learned_historical', model['basis'], effort, kloc=kloc, loc=kloc * 1000,
                   duration_months=cocomo1_schedule(effort, mode),
                   duration_basis=f'COCOMO I schedule 2.5 x PM^{BASIC_ABD[mode][2]} applied to the learned effort',
                   warnings=warnings, details=dict(mode=mode, eaf=eaf, driver_levels=levels,
                                                   intermediate_cocomo_pm=baseline, model_kind=model['kind']))


def _ai_china(method, size, engine, inputs):
    model = load_model()['historical']['china']
    fp = _positive(size, 'adjusted FP')
    hours = float(np.exp(log_score(model, np.array([np.log(fp)]))))
    low, high = model['size_range']
    warnings = [] if low <= fp <= high else [f'{fp:g} FP is outside the China training range {low:g}..{high:g}']
    return _result(method, engine, 'learned_historical', model['basis'], hours / inputs['hours_per_pm'],
                   function_points=fp, effort_hours=hours, warnings=warnings,
                   details={'model_kind': model['kind']})


# ---------------------------------------------------------------- public entry point

STAFFING = {'developers', 'schedule'}
COST_PER_FP = {'function_points'}
OBJECT_INPUTS = {'object_counts', 'productivity', 'reuse'} | STAFFING
COCOMO2_INPUTS = {'scale_ratings', 'scale_sum', 'drivers', 'adapted', 'revl'} | COST_PER_FP
FORMULA, BOTH, AI = ('formula',), ('formula', 'ai'), ('ai',)
METHODS = {  # method: (estimator, accepted inputs besides rate and hours_per_pm, engines; first is default)
    'sloc': (_sloc, {'productivity'} | STAFFING, FORMULA),
    'fp': (_fp, {'counts', 'factors', 'productivity', 'hours_per_fp', 'language', 'loc_per_fp',
                 'language_table'} | STAFFING, BOTH),
    'object': (_object, OBJECT_INPUTS, BOTH),
    'cocomo2_app': (_object, OBJECT_INPUTS, BOTH),
    'basic': (_cocomo1, {'mode'} | COST_PER_FP, BOTH),
    'intermediate': (_cocomo1, {'mode', 'drivers', 'eaf'} | COST_PER_FP, BOTH),
    'detailed': (_detailed, {'mode', 'phase_shares', 'phase_eafs', 'phase_drivers'} | COST_PER_FP, FORMULA),
    'cocomo2_early': (_cocomo2, COCOMO2_INPUTS, BOTH),
    'cocomo2_post': (_cocomo2, COCOMO2_INPUTS, BOTH),
    'ai_nasa': (_ai_nasa, {'mode', 'drivers', 'eaf'} | COST_PER_FP, AI),
    'ai_china': (_ai_china, STAFFING, AI),
}


def _add_staffing(result, inputs):
    if 'developers' in inputs and 'schedule' in inputs:
        raise ValueError('Supply developers or schedule, not both')
    if 'developers' in inputs:
        result['duration_months'] = result['effort_pm'] / _positive(inputs['developers'], 'developers')
        result['duration_basis'] = 'effort / developers'
    elif 'schedule' in inputs:
        result['duration_months'] = _positive(inputs['schedule'], 'schedule')
        result['duration_basis'] = 'supplied schedule'


def _add_derived(result, inputs):
    result['hours_per_pm'] = inputs['hours_per_pm']
    if result['effort_hours'] is None:
        result['effort_hours'] = result['effort_pm'] * inputs['hours_per_pm']
    if result['function_points'] is None and 'function_points' in inputs:
        result['function_points'] = _positive(inputs['function_points'], 'function_points')
    if result['average_team'] is None and result['duration_months']:
        result['average_team'] = result['effort_pm'] / result['duration_months']
    if 'rate' in inputs:
        cost = result['effort_pm'] * _bounded(inputs['rate'], 'rate')
        result['labor_cost'] = cost
        result['cost_per_loc'] = cost / result['loc'] if result['loc'] else None
        result['cost_per_fp'] = cost / result['function_points'] if result['function_points'] else None


def estimate(method, size=None, *, engine=None, **inputs):
    """Estimate effort, duration, team and cost. See the module docstring for the inputs."""
    method = str(method).strip().lower()
    if method not in METHODS:
        raise ValueError(f'Unknown method {method!r}; choose from {list(METHODS)}')
    estimator, accepted, engines = METHODS[method]
    engine = engines[0] if engine is None else engine
    if engine not in engines:
        raise ValueError(f'{method} supports engine {" or ".join(map(repr, engines))}, not {engine!r}')
    inputs = {key: value for key, value in inputs.items() if value is not None}
    unknown = sorted(set(inputs) - accepted - {'rate', 'hours_per_pm'})
    if unknown:
        raise ValueError(f'{method} does not use inputs {unknown}')
    inputs['hours_per_pm'] = _positive(inputs.get('hours_per_pm', HOURS_PER_PM), 'hours_per_pm')
    out_of_range = ValueError(f'{method}: the inputs are outside the numerical range of the calculation')
    try:
        with np.errstate(over='raise', divide='raise', invalid='raise'):
            result = estimator(method, size, engine, inputs)
            _add_staffing(result, inputs)
            _add_derived(result, inputs)
    except ArithmeticError:
        raise out_of_range from None
    try:
        json.dumps(result, allow_nan=False)  # every output must be a finite, strict-JSON value
    except ValueError:
        raise out_of_range from None
    return result


# ---------------------------------------------------------------- University Library case study

LIBRARY_CASE = dict(
    project='University Library Management System',
    status='Hypothetical planning assumptions from the team report and course tool; no observed outcomes',
    fp_counts=[[0, 12, 0], [0, 7, 0], [0, 10, 0], [0, 5, 0], [0, 2, 0]],
    gsc_ratings=[3, 3, 2, 3, 2, 4, 2, 3, 3, 2, 4, 2, 1, 3],
    language='Object-oriented languages', language_table='library_tool',
    mode='organic', ratings='all nominal', rate_usd_per_pm=800, hours_per_pm=HOURS_PER_PM,
    sloc_productivity=620, sloc_developers=6, fp_productivity=6.5,
    fp_hours_per_fp=10, fp_hours_per_pm=160, fp_developers=2,
    object_counts=[0, 22, 0, 0, 7, 0, 0], object_reuse=0, object_productivity='n',
    detailed_phase_shares=[15, 20, 40, 20, 5], detailed_phase_eafs=[1, 1, 1, 1, 1],
)
CASE_FIELDS = ('method', 'engine', 'provenance', 'effort_pm', 'effort_hours', 'hours_per_pm', 'duration_months',
               'duration_basis', 'average_team', 'labor_cost', 'cost_per_loc', 'cost_per_fp', 'warnings')


def _case_calls(case, size):
    nominal = lambda table: {name: 'n' for name in table}
    money = dict(rate=case['rate_usd_per_pm'], hours_per_pm=case['hours_per_pm'])
    sized = dict(function_points=size['fp'], **money)
    language = dict(language=case['language'], language_table=case['language_table'])
    obj = dict(object_counts=case['object_counts'], reuse=case['object_reuse'],
               productivity=case['object_productivity'], **money)
    cocomo2 = dict(scale_ratings=nominal(SCALE_VALUES), **sized)
    calls = [
        ('SLOC productivity', 'sloc', size['loc'], 'formula',
         dict(productivity=case['sloc_productivity'], developers=case['sloc_developers'], **money)),
        ('FP productivity', 'fp', size['fp'], 'formula', dict(productivity=case['fp_productivity'], **language, **money)),
        ('FP hours per FP', 'fp', size['fp'], 'formula',
         dict(hours_per_fp=case['fp_hours_per_fp'], hours_per_pm=case['fp_hours_per_pm'],
              developers=case['fp_developers'], rate=case['rate_usd_per_pm'], **language)),
        ('COCOMO I Detailed', 'detailed', size['kloc'], 'formula',
         dict(mode=case['mode'], phase_shares=case['detailed_phase_shares'],
              phase_eafs=case['detailed_phase_eafs'], **sized)),
    ]
    for engine in ('formula', 'ai'):
        calls += [
            ('COCOMO II Application Composition', 'cocomo2_app', None, engine, obj),
            ('COCOMO I Basic', 'basic', size['kloc'], engine, dict(mode=case['mode'], **sized)),
            ('COCOMO I Intermediate', 'intermediate', size['kloc'], engine,
             dict(mode=case['mode'], drivers=nominal(COCOMO1_EM), **sized)),
            ('COCOMO II Early Design', 'cocomo2_early', size['kloc'], engine, dict(drivers=nominal(EARLY_EM), **cocomo2)),
            ('COCOMO II Post-Architecture', 'cocomo2_post', size['kloc'], engine,
             dict(drivers=nominal(POST_EM), **cocomo2)),
        ]
    return calls + [('AI China historical', 'ai_china', size['fp'], 'ai', money)]


def library_case_study(case=LIBRARY_CASE):
    """Run every applicable estimation method on one consistent set of assumptions."""
    size = function_size(case['fp_counts'], case['gsc_ratings'], case['language'], case['language_table'])
    rows = []
    for label, method, size_input, engine, inputs in _case_calls(case, size):
        result = estimate(method, size_input, engine=engine, **inputs)
        rows.append(dict(label=label, **{key: result[key] for key in CASE_FIELDS}))
    not_applicable = {}
    try:
        result = estimate('ai_nasa', size['kloc'], mode=case['mode'], drivers={name: 'n' for name in COCOMO1_EM},
                          function_points=size['fp'], rate=case['rate_usd_per_pm'], hours_per_pm=case['hours_per_pm'])
        rows.append(dict(label='AI NASA historical', **{key: result[key] for key in CASE_FIELDS}))
    except ValueError as error:
        not_applicable['AI NASA historical'] = str(error)
    return dict(project=case['project'], status=case['status'], assumptions=dict(case), size=size,
                object_points=object_size(case['object_counts']), estimates=rows, not_applicable=not_applicable)
