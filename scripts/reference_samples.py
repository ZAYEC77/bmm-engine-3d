"""Independent reference samples; no optimized sharding or result reuse.

Each sample uses the original serial reference scan. Aggregation deliberately
does not use audit_schedule or merge_collision_reports, which are under test.
"""
import argparse
import json
import math
import os
from pathlib import Path

STEP = 180
THRESHOLD = .001
SAMPLES = ('static', '0', '180', '360', '540', '720')


def sample(name):
    if name not in SAMPLES:
        raise ValueError(f'unknown sample: {name}')
    os.environ.pop('BMM_CAD_CACHE', None)
    os.environ.pop('BMM_COLLISION_CACHE', None)
    from models.collision_audit import prepare, moving, scan
    fixed, templates, shaft = prepare()
    movers = moving(templates, shaft, 0 if name == 'static' else int(name))
    hits = scan(fixed, {} if name == 'static' else movers, THRESHOLD,
                reference=True, static=name == 'static')
    return {'sample': name, 'components': len(fixed)+len(movers),
            'hits': [[list(pair), volume] for pair, volume in hits]}


def merge(samples):
    by_name = {s['sample']: s for s in samples}
    if len(samples) != len(SAMPLES) or set(by_name) != set(SAMPLES):
        raise ValueError('missing, duplicate or unexpected reference sample')
    counts = {s['components'] for s in samples}
    if len(counts) != 1 or not all(type(c) is int and c > 0 for c in counts):
        raise ValueError('inconsistent component counts')
    results = {}
    for name in SAMPLES:
        angle = None if name == 'static' else int(name)
        seen = set()
        for parts, volume in by_name[name]['hits']:
            key = tuple(parts)
            if (len(key) != 2 or not all(isinstance(p, str) for p in key)
                    or key[0] >= key[1] or key in seen
                    or not math.isfinite(volume) or volume <= THRESHOLD):
                raise ValueError('invalid reference hit')
            seen.add(key)
            if key not in results:
                results[key] = {'parts': list(key), 'max_overlap_mm3': volume,
                                'angle_deg': angle, 'samples': 1}
            else:
                item = results[key]
                if item['angle_deg'] is None or angle is None:
                    raise ValueError('static and moving pair overlap')
                item['samples'] += 1
                if volume > item['max_overlap_mm3']:
                    item.update(max_overlap_mm3=volume, angle_deg=angle)
    return {'schema': 1, 'step_deg': STEP, 'threshold_mm3': THRESHOLD,
            'sample_angles_deg': list(range(0, 721, STEP)),
            'equivalent_cycle_deg': 720, 'components': counts.pop(),
            'collision_pairs': sorted(results.values(),
                                      key=lambda x: -x['max_overlap_mm3']),
            'status': 'collisions_detected' if results else 'no_sampled_collisions'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    run = sub.add_parser('sample')
    run.add_argument('name', choices=SAMPLES)
    combine = sub.add_parser('merge')
    combine.add_argument('directory', type=Path)
    for command in (run, combine):
        command.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.command == 'sample':
        result = sample(args.name)
    else:
        result = merge([json.loads(p.read_text()) for p in
                        sorted(args.directory.glob('reference-*.json'))])
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2)+'\n')


if __name__ == '__main__':
    main()
