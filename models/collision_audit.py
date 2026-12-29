"""Sampled exact-solid interference audit, not a continuous clearance proof."""
import faulthandler
faulthandler.enable()
import argparse
import hashlib
import itertools
import json
import math
import tempfile
import time
import cadquery as cq
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from models import build, drivetrain
from models.audit_schedule import shard_angles
from models.intersection_cache import open_cache, shape_digest
from models.build import (
    detail_shapes, detail_poses, guard_shapes, guard_poses, timing_service_shapes, timing_service_poses,
    oil_hardware, oil_hardware_poses, head_hardware, head_hardware_poses, block_fittings, block_fitting_poses, crank_encoder, magnetic_track, gearbox_shapes, vehicle_shapes, flywheel_shapes, flywheel_poses,
    head_bolt, head_bolt_washer, head_fastener_positions,
    ROOT, S, XS, MAIN_XS, pose, block, crank, piston, piston_ring, piston_pin, pin_clip, rod_bush, cap_bolt,
    rod, rod_cap, rod_shell, main_cap, main_shell, cyl, head_gasket, cylinder_head, top_shapes, top_poses, spring, spring_height_for_name, timing_shapes, timing_poses, timing_belt, lubrication_shapes, pump_shapes, pump_poses, exhaust_shapes, turbo_fixed_shapes, turbo_rotor, turbo_pose, intake_shapes, charge_shapes, turbo_service_shapes, auxiliary_shapes, cooling_shapes, accessory_shapes, accessory_poses, accessory_fixed_shapes, accessory_unit_moving_shapes,
)

def volume(shape):
    return sum(s.Volume() for s in shape.solids().vals())

def bounds(q):
    b=q.val().BoundingBox()
    return tuple((getattr(b,k+'min'),getattr(b,k+'max')) for k in 'xyz')

def boxes_overlap(a,b):
    return all(min(x[1],y[1]) > max(x[0],y[0]) for x,y in zip(a,b))

def overlap(a,b):
    if not boxes_overlap(bounds(a),bounds(b)):
        return 0.0
    return volume(a.intersect(b))

def placed(q,xyz,angle=0):
    return q.rotate((0,0,0),(1,0,0),angle).translate(xyz) if angle else q.translate(xyz)

def audit_instances(parts):
    """Give each scan its own topology, including parts already at world origin.

    The 02Q and AWD generators retain live Workplanes across calls. OCCT
    booleans can update flags and p-curves on their inputs, changing the
    serialized BREP used for the next audit's persistent keys. CadQuery
    translates with copy=True even at zero displacement, as for detail_poses.
    """
    return {name: placed(q, (0, 0, 0)) for name, q in parts.items()}

