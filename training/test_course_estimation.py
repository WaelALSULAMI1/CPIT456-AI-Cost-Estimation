"""Public-API tests for models/course_estimation.py.

Run: python test_course_estimation.py [weights.json]   (default: the active weights)
Expected values are written out by hand from the COCOMO II.2000 manual, the
course handouts and the team's University Library report.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'models'))
import course_estimation as ce  # noqa: E402

SCALE_N = {name: 'n' for name in ce.SCALE_VALUES}
POST_N = {name: 'n' for name in ce.POST_EM}
EARLY_N = {name: 'n' for name in ce.EARLY_EM}
COCOMO1_N = {name: 'n' for name in ce.COCOMO1_EM}
LIBRARY_COUNTS = [[0, 12, 0], [0, 7, 0], [0, 10, 0], [0, 5, 0], [0, 2, 0]]
LIBRARY_GSC = [3, 3, 2, 3, 2, 4, 2, 3, 3, 2, 4, 2, 1, 3]
# (effort PM, months, average team, USD) rounded to cents, as published in docs/library_case_study.json
LIBRARY_ROWS = {
    'SLOC productivity': (9.23, 1.54, 6.0, 7383.48),
    'FP productivity': (29.34, None, None, 23475.69),
    'FP hours per FP': (11.92, 5.96, 2.0, 9537.0),
    'COCOMO I Detailed': (19.98, 7.8, 2.56, 15983.84),
    'COCOMO II Application Composition': (6.08, None, None, 4861.54),
    'COCOMO I Basic': (14.98, 6.99, 2.14, 11987.88),
    'COCOMO I Intermediate': (19.98, 7.8, 2.56, 15983.84),
    'COCOMO II Early Design': (20.02, 9.52, 2.1, 16015.09),
    'COCOMO II Post-Architecture': (20.02, 9.52, 2.1, 16015.09),
    'AI China historical': (9.57, None, None, 7659.8),
}


def close(actual, expected, rel=1e-9, label=''):
    if abs(actual - expected) > rel * max(1.0, abs(expected)):
        raise AssertionError(f'{label} {actual} != {expected}')


def rejects(fn, *args, **kwargs):
    try:
        fn(*args, **kwargs)
    except ValueError:
        return
    raise AssertionError(f'expected ValueError for {args} {kwargs}')


def strict_json(result):
    json.dumps(result, allow_nan=False)
    return result


def test_cocomo2_regressions():
    nominal = ce.estimate('cocomo2_post', 1, scale_ratings=SCALE_N, drivers=POST_N)
    close(nominal['effort_pm'], 2.94)
    close(nominal['duration_months'], 3.67 * 2.94 ** (0.28 + 0.2 * 0.1897))
    close(nominal['duration_months'], 5.171, 1e-4)
    compressed = ce.estimate('cocomo2_post', 1, scale_ratings=SCALE_N, drivers={**POST_N, 'sced': 'vl'})
    close(compressed['effort_pm'], 4.2042)
    close(compressed['duration_months'], 0.75 * nominal['duration_months'])
    close(compressed['duration_months'], 3.878, 1e-4)
    stretched = ce.estimate('cocomo2_post', 1, scale_ratings=SCALE_N, drivers={**POST_N, 'sced': 'vh'})
    close(stretched['effort_pm'], 2.94)
    close(stretched['duration_months'], 1.6 * nominal['duration_months'])
    manual = ce.estimate('cocomo2_post', 100, scale_sum=24, drivers=POST_N)
    close(manual['effort_pm'], 586.61, 1e-4)
    close(manual['duration_months'], 29.7, 2e-3)
    close(manual['average_team'], 19.75, 2e-3)
    early = ce.estimate('cocomo2_early', 1, scale_ratings=SCALE_N, drivers=EARLY_N)
    close(early['effort_pm'], nominal['effort_pm'])
    close(early['duration_months'], nominal['duration_months'])


def test_reuse_and_size_adjustments():
    low = ce.equivalent_size(10, dm=10, cm=10, im=10, aa=0, su=30, unfm=0.5)
    close(low['aaf'], 10)
    close(low['equivalent_kloc'], 1.3)
    high = ce.equivalent_size(10, dm=60, cm=60, im=60, aa=4, su=30, unfm=0.5)
    close(high['equivalent_kloc'], 10 * (4 + 60 + 15) / 100)
    unmodified = ce.equivalent_size(10, im=20, aa=2, su=50, unfm=1)
    close(unmodified['equivalent_kloc'], 10 * (2 + 6) / 100)
    translated = ce.equivalent_size(10, dm=10, cm=10, im=10, su=30, unfm=0.5, at=50)
    close(translated['equivalent_kloc'], 0.65)
    close(translated['pm_auto'], 5000 / 2400)
    reused = ce.estimate('cocomo2_post', 0, scale_ratings=SCALE_N, drivers=POST_N,
                         adapted=dict(adapted_kloc=10, dm=10, cm=10, im=10, su=30, unfm=0.5, at=50))
    development = 2.94 * 0.65 ** 1.0997
    close(reused['kloc'], 0.65)
    close(reused['effort_pm'], development + 5000 / 2400)
    close(reused['duration_months'], 3.67 * development ** 0.31794)
    close(reused['average_team'], development / reused['duration_months'])
    volatile = ce.estimate('cocomo2_post', 10, revl=20, scale_ratings=SCALE_N, drivers=POST_N)
    close(volatile['kloc'], 12)
    rejects(ce.equivalent_size, 10, aa=9)
    rejects(ce.equivalent_size, 10, dm=101)
    rejects(ce.equivalent_size, 10, unfm=1.5)


def test_automatic_translation_only():
    """24 adapted KLOC, 100% translated at ATPROD 2400 SLOC/PM: 10 PM and no COCOMO II schedule."""
    for method, drivers in (('cocomo2_post', POST_N), ('cocomo2_early', EARLY_N)):
        for engine in ('formula', 'ai'):
            for size in (0, None):
                result = strict_json(ce.estimate(method, size, engine=engine, scale_ratings=SCALE_N, drivers=drivers,
                                                 adapted=dict(adapted_kloc=24, at=100), rate=800))
                close(result['effort_pm'], 10, label=method)
                close(result['effort_hours'], 1520)
                close(result['labor_cost'], 8000)
                close(result['details']['pm_auto'], 10)
                assert result['duration_months'] is None and result['average_team'] is None, method
                assert result['kloc'] == 0 and result['cost_per_loc'] is None
                assert result['provenance'] == 'formula' and result['warnings']
    alone = ce.estimate('cocomo2_post', 10, scale_ratings=SCALE_N, drivers=POST_N)
    mixed = ce.estimate('cocomo2_post', 10, scale_ratings=SCALE_N, drivers=POST_N,
                        adapted=dict(adapted_kloc=24, at=100))
    close(mixed['effort_pm'], alone['effort_pm'] + 10)
    close(mixed['duration_months'], alone['duration_months'])
    close(mixed['average_team'], alone['average_team'])
    rejects(ce.estimate, 'cocomo2_post', 0, scale_ratings=SCALE_N, drivers=POST_N, adapted=dict(adapted_kloc=24))
    rejects(ce.estimate, 'cocomo2_post', 0, scale_ratings=SCALE_N, drivers=POST_N)


def test_cocomo1():
    basic = ce.estimate('basic', 4, mode='organic')
    close(basic['effort_pm'], 2.4 * 4 ** 1.05)
    close(basic['duration_months'], 2.5 * basic['effort_pm'] ** 0.38)
    close(ce.estimate('basic', 1000, mode='embedded')['effort_pm'], 3.6 * 1000 ** 1.2)
    handout = ce.estimate('intermediate', 3, mode='organic', eaf=1.2 * 1.35 * 0.95)
    close(handout['effort_pm'], 3.2 * 3 ** 1.05 * 1.539)
    rated = ce.estimate('intermediate', 3, mode='semi-detached', drivers={**COCOMO1_N, 'rely': 'high'})
    close(rated['effort_pm'], 3.0 * 3 ** 1.12 * 1.15)
    aliases = {**{k: 'n' for k in ce.COCOMO1_EM if k != 'rely'}, 'RSR': 'Very High'}
    close(ce.estimate('intermediate', 3, mode='organic', drivers=aliases)['effort_pm'], 3.2 * 3 ** 1.05 * 1.40)


def test_detailed():
    nominal = ce.estimate('detailed', 4, mode='organic', phase_shares=[15, 20, 40, 20, 5], phase_eafs=[1] * 5)
    close(nominal['effort_pm'], 3.2 * 4 ** 1.05)
    phases = [COCOMO1_N, {**COCOMO1_N, 'cplx': 'h'}]
    mixed = ce.estimate('detailed', 4, mode='organic', phase_shares=[40, 60], phase_drivers=phases)
    close(mixed['effort_pm'], 3.2 * 4 ** 1.05 * (0.4 + 0.6 * 1.15))
    rejects(ce.estimate, 'detailed', 4, mode='organic', phase_shares=[50, 40], phase_eafs=[1, 1])
    rejects(ce.estimate, 'detailed', 4, mode='organic', phase_shares=[50, 50], phase_eafs=[1])
    rejects(ce.estimate, 'detailed', 4, mode='organic', phase_shares=[50, 50], phase_eafs=[1, 1], phase_drivers=phases)
    for bad in (1.0, 5, 'abc', {'a': 1}, None):
        rejects(ce.estimate, 'detailed', 4, mode='organic', phase_shares=[100], phase_eafs=bad)
        rejects(ce.estimate, 'detailed', 4, mode='organic', phase_shares=[100], phase_drivers=bad)
        rejects(ce.estimate, 'detailed', 4, mode='organic', phase_shares=bad, phase_eafs=[1])


def test_function_points():
    counts = [[0, 25, 0], [0, 15, 0], [0, 10, 0], [0, 20, 0], [0, 5, 0]]
    factors = [4, 4, 4, 4, 4, 4, 4, 3, 3, 3, 3, 3, 3, 4]
    sized = ce.function_size(counts, factors, 'Java')
    close(sized['ufc'], 450)
    close(sized['vaf'], 1.15)
    close(sized['loc'], 23805)
    library = ce.function_size(LIBRARY_COUNTS, LIBRARY_GSC, loc_per_fp=30)
    close(library['fp'], 190.74)
    close(library['kloc'], 5.7222)
    hours = ce.estimate('fp', 100, hours_per_fp=10, hours_per_pm=160, developers=2, rate=800)
    close(hours['effort_hours'], 1000)
    close(hours['effort_pm'], 6.25)
    close(hours['duration_months'], 3.125)
    close(hours['cost_per_fp'], 50)
    by_counts = ce.estimate('fp', counts=LIBRARY_COUNTS, factors=LIBRARY_GSC, productivity=6.5,
                            language='Object-oriented languages', language_table='library_tool', rate=800)
    close(by_counts['function_points'], 190.74)
    close(by_counts['effort_pm'], 190.74 / 6.5)
    close(by_counts['cost_per_loc'], by_counts['labor_cost'] / 5722.2)
    rejects(ce.estimate, 'fp', 100)
    rejects(ce.estimate, 'fp', 100, productivity=7, hours_per_fp=10)
    rejects(ce.estimate, 'fp', 100, counts=LIBRARY_COUNTS, factors=LIBRARY_GSC, productivity=7)
    rejects(ce.estimate, 'fp', 100, productivity=7, factors=[999])
    rejects(ce.estimate, 'fp', 100, productivity=7, factors=LIBRARY_GSC)
    rejects(ce.estimate, 'fp', 100, productivity=7, language_table='library_tool')
    rejects(ce.estimate, 'fp', 100, productivity=7, language=['Java'])
    rejects(ce.estimate, 'fp', 100, productivity=7, language='Java', language_table=['fp_sheet'])
    rejects(ce.estimate, 'fp', counts={'EI': 1}, factors=LIBRARY_GSC, productivity=7)
    rejects(ce.estimate, 'fp', counts=LIBRARY_COUNTS, productivity=7)
    rejects(ce.function_size, LIBRARY_COUNTS, LIBRARY_GSC[:13])
    rejects(ce.function_size, LIBRARY_COUNTS, [6] * 14)
    rejects(ce.fp_to_loc, 100, 'Klingon')
    rejects(ce.fp_to_loc, 100)
    rejects(ce.language_table, 'unknown')


def test_object_points_and_sloc():
    example = ce.estimate('cocomo2_app', object_counts=[0, 4, 0, 0, 0, 2, 0], reuse=10, productivity='low')
    close(example['object_points'], 24)
    close(example['new_object_points'], 21.6)
    close(example['effort_pm'], 21.6 / 7)
    full_reuse = ce.estimate('object', 24, reuse=100, productivity=7, rate=800, developers=2)
    close(full_reuse['effort_pm'], 0)
    assert full_reuse['average_team'] is None
    close(ce.estimate('object', 24, productivity='very high')['effort_pm'], 24 / 50)
    sloc = ce.estimate('sloc', 5722.2, productivity=620, developers=6, rate=800)
    close(sloc['effort_pm'], 5722.2 / 620)
    close(sloc['duration_months'], 5722.2 / 620 / 6)
    close(sloc['cost_per_loc'], 800 / 620)
    close(ce.three_point(10, 20, 36), 21)
    rejects(ce.estimate, 'object', 24, productivity='xh')
    rejects(ce.estimate, 'object', 24, productivity=7, reuse=120)
    rejects(ce.estimate, 'object', 24, object_counts=[0, 4, 0, 0, 0, 2, 0], productivity=7)
    rejects(ce.object_size, [1, 2, 3])
    rejects(ce.object_size, {'screens': 3})
    rejects(ce.three_point, 3, 2, 1)


def test_derived_outputs_are_not_invented():
    result = ce.estimate('basic', 10, mode='organic')
    assert set(result) == set(ce.RESULT_KEYS)
    assert result['labor_cost'] is None and result['cost_per_fp'] is None
    close(result['effort_hours'], result['effort_pm'] * 152)
    priced = ce.estimate('basic', 10, mode='organic', rate=1000, function_points=200, hours_per_pm=160)
    close(priced['labor_cost'], priced['effort_pm'] * 1000)
    close(priced['cost_per_loc'], priced['labor_cost'] / 10000)
    close(priced['cost_per_fp'], priced['labor_cost'] / 200)
    close(priced['effort_hours'], priced['effort_pm'] * 160)
    close(priced['average_team'], priced['effort_pm'] / priced['duration_months'])
    plain = ce.estimate('sloc', 1000, productivity=500)
    assert plain['duration_months'] is None and plain['average_team'] is None
    assert ce.estimate('basic', 10, mode='organic', eaf=None, rate=None)['labor_cost'] is None


def test_invalid_inputs():
    for bad in (0, -1, float('nan'), float('inf'), 'ten', None, True):
        rejects(ce.estimate, 'basic', bad, mode='organic')
    rejects(ce.estimate, 'basic', 4, mode='unknown')
    rejects(ce.estimate, 'basic', 4)
    rejects(ce.estimate, 'basic', 4, mode='organic', eaf=1.2)
    rejects(ce.estimate, 'nonsense', 4)
    rejects(ce.estimate, 'intermediate', 4, mode='organic')
    rejects(ce.estimate, 'intermediate', 4, mode='organic', drivers=COCOMO1_N, eaf=1)
    rejects(ce.estimate, 'intermediate', 4, mode='organic', drivers={**COCOMO1_N, 'data': 'vl'})
    rejects(ce.estimate, 'intermediate', 4, mode='organic', drivers={k: 'n' for k in list(ce.COCOMO1_EM)[:14]})
    rejects(ce.estimate, 'intermediate', 4, mode='organic', eaf=1.2, engine='ai')
    rejects(ce.estimate, 'cocomo2_post', 10, scale_ratings=SCALE_N, drivers=EARLY_N)
    rejects(ce.estimate, 'cocomo2_post', 10, scale_ratings=SCALE_N, scale_sum=19, drivers=POST_N)
    rejects(ce.estimate, 'cocomo2_post', 10, scale_ratings={**SCALE_N, 'prec': 'xl'}, drivers=POST_N)
    rejects(ce.estimate, 'cocomo2_post', 10, scale_ratings=SCALE_N, drivers=POST_N, revl=-5)
    rejects(ce.estimate, 'cocomo2_early', 10, scale_sum=19, drivers=EARLY_N, engine='ai')
    for adapted in (5, 'x', {}, {'dm': 10}, {'adapted_kloc': 1, 'xx': 1}, [24]):
        rejects(ce.estimate, 'cocomo2_post', 1, scale_ratings=SCALE_N, drivers=POST_N, adapted=adapted)
    rejects(ce.estimate, 'sloc', 1000, productivity=500, developers=2, schedule=3)
    rejects(ce.estimate, 'basic', 4, mode='organic', rate=-1)
    rejects(ce.estimate, 'basic', 4, mode='organic', hours_per_pm=0)


def test_engine_selection():
    formula_only = [('sloc', 1000, dict(productivity=500)),
                    ('detailed', 4, dict(mode='organic', phase_shares=[100], phase_eafs=[1]))]
    learned_only = [('ai_china', 200, {}), ('ai_nasa', 25, dict(mode='embedded', eaf=1))]
    either = [('basic', 4, dict(mode='organic')), ('fp', 100, dict(productivity=7))]
    for method, size, inputs in formula_only + learned_only + either:
        for engine in ('typo', 'AI', '', 1, ['ai']):
            rejects(ce.estimate, method, size, engine=engine, **inputs)
    for method, size, inputs in formula_only:
        assert ce.estimate(method, size, **inputs)['engine'] == 'formula'
        rejects(ce.estimate, method, size, engine='ai', **inputs)
    for method, size, inputs in learned_only:
        assert ce.estimate(method, size, **inputs)['engine'] == 'ai'
        assert ce.estimate(method, size, engine='ai', **inputs)['provenance'] == 'learned_historical'
        rejects(ce.estimate, method, size, engine='formula', **inputs)
    for method, size, inputs in either:
        assert ce.estimate(method, size, **inputs)['provenance'] == 'formula'
        assert ce.estimate(method, size, engine='ai', **inputs)['provenance'] == 'learned_surrogate'


def test_out_of_range_results_are_rejected():
    rejects(ce.estimate, 'sloc', 1e308, productivity=1e-10)
    rejects(ce.estimate, 'basic', 1e300, mode='embedded')
    rejects(ce.estimate, 'basic', 1e300, mode='embedded', engine='ai')
    rejects(ce.estimate, 'cocomo2_post', 1e300, scale_ratings=SCALE_N, drivers=POST_N)
    rejects(ce.estimate, 'cocomo2_post', 1e300, scale_ratings=SCALE_N, drivers=POST_N, engine='ai')
    rejects(ce.estimate, 'object', 1e308, productivity=1e-300)
    rejects(ce.estimate, 'fp', 1e200, hours_per_fp=1e200)
    rejects(ce.estimate, 'ai_china', 1e308, rate=1e308)
    rejects(ce.estimate, 'ai_nasa', 1e300, mode='embedded', eaf=1, rate=1e300)


def test_ai_surrogates_match_formulas():
    cases = [
        ('basic', 5.7222, dict(mode='organic')),
        ('basic', 900, dict(mode='embedded')),
        ('intermediate', 40, dict(mode='semidetached', drivers={**COCOMO1_N, 'cplx': 'xh', 'acap': 'vl'})),
        ('cocomo2_post', 75, dict(scale_ratings={**SCALE_N, 'pmat': 'vl'}, drivers={**POST_N, 'sced': 'vl'})),
        ('cocomo2_early', 2, dict(scale_ratings={**SCALE_N, 'team': 'xh'}, drivers={**EARLY_N, 'pers': 'xl'})),
        ('fp', 517.5, dict(productivity=7)),
        ('fp', 190.74, dict(hours_per_fp=10, hours_per_pm=160)),
        ('object', 24, dict(reuse=10, productivity=7)),
        ('cocomo2_app', 79, dict(productivity='n')),
    ]
    for method, size, inputs in cases:
        formula = strict_json(ce.estimate(method, size, rate=800, **inputs))
        learned = strict_json(ce.estimate(method, size, engine='ai', rate=800, **inputs))
        assert learned['provenance'] == 'learned_surrogate', method
        close(learned['effort_pm'], formula['effort_pm'], 1e-3, method)
        if formula['duration_months'] is not None:
            close(learned['duration_months'], formula['duration_months'], 1e-3, method)
    zero = ce.estimate('object', 24, reuse=100, productivity=7, engine='ai')
    close(zero['effort_pm'], 0)
    assert zero['provenance'] == 'formula' and zero['warnings']
    far = ce.estimate('basic', 5000, mode='organic', engine='ai')
    assert far['warnings'], 'expected an extrapolation warning'


def test_ai_historical():
    nasa = strict_json(ce.estimate('ai_nasa', 25, mode='semidetached', drivers=COCOMO1_N, rate=800))
    assert nasa['provenance'] == 'learned_historical' and nasa['effort_pm'] > 0
    close(nasa['details']['intermediate_cocomo_pm'], 3.0 * 25 ** 1.12)
    close(nasa['duration_months'], 2.5 * nasa['effort_pm'] ** 0.35)
    same = ce.estimate('ai_nasa', 25, mode='semidetached', eaf=1.0)
    close(same['effort_pm'], nasa['effort_pm'])
    larger = ce.estimate('ai_nasa', 50, mode='semidetached', drivers=COCOMO1_N)
    assert larger['effort_pm'] > nasa['effort_pm']
    assert ce.estimate('ai_nasa', 5000, mode='embedded', eaf=1)['warnings']
    rejects(ce.estimate, 'ai_nasa', 10, mode='organic', drivers=COCOMO1_N)
    rejects(ce.estimate, 'ai_nasa', 10, mode='embedded')
    china = strict_json(ce.estimate('ai_china', 200, hours_per_pm=160, rate=800))
    close(china['effort_pm'], china['effort_hours'] / 160)
    close(china['cost_per_fp'], china['labor_cost'] / 200)
    assert ce.estimate('ai_china', 400)['effort_hours'] > china['effort_hours']
    assert ce.estimate('ai_china', 10 ** 6)['warnings']
    rejects(ce.estimate, 'ai_china', -5)
    rejects(ce.estimate, 'ai_china', 200, mode='organic')


def test_library_case_study():
    case = strict_json(ce.library_case_study())
    close(case['size']['fp'], 190.74)
    close(case['size']['kloc'], 5.7222)
    assert len(case['estimates']) == 15 and set(case['not_applicable']) == {'AI NASA historical'}
    for row in case['estimates']:
        actual = (row['effort_pm'], row['duration_months'], row['average_team'], row['labor_cost'])
        for got, want in zip(actual, LIBRARY_ROWS[row['label']]):
            assert (got is None) == (want is None), row['label']
            if want is not None:
                close(round(got, 2), want, label=f"{row['label']} {row['engine']}")
        expected = 'learned_historical' if row['method'] == 'ai_china' else (
            'learned_surrogate' if row['engine'] == 'ai' else 'formula')
        assert row['provenance'] == expected, row['label']


def run(weights=None):
    if weights:
        ce.ARTIFACT = Path(weights).resolve()
    failures = []
    for name, test in sorted(globals().items()):
        if name.startswith('test_') and callable(test):
            try:
                test()
            except Exception as error:
                failures.append(f'{name}: {type(error).__name__}: {error}')
    return failures


if __name__ == '__main__':
    tests = sorted(name for name in globals() if name.startswith('test_'))
    problems = run(sys.argv[1] if len(sys.argv) > 1 else None)
    print('\n'.join(problems) or f'{len(tests)} tests passed using {ce.ARTIFACT}')
    sys.exit(1 if problems else 0)
