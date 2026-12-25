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


@pytest.mark.parametrize('static', [True, False])
def test_measured_scan_matches_original_serial_oracle(static, monkeypatch):
    import cadquery as cq
    from models import collision_audit as audit
    from scripts.reference_samples import reference_scan, THRESHOLD

    def block(x):
        return cq.Workplane('XY').box(2, 2, 2).translate((x, 0, 0))

    fixed = {'z': block(0), 'a': block(1), 'touch': block(3), 'far': block(20)}
    movers = {} if static else {'c': block(1.5), 'b': block(2.5), 'thin': block(5-.0001)}
    oracle = audit.scan(fixed, movers, THRESHOLD, reference=True, static=static)
    visited = []
    original = audit.bounds

    def measured(q):
        visited.append(id(q))
        return original(q)

    monkeypatch.setattr(audit, 'bounds', measured)
    hits = reference_scan(fixed, movers, static)
    assert hits == [[list(pair), v] for pair, v in oracle]
    expected = ['a', 'z'] if static else ['b', 'c']
    assert expected in [p for p, _ in hits]
    assert not any('thin' in p for p, _ in hits)
    assert len(set(visited)) == len(visited) == len(fixed)+len(movers)


def test_batch_isolated_one_build_full_coverage(monkeypatch, tmp_path, capsys):
    import json
    import os
    import sys
    import cadquery as cq
    from models import collision_audit as audit
    from scripts import reference_samples as ref

    builds, angles = [], []
    shared = cq.Workplane('XY').box(2, 2, 2)

    def prepare():
        assert 'BMM_CAD_CACHE' not in os.environ
        assert 'BMM_COLLISION_CACHE' not in os.environ
        builds.append(True)
        return {'a': shared, 'b': shared.translate((1, 0, 0))}, {}, None

    def moving(templates, shaft, angle):
        angles.append(angle)
        return {'c': shared.translate((angle/180, 0, 0)), 'd': shared}

    for key in ('BMM_CAD_CACHE', 'BMM_COLLISION_CACHE'):
        monkeypatch.setenv(key, 'disabled')
    monkeypatch.setattr(audit, 'prepare', prepare)
    monkeypatch.setattr(audit, 'moving', moving)
    monkeypatch.setattr(sys, 'argv', ['reference_samples', 'batch', '--output', str(tmp_path)])
    ref.main()
    logs = capsys.readouterr().out
    assert logs.count('pairs=1 ') == 1 and logs.count('pairs=5 ') == 5
    assert len(builds) == 1
    assert angles == [0, 0, 180, 360, 540, 720]
    result = tmp_path/'merged.json'
    monkeypatch.setattr(sys, 'argv', ['reference_samples', 'merge', str(tmp_path), '--output', str(result)])
    ref.main()
    report = json.loads(result.read_text())
    assert report['components'] == 4
    assert report['sample_angles_deg'] == [0, 180, 360, 540, 720]
    pairs = {tuple(h['parts']): h['samples'] for h in report['collision_pairs']}
    assert pairs == {('a','b'): 1, ('a','c'): 2, ('a','d'): 5,
                     ('b','c'): 3, ('b','d'): 5, ('c','d'): 2}


def test_workflow_keeps_all_reference_files_and_comparisons():
    from pathlib import Path
    import yaml
    jobs = yaml.safe_load((Path(__file__).parents[1]/'.github/workflows/build.yml').read_text())['jobs']
    ref = jobs['equivalence-reference']
    assert 'strategy' not in ref
    assert any(step.get('run') == 'python -m scripts.reference_samples batch --output reference-samples'
               for step in ref['steps'])
    upload = next(s['with'] for s in ref['steps'] if 'upload-artifact' in s.get('uses', ''))
    assert upload['path'] == 'reference-samples/reference-*.json'
    assert upload['if-no-files-found'] == 'error'
    compare = jobs['equivalence-compare']
    assert set(compare['needs']) == {'equivalence-reference', 'equivalence', 'incremental-equivalence'}
    assert any(s.get('with') == {'name': upload['name'], 'path': 'reference-samples'}
               for s in compare['steps'])
    assert any('scripts.reference_samples merge reference-samples' in s.get('run', '')
               for s in compare['steps'])
    assert any('scripts.verify_audit_reports reports' in s.get('run', '')
               for s in compare['steps'])