def prepare():
    fixed={'block':block(),'head_gasket':head_gasket(),'cylinder_head':cylinder_head()}
    guards=guard_shapes()
    for key,name,loc in guard_poses():
        fixed[name]=placed(guards[key],loc)
    hardware=head_hardware()
    for key,name,loc in head_hardware_poses():
        fixed[name]=placed(hardware[key],loc)
    fittings=block_fittings()
    for key,name,loc in block_fitting_poses():
        fixed[name]=placed(fittings[key],loc)
    for i,loc in head_fastener_positions():
        fixed[f'head_bolt_{i}']=placed(head_bolt(),loc)
        fixed[f'head_bolt_washer_{i}']=placed(head_bolt_washer(),loc)
    fixed.update(lubrication_shapes())
    oil_parts=oil_hardware()
    for key,name,loc in oil_hardware_poses():
        fixed[name]=placed(oil_parts[key],loc)
    fixed.update(exhaust_shapes())
    fixed.update(turbo_fixed_shapes())
    fixed.update(intake_shapes())
    fixed.update(charge_shapes())
    fixed.update(audit_instances(gearbox_shapes()))
    fixed.update(vehicle_shapes())
    fixed.update(audit_instances(drivetrain.shapes(build)))
    fixed.update(turbo_service_shapes())
    fixed.update(auxiliary_shapes())
    fixed.update(cooling_shapes())
    fixed.update(accessory_fixed_shapes())
    for i,x in enumerate(MAIN_XS,1):
        for k,q in [('main_cap',main_cap()),('main_upper',main_shell(True)),
                    ('main_lower',main_shell(False)),
                    ('main_bolt_neg',cap_bolt('main',-1)),('main_bolt_pos',cap_bolt('main',1))]:
            fixed[f'{k}_{i}']=placed(q,(x,0,0))
    templates={'rod':rod(),'rod_cap':rod_cap(),'rod_upper':rod_shell(True),
               'rod_lower':rod_shell(False),'piston':piston(),
               'rod_bolt_neg':cap_bolt('rod',-1),'rod_bolt_pos':cap_bolt('rod',1),
               'pin':piston_pin(),'rod_bush':rod_bush(),
               'pin_clip_neg':pin_clip(-1),'pin_clip_pos':pin_clip(1)}
    for j in range(3):
        templates[f'ring{j+1}']=piston_ring(j)
    for key in drivetrain.motion(build):
        templates['drive:'+key]=fixed.pop(key)
    templates.update({'top:'+k:q for k,q in top_shapes().items()})
    templates.update({'timing:'+k:q for k,q in timing_shapes().items()})
    templates.update({'timing:'+k:q for k,q in timing_service_shapes().items()})
    templates.update({'pump:'+k:q for k,q in pump_shapes().items()})
    templates['crank:encoder']=crank_encoder()
    templates['crank:track']=magnetic_track()
    templates['piston_34']=piston(True)
    templates.update({'crank:'+k:q for k,q in flywheel_shapes().items()})
    templates['turbo:rotor']=turbo_rotor()
    templates.update({'accessory:'+k:q for k,q in {**accessory_shapes(),**accessory_unit_moving_shapes()}.items()})
    # Include the detached optional studies in the clearance audit too.
    details=detail_shapes()
    for key,name,loc in detail_poses():
        if name in fixed: raise ValueError(name)
        fixed[name]=placed(details[key],loc)
    return fixed,templates,crank()

def moving_poses(templates,deg):
    # The cranktrain is periodic after 360 degrees; upper events are not.
    # Forward is -Y. A positive turn about +X moves the tyre crown
    # towards the radiator. The original crankpin and belt generators
    # take a clockwise mathematical angle, opposite the installed one.
    lower=-(deg%360)
    yield 'crankshaft','crankshaft',(0,0,0),-lower
    yield 'crank:encoder','crank_encoder',(0,0,0),-lower
    yield 'crank:track','magnetic_track',(0,0,0),-lower
    for k,name,angle in flywheel_poses(lower):
        yield 'crank:'+k,name,(0,0,0),angle
    for key, pivot, angle in drivetrain.positions(build, deg):
        yield 'drive:'+key, key, pivot, angle
    for i,x in enumerate(XS):
        y,z,pin,angle=pose(math.radians(lower),i)
        for k in templates:
            if k.startswith(('drive:','crank:','top:','timing:','pump:','turbo:','accessory:')): continue
            if k==('piston' if i>=2 else 'piston_34'): continue
            instance='piston' if k=='piston_34' else k
            is_rod=k.startswith('rod')
            yield k,f'{instance}_{i+1}',(x,y,z) if is_rod else (x,0,pin),angle if is_rod else 0
    for k,name,loc,angle in top_poses(deg):
        yield 'top:'+k,name,tuple(loc),angle
    for k,name,loc,angle in timing_poses(-deg):
        yield 'timing:'+k,name,tuple(loc),angle
    for k,name,loc,angle in timing_service_poses(-deg):
        yield 'timing:'+k,name,tuple(loc),angle
    for k,name,loc,angle in pump_poses(-deg):
        yield 'pump:'+k,name,tuple(loc),angle
    # Representative independent rotor phase; swept envelope tested separately.
    loc,phase=turbo_pose(0)
    yield 'turbo:rotor','turbo_rotor',loc,phase
    for k,name,loc,angle in accessory_poses(deg):
        yield 'accessory:'+k,name,loc,angle

