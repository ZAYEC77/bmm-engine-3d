"""Travel clearance check for the installed Octavia assembly, in millimetres.

Run from the project root on the exported GLB. This supplements the CAD
audit at stock height. Manifold operates on tessellated solids; a positive
result at a coincident machined fit needs checking on the original BREP.
"""
import argparse
import json
from pathlib import Path

import manifold3d as md
import numpy as np
import trimesh

from models import build as m, suspension as s


def read_meshes(path):
    scene = trimesh.load(path,force='scene',process=False)
    meshes = {}
    for key in scene.graph.nodes_geometry:
        transform,gid = scene.graph[key]
        geo = scene.geometry[gid]
        xyz = trimesh.transform_points(geo.vertices,transform)*1000
        meshes[key] = (xyz[:,[0,2,1]]*[1,-1,1],np.asarray(geo.faces))
    return meshes


def solid(key,vertices,faces,hulls):
    # GLB separates normals at feature edges. Join only spatial duplicates.
    _,indices,remap = np.unique(vertices.round(6),axis=0,return_index=True,return_inverse=True)
    vertices = vertices[indices]
    faces = remap[faces]
    faces = faces[(faces!=np.roll(faces,1,axis=1)).all(axis=1)]
    mesh = md.Mesh64(np.ascontiguousarray(vertices,dtype=np.float64),
                     np.ascontiguousarray(faces,dtype=np.uint64))
    mesh.merge()
    try:
        body = md.Manifold(mesh)
    except md.ManifoldError:
        # Conservative fallback for open STEP triangulations. Never drop
        # a candidate: an intersecting hull still causes a failed scan.
        hulls.add(key)
        body = md.Manifold.hull_points(vertices)
    if body.status()!=md.Error.NoError or body.is_empty():
        raise ValueError(f'{key}: invalid solid {body.status()}')
    return body


def pose(rig,ids,lift,rack=0):
    matrices,shafts = {},{}
    for name in ids:
        corner = rig['corners'][name]
        for track in corner['tracks']:
            mat = s.sample(track,lift,rack)
            matrices.update(dict.fromkeys(track['keys'],mat))
            if track['part']=='upright':
                shafts[corner['shaft']] = (corner['span'],mat,'front' if 'flex' in corner else '')
                for key in corner.get('flex',[]):
                    shafts[key]=(corner['span'],mat,key)
    if 'roll_twist' in matrices:
        shafts['roll_bar']=(matrices.pop('roll_twist'),matrices.pop('roll_bar'),'bar')
    return matrices,shafts


def shaft_points(points,span,mat,kind=''):
    if kind=='bar':
        t=np.clip((points[:,0:1]-m.FRAME_X+180)/360,0,1)
        left=points@mat[:3,:3].T+mat[:3,3]
        right=points@span[:3,:3].T+span[:3,3]
        return right+t*(left-right)
    # End lands continue under the CV gaiters. Keep them aligned with
    # their respective joints, interpolating only across the exposed span.
    a,b = span
    t = np.clip((points[:,0:1]-a)/(b-a),0,1)
    delta=points@mat[:3,:3].T+mat[:3,3]-points
    if not kind:
        return points+t*delta
    # Interpolate the two END cross sections, not a bent centreline.
    end=points.copy()
    end[:,0]=b
    end[:,2:3]-=m.HUB_DROP*(1-t)
    shift=t*(end@mat[:3,:3].T+mat[:3,3]-end)
    shift[t[:,0]==1]=delta[t[:,0]==1]
    if kind!='front':
        outer='_outer_' in kind
        weight=np.clip(((points[:,0:1]-(b if outer else a))*np.sign(b-a)*(-1 if outer else 1)-3)/61,0,1)
        base=delta if outer else 0
        # Small clamp and land translate as a unit at the shaft centre.
        u=71/abs(b-a)
        if outer:
            u=1-u
        centre=np.array([b,m.Q_AXLE[0],m.Q_AXLE[1]-m.HUB_DROP])
        neck=u*(mat[:3,:3]@centre+mat[:3,3]-centre)
        collar=base+weight*(neck-base)
        # The intermediate convolutions follow the shaft section, not the clamp.
        blend=np.clip((weight-.04)/.38,0,1)*np.clip((1-weight)/.2,0,1)
        collar+=blend*(shift-collar)
        # The rubber inner lip follows the inclined shaft independently
        # of the steel band. Spread its contact patch when articulated.
        if kind.endswith('_boot'):
            section=centre.copy()
            section[0]=a+u*(b-a)
            section[2]+=m.HUB_DROP*(1-u)
            radial=points-section
            radial[:,0]=0
            mask=(np.abs(points[:,0]-section[0])<7.1)&(np.linalg.norm(radial,axis=1)<17.3)
            collar[mask]=shift[mask]+radial[mask]*min(.04,np.linalg.norm(neck)/180)
            # Expand the bore at the last free fold under articulation.
            fold=(np.abs(np.abs(points[:,0]-section[0])-31)<.01)
            radial[:,2]+=-m.HUB_DROP*u*24/61 if not outer else m.HUB_DROP*(1-u)*24/61
            fold &= np.linalg.norm(radial,axis=1)<19
            collar[fold]+=radial[fold]*min(.04,np.linalg.norm(neck)/300)
        shift=collar
    return points+shift


