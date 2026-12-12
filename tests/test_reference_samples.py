import pytest
from scripts.reference_samples import SAMPLES, merge


def reports():
    return [{'sample': name, 'components': 163, 'hits': []}
            for name in SAMPLES]


def test_reference_coverage():
    report = merge(reports())
    assert report['sample_angles_deg'] == [0, 180, 360, 540, 720]
    assert report['status'] == 'no_sampled_collisions'


def test_reference_aggregation_and_ties():
    samples = reports()
    samples[0]['hits'] = [[['a','b'], 1.0]]
    samples[1]['hits'] = [[['c','d'], 2.0]]
    samples[2]['hits'] = [[['c','d'], 3.0]]
    samples[-1]['hits'] = [[['c','d'], 3.0]]
    result = merge(list(reversed(samples)))
    assert result['collision_pairs'] == [
        {'parts':['c','d'], 'max_overlap_mm3':3.0, 'angle_deg':180, 'samples':3},
        {'parts':['a','b'], 'max_overlap_mm3':1.0, 'angle_deg':None, 'samples':1},
    ]


@pytest.mark.parametrize('problem', ['missing','duplicate','unknown','count','hit','static'])
def test_reference_rejects_invalid_reports(problem):
    samples = reports()
    if problem == 'missing':
        samples.pop()
    elif problem == 'duplicate':
        samples[-1] = samples[0]
    elif problem == 'unknown':
        samples[-1]['sample'] = '900'
    elif problem == 'count':
        samples[-1]['components'] = 164
    elif problem == 'hit':
        samples[-1]['hits'] = [[['a','b'], .0001]]
    else:
        samples[0]['hits'] = samples[1]['hits'] = [[['a','b'], 1.0]]
    with pytest.raises(ValueError):
        merge(samples)