def moving(templates,shaft,deg,transforms=None):
    result={}
    for k,name,loc,angle in moving_poses(templates,deg):
        q=(shaft if k=='crankshaft' else spring(spring_height_for_name(name,deg),inner=k=='top:valve_spring_inner')
           if k in ('top:valve_spring','top:valve_spring_inner') else timing_belt(-deg)
           if k=='timing:timing_belt' else templates[k])
        # Driveline pivots encode both the installed origin and axis.
        # Keep both in cache identity, even for equal angles on different shafts.
        result[name]=drivetrain.rotate(q,loc,angle) if k.startswith('drive:') else placed(q,loc,angle)
        if transforms is not None:
            transforms[name]=(loc,angle)
    return result

def pair_pose_key(n1,n2,transforms):
    # Names identify immutable shapes within this audit. A fixed part is
    # represented in world coordinates, so identity is its correct transform.
    identity=((0,0,0),0)
    a,b=transforms.get(n1,identity),transforms.get(n2,identity)
    # Exact tuple equality only: no quantization or approximate pose matching.
    if a==b:
        return n1,n2,'rigid'
    # Avoid floating-point subtraction or approximate relative pose keys.
    return n1,n2,a,b

def pairs(fixed,movers):
    yield from itertools.product(fixed.items(),movers.items())
    yield from itertools.combinations(movers.items(),2)

def scan(fixed,movers,tol,reference=False,static=False,transforms=None,volumes=None,persistent=None,identities=None):
    """Preserve original pair ordering and exact boolean argument ordering."""
    candidates=itertools.combinations(fixed.items(),2) if static else pairs(fixed,movers)
    cached={} if reference else {name:bounds(q) for name,q in itertools.chain(fixed.items(),movers.items())}
    hits=[]
    for (n1,q1),(n2,q2) in candidates:
        if reference:
            v=overlap(q1,q2)
        else:
            if not boxes_overlap(cached[n1],cached[n2]):
                continue
            # Springs and timing belt change shape, not just pose. Never reuse a rigid-pair
            # result for deforming parts (including persistent cache entries).
            if n1.startswith('spring_') or n2.startswith('spring_') or 'timing_belt' in (n1,n2):
                v=volume(q1.intersect(q2))
                if v>tol:
                    hits.append((tuple(sorted((n1,n2))),v))
                continue
            key=pair_pose_key(n1,n2,transforms) if volumes is not None else None
            if volumes is not None and key in volumes:
                v=volumes[key]
            else:
                if persistent is None:
                    v=volume(q1.intersect(q2))
                else:
                    identity=((0,0,0),0)
                    poses=transforms or {}
                    v=persistent.volume(identities[n1],identities[n2],
                                        (poses.get(n1,identity),poses.get(n2,identity)),
                                        lambda:volume(q1.intersect(q2)), pair=(n1,n2))
                if volumes is not None:
                    volumes[key]=v
        if v>tol:
            hits.append((tuple(sorted((n1,n2))),v))
    return hits

def snapshot_digests(snapshot):
    """Fingerprint the actual BREP bytes consumed by every spawned worker."""
    fixed,templates,shaft=snapshot
    def file_digest(path):
        return hashlib.sha256(path.read_bytes()).hexdigest()
    return ({name:file_digest(path) for name,path in fixed.items()},
            {name:file_digest(path) for name,path in templates.items()},
            file_digest(shaft))


def shape_identities(fixed,templates,shaft,snapshot=None):
    if snapshot is None:
        ids={name:shape_digest(q) for name,q in fixed.items()}
        base={k:shape_digest(q) for k,q in templates.items()}
        shaft_digest=shape_digest(shaft)
    else:
        # Do not re-export a restored BREP just to fingerprint it; the
        # exact serialized input and CAD/library namespace identify it.
        ids,base,shaft_digest=snapshot_digests(snapshot)
    base['crankshaft']=shaft_digest
    ids.update({name:base[k] for k,name,loc,angle in moving_poses(templates,0)})
    return ids

