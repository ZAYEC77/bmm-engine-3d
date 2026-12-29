"""Independent reference samples; no optimized sharding or result reuse.

Each scan measures each placed shape once. Aggregation deliberately
does not use audit_schedule or merge_collision_reports, which are under test.
"""
import argparse
import itertools
import json
import math
import os
from time import perf_counter
from pathlib import Path

STEP = 180
THRESHOLD = .001
SAMPLES = ('static', '0', '180', '360', '540', '720')


def reference_scan(fixed, movers, static):
    """Independent exhaustive enumeration. Never reuse an intersection result."""
    from models.collision_audit import bounds, volume

    start = perf_counter()
    # Keep bounds next to the shape, independent of the candidate's name cache.
    def measure(parts):
        return [(name, q, bounds(q)) for name, q in parts.items()]

    stationary = measure(fixed)
    moving = [] if static else measure(movers)
    measured = perf_counter()
    if static:
        pairs = itertools.combinations(stationary, 2)
        expected = math.comb(len(stationary), 2)
    else:
        pairs = itertools.chain(itertools.product(stationary, moving),
                                itertools.combinations(moving, 2))
        expected = len(stationary)*len(moving) + math.comb(len(moving), 2)

    # Preserve the serial reference's operand order and strict box boundaries.
    tested = 0
    candidates = []
    for (a, left, box_a), (b, right, box_b) in pairs:
        tested += 1
        if all(min(hi_a, hi_b) > max(lo_a, lo_b)
               for (lo_a, hi_a), (lo_b, hi_b) in zip(box_a, box_b)):
            candidates.append((a, left, b, right))
    if tested != expected:
        raise RuntimeError(f'Incomplete pair coverage: {tested} of {expected}')
    filtered = perf_counter()
    hits = []
    for a, left, b, right in candidates:
        v = volume(left.intersect(right))
        if v > THRESHOLD:
            hits.append([sorted((a, b)), v])
    print(f'boxes={len(stationary)+len(moving)} ({measured-start:.2f}s) '
          f'pairs={tested} ({filtered-measured:.2f}s) '
          f'intersections={len(candidates)} ({perf_counter()-filtered:.2f}s) '
          f'hits={len(hits)}', flush=True)
    return hits


def samples(names):
    """One isolated CAD build, fresh OCCT topology for every sample."""
    os.environ.pop('BMM_CAD_CACHE', None)
    os.environ.pop('BMM_COLLISION_CACHE', None)
    from models.collision_audit import audit_instances, prepare, moving
    start = perf_counter()
    fixed, templates, shaft = prepare()
    print(f'Reference CAD preparation: {perf_counter()-start:.2f}s', flush=True)
    for name in names:
        start = perf_counter()
        static = name == 'static'
        movers = moving(templates, shaft, 0 if static else int(name))
        # OCCT booleans can modify their inputs. Keep the common build pristine.
        stationary = audit_instances(fixed)
        moving_parts = {} if static else audit_instances(movers)
        print(f'Reference {name}: placement={perf_counter()-start:.2f}s', flush=True)
        hits = reference_scan(stationary, moving_parts, static)
        yield {'sample': name, 'components': len(fixed)+len(movers), 'hits': hits}
        del stationary, moving_parts, movers


def sample(name):
    if name not in SAMPLES:
        raise ValueError(f'unknown sample: {name}')
    return next(samples([name]))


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
    batch = sub.add_parser('batch')
    batch.add_argument('--output', type=Path, required=True)
    combine = sub.add_parser('merge')
    combine.add_argument('directory', type=Path)
    for command in (run, combine):
        command.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.command == 'batch':
        args.output.mkdir(parents=True, exist_ok=True)
        for row in samples(SAMPLES):
            path = args.output / f"reference-{row['sample']}.json"
            path.write_text(json.dumps(row, indent=2)+'\n')
        return
    if args.command == 'sample':
        result = sample(args.name)
    else:
        result = merge([json.loads(p.read_text()) for p in
                        sorted(args.directory.glob('reference-*.json'))])
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2)+'\n')


if __name__ == '__main__':
    main()