def journal_fit(geo,side):
    """Check the concentric journal using cylinders, not inscribed polygons.

    The moulded D-bush has a circular bore exactly the size of the shaft.
    The stock CAD scan checks the mating faces. Verify the journal covers
    the whole bearing and has the declared radius at both section ends.
    A turn around its own axis must preserve the occupied cylinder.
    """
    bush = geo['roll_bush_'+side][0]
    lo,hi = bush[:,0].min(),bush[:,0].max()
    points,triangles = geo['roll_bar']
    xs = points[triangles,0]
    selection = (xs.min(1)<hi)&(xs.max(1)>lo)
    section = points[np.unique(triangles[selection])]
    axis = np.array([m.BAR_Y,m.BAR_Z])
    # Source vertices are expressed in mm before float32 GLB storage.
    if (section[:,0].min()>lo or section[:,0].max()<hi or
        np.max(np.abs(np.linalg.norm(section[:,1:]-axis,axis=1)-m.BAR_R))>2e-5 or
        abs(np.min(np.linalg.norm(bush[:,1:]-axis,axis=1))-m.BAR_R)>2e-5):
        raise ValueError('Geometry does not match the front journal datum')
    return np.array([[lo,*axis,1],[hi,*axis,1]])


def audit(geo,rig,ids,values,verbose=False,racks=(0,)):
    matrices,shafts = pose(rig,ids,0)
    moving = set(matrices)|set(shafts)
    keys = sorted(geo)
    missing = moving.difference(keys)
    if missing:
        raise ValueError('Missing bodies: '+str(missing))
    boxes = np.array([[v.min(0),v.max(0)] for v,_ in map(geo.get,keys)])
    centres = boxes.mean(axis=1)
    extents = boxes[:,1]-centres
    indexes = {k:i for i,k in enumerate(keys)}
    stock,hits,hulls = {},{},set()
    bearings = {('roll_bar','roll_bush_'+side):journal_fit(geo,side)
                for side in ('left','right')} if 'roll_bar' in moving else {}
    sweep = [np.full(3,np.inf),np.full(3,-np.inf)]
    candidate_count = 0
    moving_index = [indexes[k] for k in moving]
    peak = 0
    for lift,rack in ((v,r) for r in racks for v in values):
        matrices,shafts = pose(rig,ids,lift,rack)
        tested = set()
        current = {}
        bounds = boxes.copy()
        for key,mat in matrices.items():
            i = indexes[key]
            centre = mat[:3,:3]@centres[i]+mat[:3,3]
            half = np.abs(mat[:3,:3])@extents[i]
            bounds[i] = centre-half,centre+half
        for key,args in shafts.items():
            v,f = geo[key]
            points = shaft_points(v,*args)
            bounds[indexes[key]] = points.min(0),points.max(0)
            current[key] = solid(key,points,f,hulls)
        sweep[0] = np.minimum(sweep[0],bounds[moving_index,0].min(0))
        sweep[1] = np.maximum(sweep[1],bounds[moving_index,1].max(0))

        def placed(key):
            if key not in current:
                if key not in stock:
                    stock[key] = solid(key,*geo[key],hulls)
                body = stock[key]
                if key in matrices:
                    body = body.transform(matrices[key][:3])
                current[key] = body
            return current[key]

        for a in sorted(moving):
            lo,hi = bounds[indexes[a]]
            adjacent = ((bounds[:,1]>lo)&(bounds[:,0]<hi)).all(axis=1)
            for j in np.flatnonzero(adjacent):
                b = keys[j]
                if a==b:
                    continue
                pair = tuple(sorted((a,b)))
                if pair in tested:
                    continue
                # Rigid mates sharing a pose retain their nominal CAD clearance.
                if a in matrices and b in matrices and np.array_equal(matrices[a],matrices[b]):
                    continue
                tested.add(pair)
                if pair in bearings:
                    bar = shafts['roll_bar'][int(pair[1].endswith('left'))]
                    land = bearings[pair]
                    # An invariant cylinder against the same bore has the
                    # stock overlap. Reject any change of axis or scaling.
                    if (np.max(np.abs(land@bar.T-land))>1e-7 or
                        np.max(np.abs(bar[:3,:3].T@bar[:3,:3]-np.eye(3)))>1e-7):
                        raise ValueError('Front journal moved off its axis')
                    continue
                intersection = placed(a)^placed(b)
                if intersection.status()!=md.Error.NoError:
                    raise ValueError(f'{pair}: {intersection.status()}')
                overlap = intersection.volume()
                if overlap>.001:
                    if verbose and pair not in hits:
                        print('HIT',*pair,lift,rack,round(overlap,5),flush=True)
                    if pair not in hits or hits[pair][0]<overlap:
                        hits[pair] = [overlap,lift,rack]
        candidate_count += len(tested)
        peak = max(peak,len(tested))
        if verbose:
            print('checked',lift,rack,len(tested),len(hits),flush=True)
    return dict(moving=len(moving),candidates=candidate_count,max_candidates=peak,
                envelope_mm=np.array(sweep).tolist(),conservative_hulls=sorted(hulls),
                cylindrical_fits=list(bearings),
                collisions=[dict(pair=k,volume_mm3=v[0],travel_mm=v[1],rack_mm=v[2]) for k,v in sorted(hits.items())])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--glb',type=Path,default=Path('exports/bmm.glb'))
    parser.add_argument('--step',type=float,default=.25,help='maximum travel increment in mm')
    parser.add_argument('--rack-step',type=float,default=0,help='front rack increment in mm, zero for straight ahead')
    parser.add_argument('--output',type=Path)
    parser.add_argument('--verbose',action='store_true')
    args = parser.parse_args()
    rig = s.payload(m)
    limit = rig['limit']
    if not 0<args.step<=5:
        parser.error('Use a step in (0,5] mm')
    steps = int(np.ceil(limit/args.step))
    values = np.linspace(-limit,limit,steps*2+1)
    if not 0<=args.rack_step<=rig['steeringLimit']:
        parser.error('Invalid rack step')
    racks=[0.]
    if args.rack_step:
        stop=rig['steeringLimit']
        racks=np.linspace(-stop,stop,2*int(np.ceil(stop/args.rack_step))+1).tolist()
    geo = read_meshes(args.glb)
    # Same installed inventory as verify_exports. A chassis-only GLB
    # would miss contacts with the engine and drivetrain.
    if len(geo)!=1005:
        raise ValueError(f'Expected 1005 installed bodies, found {len(geo)}')
    required = s.COLORS.keys() | s.road_wheel.COLORS.keys()
    if not required<=geo.keys():
        raise ValueError('Incomplete chassis: '+str(required-geo.keys()))
    result = dict(components=len(geo),range_mm=[-limit,limit],lift_samples=len(values),rack_mm=racks,
                  step_mm=limit/steps,threshold_mm3=.001)
    for axle,ids in [('front',['fl','fr']),('rear',['rl','rr'])]:
        result[axle] = audit(geo,rig,ids,values,verbose=args.verbose,racks=racks if axle=='front' else [0.])
    # If they overlap, scanning one axle at a time is insufficient.
    gap = result['rear']['envelope_mm'][0][1]-result['front']['envelope_mm'][1][1]
    result['longitudinal_separation_mm'] = gap
    report = json.dumps(result,indent=2)
    if args.output:
        args.output.write_text(report+'\n')
    print(report)
    if gap<=0 or result['front']['collisions'] or result['rear']['collisions']:
        raise SystemExit(1)


if __name__=='__main__':
    main()
