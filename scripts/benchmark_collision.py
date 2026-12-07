"""Compare reference and optimized audits on identical sampled positions."""
import argparse
import math
import time
from models.collision_audit import audit, prepare, moving, overlap

def compare(a,b):
    assert {k:v for k,v in a.items() if k!='collision_pairs'} == {k:v for k,v in b.items() if k!='collision_pairs'}
    aa={tuple(x['parts']):x for x in a['collision_pairs']}
    bb={tuple(x['parts']):x for x in b['collision_pairs']}
    assert aa.keys()==bb.keys(), (aa.keys()-bb.keys(),bb.keys()-aa.keys())
    prepared=None
    for k,x in aa.items():
        y=bb[k]
        assert x['samples']==y['samples'], (k,x,y)
        assert math.isclose(x['max_overlap_mm3'],y['max_overlap_mm3'],rel_tol=1e-7,abs_tol=1e-6), (k,x,y)
        if x['angle_deg']!=y['angle_deg']:
            # Rigid transformations may perturb boolean volumes at machine precision.
            # Verify the optimized maximum angle against a fresh exact intersection.
            assert y['angle_deg'] is not None and x['angle_deg'] is not None, (k,x,y)
            if prepared is None:
                prepared=prepare()
            fixed,templates,shaft=prepared
            shapes={**fixed,**moving(templates,shaft,y['angle_deg'])}
            assert math.isclose(overlap(shapes[k[0]],shapes[k[1]]),x['max_overlap_mm3'],rel_tol=1e-7,abs_tol=1e-6), (k,x,y)

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--step',type=int,default=180)
    p.add_argument('--workers',type=int,default=2)
    args=p.parse_args()
    t=time.perf_counter()
    baseline=audit(args.step,workers=args.workers,reuse=False)
    original=time.perf_counter()-t
    t=time.perf_counter()
    optimized=audit(args.step,workers=args.workers)
    elapsed=time.perf_counter()-t
    compare(baseline,optimized)
    print(f'Equivalent reports; baseline {original:.2f}s; optimized {elapsed:.2f}s; speedup {original/elapsed:.2f}x')

if __name__=='__main__':
    main()