_WORKER=None

def save_prepared(fixed, templates, shaft, directory):
    """Snapshot exactly the prepared assembly, before any scan mutates it.

    Spawned workers must not independently reconstruct the same castings:
    OCCT can produce different BREP topology/order for equivalent geometry.
    Keep the actual BREP inputs (not approximate meshes, names or hashes of
    dimensions alone) and preserve the order of the two dictionaries.
    This is a private per-audit snapshot, not a persistent geometry cache.
    """
    directory=Path(directory)
    def write(group, parts):
        paths={}
        for index,(name,q) in enumerate(parts.items()):
            path=directory/f'{group}-{index}.brep'
            # A physical audit template is one BREP object (which can itself
            # contain multiple solids). Never silently drop Workplane objects.
            if len(q.vals())!=1:
                raise ValueError(f'expected one BREP object: {group} {name}')
            if not q.val().exportBrep(str(path)):
                raise RuntimeError(f'cannot snapshot {group} {name}')
            paths[name]=path
        return paths
    return (write('fixed',fixed),write('template',templates),
            write('shaft',{'crankshaft':shaft})['crankshaft'])


def load_prepared(snapshot):
    """Import independent topology in each worker, with original world poses."""
    def read(path):
        return cq.Workplane('XY').newObject([cq.Shape.importBrep(str(path))])
    fixed,templates,shaft=snapshot
    return ({name:read(path) for name,path in fixed.items()},
            {name:read(path) for name,path in templates.items()},read(shaft))


def init_worker(tol,reuse,snapshot):
    global _WORKER
    _WORKER=(*load_prepared(snapshot),tol,reuse,snapshot)

def scan_angles(angles):
    fixed,templates,shaft,tol,reuse,snapshot=_WORKER
    volumes={} if reuse else None
    persistent=open_cache() if reuse else None
    identities=shape_identities(fixed,templates,shaft,snapshot) if persistent else None
    result=[]
    for deg in angles:
        started=time.perf_counter()
        transforms={}
        movers=moving(templates,shaft,deg,transforms)
        hits=scan(fixed,movers,tol,transforms=transforms,volumes=volumes,persistent=persistent,identities=identities)
        result.append((deg,hits,time.perf_counter()-started))
    if persistent:
        print(f'Intersection cache hits={persistent.hits} misses={persistent.misses}',flush=True)
        persistent.close()
    return result

def angle_batches(angles,workers):
    # Assign corresponding angles in both revolutions to the same process.
    groups={}
    for deg in angles:
        groups.setdefault(deg%360,[]).append(deg)
    batches=[[] for _ in range(min(workers,len(groups)))]
    for i,group in enumerate(groups.values()):
        batches[i%len(batches)].extend(group)
    return [sorted(batch) for batch in batches]

def audit(step=30,tol=0.001,workers=1,reference=False,reuse=True,shard=0,shards=1):
    if not isinstance(step,int) or step<=0 or 720%step:
        raise ValueError('step must be a positive integer divisor of 720')
    if not math.isfinite(tol) or tol<0:
        raise ValueError('invalid volume threshold')
    if not isinstance(workers,int) or workers<1:
        raise ValueError('workers must be positive')
    if reference and workers!=1:
        raise ValueError('reference mode requires one worker')
    if not 1<=shards<=len({a%360 for a in range(0,720,step)}) or not 0<=shard<shards:
        raise ValueError('invalid shard configuration')
    started=time.perf_counter()
    fixed,templates,shaft=prepare()
    angles=shard_angles(step,shard,shards)
    results={}
    def record(hits,deg):
        for key,v in hits:
            item=results.setdefault(key,{'parts':list(key),'max_overlap_mm3':0,'angle_deg':None,'samples':0})
            item['samples']+=1
            if v>item['max_overlap_mm3']:
                item.update(max_overlap_mm3=v,angle_deg=deg)
    workers=min(workers,len(angles))
    # Export before the static scan, which may update OCCT input topology.
    # Workers in a parallel audit see the same prepared assembly.
    with tempfile.TemporaryDirectory(prefix='bmm-audit-') as directory:
        snapshot=save_prepared(fixed,templates,shaft,directory) if workers>1 else None
        return _audit_prepared(fixed,templates,shaft,angles,step,tol,workers,
                               reference,reuse,shard,started,results,record,snapshot)


