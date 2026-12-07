"""Sampled exact-solid interference audit, not a continuous clearance proof."""
import argparse
import itertools
import json
import math
from pathlib import Path
from models.build import (
    ROOT, S, XS, MAIN_XS, pose, block, crank, piston, piston_ring,
    rod, rod_cap, rod_shell, main_cap, main_shell, cyl, head_gasket, cylinder_head, top_shapes, top_poses,
)

def volume(shape):
    return sum(s.Volume() for s in shape.solids().vals())

def overlap(a,b):
    aa,bb=a.val().BoundingBox(),b.val().BoundingBox()
    if any(min(getattr(aa,k+'max'),getattr(bb,k+'max')) <=
           max(getattr(aa,k+'min'),getattr(bb,k+'min')) for k in 'xyz'):
        return 0.0
    return volume(a.intersect(b))

def placed(q,xyz,angle=0):
    return q.rotate((0,0,0),(1,0,0),angle).translate(xyz) if angle else q.translate(xyz)

def prepare():
    fixed={'block':block(),'head_gasket':head_gasket(),'cylinder_head':cylinder_head()}
    for i,x in enumerate(MAIN_XS,1):
        for k,q in [('main_cap',main_cap()),('main_upper',main_shell(True)),
                    ('main_lower',main_shell(False))]:
            fixed[f'{k}_{i}']=placed(q,(x,0,0))
    templates={'rod':rod(),'rod_cap':rod_cap(),'rod_upper':rod_shell(True),
               'rod_lower':rod_shell(False),'piston':piston(),
               'pin':cyl(S['pin_diameter']/2,S['pin_length'],axis='x')}
    for j in range(3):
        templates[f'ring{j+1}']=piston_ring(j)
    templates.update({'top:'+k:q for k,q in top_shapes().items()})
    return fixed,templates,crank()

def moving(templates,shaft,deg):
    result={'crankshaft':placed(shaft,(0,0,0),-deg)}
    for i,x in enumerate(XS):
        y,z,pin,angle=pose(math.radians(deg),i)
        for k,q in templates.items():
            if k.startswith('top:'): continue
            is_rod=k.startswith('rod')
            result[f'{k}_{i+1}']=placed(q,(x,y,z) if is_rod else (x,0,pin),
                                        angle if is_rod else 0)
    for k,name,loc,angle in top_poses(deg):
        result[name]=placed(templates['top:'+k],loc,angle)
    return result

def pairs(fixed,movers):
    yield from itertools.product(fixed.items(),movers.items())
    yield from itertools.combinations(movers.items(),2)

def audit(step=30,tol=0.001):
    if not isinstance(step,int) or step<=0 or 720%step:
        raise ValueError('step must be a positive integer divisor of 720')
    if not math.isfinite(tol) or tol<0:
        raise ValueError('invalid volume threshold')
    fixed,templates,shaft=prepare()
    results={}
    def check(a,b,deg):
        name1,q1=a; name2,q2=b
        key=tuple(sorted((name1,name2)))
        v=overlap(q1,q2)
        if v>tol:
            item=results.setdefault(key,{'parts':list(key),'max_overlap_mm3':0,'angle_deg':None,'samples':0})
            item['samples']+=1
            if v>item['max_overlap_mm3']:
                item.update(max_overlap_mm3=v,angle_deg=deg)
    for a,b in itertools.combinations(fixed.items(),2):
        check(a,b,None)
    # Valve events require the full 720-degree engine cycle.
    for deg in range(0,720,step):
        print(f'Audit {deg} degrees',flush=True)
        for a,b in pairs(fixed,moving(templates,shaft,deg)):
            check(a,b,deg)
    return {'schema':1,'step_deg':step,'threshold_mm3':tol,
            'sample_angles_deg':list(range(0,720,step)),
            'equivalent_cycle_deg':720,'components':len(fixed)+len(moving(templates,shaft,0)),
            'collision_pairs':sorted(results.values(),key=lambda x:-x['max_overlap_mm3']),
            'status':'collisions_detected' if results else 'no_sampled_collisions'}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--step',type=int,default=30)
    parser.add_argument('--threshold',type=float,default=0.001)
    parser.add_argument('--output',type=Path,default=ROOT/'exports/collisions.json')
    parser.add_argument('--strict',action='store_true')
    args=parser.parse_args()
    report=audit(args.step,args.threshold)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(report,indent=2)+'\n')
    print(f"{len(report['collision_pairs'])} colliding pairs; report: {args.output}")
    for item in report['collision_pairs'][:15]:
        print(f"{item['parts']}: {item['max_overlap_mm3']:.4f} mm3 at {item['angle_deg']} deg")
    return int(args.strict and bool(report['collision_pairs']))

if __name__=='__main__':
    raise SystemExit(main())