def _audit_prepared(fixed,templates,shaft,angles,step,tol,workers,
                    reference,reuse,shard,started,results,record,snapshot):
    persistent=open_cache() if reuse and not reference else None
    identities=shape_identities(fixed,templates,shaft,snapshot) if persistent else None
    if shard==0:
        record(scan(fixed,{},tol,reference=reference,static=True,persistent=persistent,identities=identities),None)
    count=len(fixed)+len(moving(templates,shaft,0))
    if workers==1:
        volumes={} if reuse and not reference else None
        for deg in angles:
            t=time.perf_counter()
            transforms={}
            movers=moving(templates,shaft,deg,transforms)
            record(scan(fixed,movers,tol,reference=reference,transforms=transforms,volumes=volumes,persistent=persistent,identities=identities),deg)
            print(f'Audit {deg} degrees ({time.perf_counter()-t:.2f}s)',flush=True)
    else:
        import multiprocessing
        with ProcessPoolExecutor(max_workers=workers,mp_context=multiprocessing.get_context('spawn'),
                                 initializer=init_worker,initargs=(tol,reuse,snapshot)) as pool:
            batches=angle_batches(angles,workers) if reuse else [[deg] for deg in angles]
            all_results=[item for batch in pool.map(scan_angles,batches) for item in batch]
            for deg,hits,elapsed in sorted(all_results,key=lambda item:item[0]):
                record(hits,deg)
                print(f'Audit {deg} degrees ({elapsed:.2f}s worker time)',flush=True)
    if persistent:
        print(f'Intersection cache hits={persistent.hits} misses={persistent.misses}',flush=True)
        persistent.close()
    print(f'Audit wall time: {time.perf_counter()-started:.2f}s ({workers} worker(s))',flush=True)
    return {'schema':1,'step_deg':step,'threshold_mm3':tol,
            'sample_angles_deg':angles,
            'equivalent_cycle_deg':720,'components':count,
            'collision_pairs':sorted(results.values(),key=lambda x:-x['max_overlap_mm3']),
            'status':'collisions_detected' if results else 'no_sampled_collisions'}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--step',type=int,default=30)
    parser.add_argument('--threshold',type=float,default=0.001)
    parser.add_argument('--output',type=Path,default=ROOT/'exports/collisions.json')
    parser.add_argument('--strict',action='store_true')
    parser.add_argument('--workers',type=int,default=1,help='Independent CAD worker processes')
    parser.add_argument('--reference',action='store_true',help='Original uncached serial pair checks')
    parser.add_argument('--no-reuse',action='store_true',help='Disable cross-sample result reuse')
    parser.add_argument('--shard',type=int,default=0)
    parser.add_argument('--shards',type=int,default=1)
    args=parser.parse_args()
    report=audit(args.step,args.threshold,args.workers,args.reference,not args.no_reuse,args.shard,args.shards)
    if args.shards>1:
        report.update(shard=args.shard,shards=args.shards)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(report,indent=2)+'\n')
    print(f"{len(report['collision_pairs'])} colliding pairs; report: {args.output}")
    for item in report['collision_pairs']:
        print(f"{item['parts']}: {item['max_overlap_mm3']:.4f} mm3 at {item['angle_deg']} deg")
    return int(args.strict and bool(report['collision_pairs']))

if __name__=='__main__':
    raise SystemExit(main())
