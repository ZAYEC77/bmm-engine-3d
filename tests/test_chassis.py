"""Physical directions, mounting coordinates and viewer linkage endpoints."""
import json
import shutil
import subprocess

import cadquery as cq
import numpy as np
import pytest

from models import build as m, drivetrain as d, road_wheel as wheel, suspension


def test_wheel_stations_and_driven_parts():
    assert wheel.RADIUS == pytest.approx(315.95)
    centres = {k: wheel.centre(m, k) for k in wheel.CORNERS}
    assert centres['rl'][1] - centres['fl'][1] == 2578
    for axle, track in [('f', 1541), ('r', 1514)]:
        left, right = centres[axle+'l'], centres[axle+'r']
        assert (left[0]+right[0])/2 == m.FRAME_X
        assert left[0]-right[0]-2*50 == track
        assert left[1:] == right[1:]
    rig = suspension.payload(m)
    motion = d.motion(m)
    assert set(rig['corners']) == set(centres)
    for corner, (x, y, z) in centres.items():
        front = corner.startswith('f')
        side = 'left' if corner.endswith('l') else 'right'
        hub = side+'_wheel_hub' if front else 'awd_hub_'+side
        prefix = 'susp_'+corner+'_'
        moving = rig['corners'][corner]['rigid']
        assert hub in moving and prefix+'caliper' in moving
        assert prefix+'caliper' not in motion
        keys = {k for k in wheel.COLORS if k.startswith('wheel_'+corner+'_')}
        assert len(keys) == 9
        keys.add(prefix+'disc')
        assert keys.issubset(moving)
        for key in keys:
            assert motion[key] == motion[hub]
            assert motion[key][0][1:] == (y, z)
            assert motion[key][1] == 'x'
        for gear in ['N','1','2','3','4','5','6','R']:
            rates = d.rates(m, gear)
            uncoupled = d.rates(m, gear, coupled=False)
            for key in keys:
                assert rates[key] == rates[hub]
                assert uncoupled[key] == (rates[hub] if front else 0)
            # +Y is toward the rear axle. In the vehicle frame, forward
            # rolling moves the tread at the top toward the radiator (-Y).
            for sign in (-1, 1):
                sample = cq.Workplane(obj=cq.Vertex.makeVertex(x, y, z+sign*wheel.RADIUS))
                tyre = 'wheel_'+corner+'_tyre'
                point = d.rotate(sample, motion[tyre][:2], 30*rates[tyre]).val().Center()
                if gear == 'N':
                    assert point.y == pytest.approx(y)
                else:
                    assert (point.y-y)*sign*(1 if gear == 'R' else -1) > 0


def test_kinematic_closure_over_entire_travel():
    rig = suspension.payload(m)
    front = suspension.front_suspension
    rear = suspension.rear_suspension
    stabilizer = suspension.rear_stabilizer
    datums = {'f':front.datums(suspension),'r':rear.datums(suspension)}
    assert rig['limit']==25
    for corner,r in rig['corners'].items():
        axle = corner[0]
        p = datums[axle]
        sign = r['sign']
        origin = np.array([m.FRAME_X,*r['face'][1:]])
        def world(point):
            return origin+np.array(point)*[sign,1,1]
        # A single cross-car bar has one pose shared by both sides.
        tracks = {row['part']:row for row in r['tracks']}
        tracks.update({row['part']:row for row in rig['corners'][axle+'l']['tracks']
                       if row['part'] in ('roll_bar','susp_rear_bar')})
        def moved(part,point):
            matrix = poses[part]
            return matrix[:3,:3] @ world(point)+matrix[:3,3]
        def meet(a,b):
            assert np.linalg.norm(a-b)<1e-5, (corner,lift,a,b)
        for lift in np.linspace(-25,25,201):
            poses = {part:suspension.sample(track,lift) for part,track in tracks.items()}
            # All control arms, carriers and coupling rods are rigid.
            for name,mat in poses.items():
                if name!='spring':
                    rmat = mat[:3,:3]
                    assert np.max(np.abs(rmat.T@rmat-np.eye(3)))<2e-7, (name,lift)
            assert abs(moved('upright',p['hub'])[2]-origin[2]-lift)<1e-5
            if axle=='f':
                for eye in ('front','rear'):
                    meet(moved('lower',p[eye]),world(p[eye]))
                meet(moved('ball',p['ball']),moved('upright',p['ball']))
                meet(moved('link',p['end']),moved('roll_bar',p['end']))
                meet(moved('link',p['tab']),moved('damper',p['tab']))
                meet(moved('rod',p['top']),world(p['top']))
                meet(moved('spring',p['spring']),moved('damper',p['spring']))
            else:
                for name,(a,b) in rear.ARMS.items():
                    meet(moved(name,a),world(a))
                    meet(moved(name,b),moved('upright',b))
                for bolt in rear.BLADE_BOLTS:
                    meet(moved('trailing',bolt),moved('upright',bolt))
                deflection = moved('trailing',rear.EYE)-world(rear.EYE)
                assert abs(deflection[0])<1.2
                meet(deflection[1:],np.zeros(2))
                meet(moved('link',stabilizer.TOP),moved('trailing',stabilizer.TOP))
                meet(moved('link',stabilizer.TIP),moved('susp_rear_bar',stabilizer.TIP))
                meet(moved('damper',rear.DAMPER),moved('upright',rear.DAMPER))
                meet(moved('rod',p['damper'][1]),world(p['damper'][1]))
            # A rigid piston must remain inside the sleeve, on axis and
            # above the blind end. A zero-overlap test alone misses pullout.
            foot,head = (p['base'],p['top']) if axle=='f' else p['damper']
            nominal = np.subtract(head,foot)
            axis = nominal/np.linalg.norm(nominal)
            offset = moved('damper',head)-moved('rod',head)
            direction = moved('rod',head)-moved('rod',np.subtract(head,axis))
            travel = offset @ direction
            meet(offset,travel*direction)
            assert 0 < suspension.ROD_INSERT+travel < suspension.BORE_DEPTH


@pytest.mark.skipif(not shutil.which('node'), reason='Requires Node.js')
def test_viewer_suspension_pivots_and_reset():
    source = (m.ROOT/'viewer/template.html').read_text()
    js = (m.ROOT/'viewer/vendor/three.min.js').read_text()
    js += '\nconst drive='+json.dumps(d.payload(m))+';\n'
    js += """
const assert=require('node:assert/strict');
const meshes=Object.fromEntries(['roll_bar',...drive.keys,...Object.keys(drive.axes)].map(k=>[k,new THREE.Object3D()]));
const driveMesh=k=>meshes[k], inputs={}, $=k=>inputs[k]??={checked:false,value:0};
for(const k of ['roll_bar',...Object.values(drive.chassis.corners).flatMap(r=>r.flex||[])]){const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.BufferAttribute(new Float32Array(9),3));meshes[k]=new THREE.Mesh(g);}
function scheduleViewerSave(){}
for(const {shaft,barKeys,span:[a,b],face:[,y,z]} of Object.values(drive.chassis.corners)){
 const g=new THREE.BufferGeometry();
 g.setAttribute('position',new THREE.BufferAttribute(new Float32Array([a,y,z+(barKeys?drive.chassis.drop:0),b,y,z,b,y,z+1]),3));
 meshes[shaft]=new THREE.Mesh(g);
}
"""
    js += source.split('// BEGIN suspension travel')[1].split('// END suspension travel')[0]
    js += """
const vec=p=>new THREE.Vector3(...p);
function near(a,b){assert.ok(a.distanceTo(b)<.0002,a.toArray()+' != '+b.toArray())}
function check(front,rear,dt=0){
  // The drive has already rotated the wheels around their nominal axes.
  for(const [k,[pivot]] of Object.entries(drive.axes)){
    const m=driveMesh(k),p=vec(pivot);
    m.rotation.x=.72;
    m.position.copy(p).applyQuaternion(m.quaternion).negate().add(p);
  }
  suspensionTravel(dt);
  for(const [id,r] of Object.entries(chassis.corners)){
    const lift=id.startsWith('f')?front:rear,prefix='susp_'+id+'_';
    const hub=vec(r.face);hub.x-=r.sign*50;
    const upright=driveMesh(prefix+'carrier').matrix;
    const pivot=hub.clone().applyMatrix4(upright);
    assert.ok(Math.abs(pivot.z-hub.z-lift)<1e-5);
    for(const k of r.rigid)near(hub.clone().applyMatrix4(driveMesh(k).matrix),pivot);
    const top=hub.clone();top.z+=260;
    const tyre=driveMesh('wheel_'+id+'_tyre');
    const expected=top.clone().sub(hub).applyAxisAngle(vec([1,0,0]),.72).add(hub).applyMatrix4(upright);
    near(top.clone().applyMatrix4(tyre.matrix),expected);
    const mesh=driveMesh(r.shaft),attr=mesh.geometry.attributes.position;
    for(let i=0;i<2;i++){
      const land=vec([r.span[i],r.face[1],r.face[2]]);
      if(r.barKeys&&!i){
        const start=vec([r.span[0],r.face[1],r.face[2]+chassis.drop]);
        const end=vec([r.span[1],r.face[1],r.face[2]]);
        const inner=start.clone().applyMatrix4(mesh.matrix);
        land.x=inner.x;land.z=start.z;
        assert.ok(Math.abs(inner.distanceTo(end.clone().applyMatrix4(upright))-start.distanceTo(end))<1e-5);
        for(const k of r.barKeys)near(start.clone().applyMatrix4(driveMesh(k).matrix),inner);
      }
      near(new THREE.Vector3().fromBufferAttribute(attr,i).applyMatrix4(mesh.matrix),
           i?land.applyMatrix4(upright):land);
    }
  }
}
const limit=chassis.limit;
for(const [f,r] of [[0,0],[limit,-limit],[-limit,limit],[0,limit],[3.25,-7.875]]){
  $('frontTravel').value=f;$('rearTravel').value=r;
  check(f,r);check(f,r);
}
for(const shift of [-chassis.steeringLimit,-18,9.75,18,chassis.steeringLimit,0]){rackControl.value=shift;check(3.25,-7.875);}
bumpTest.checked=true;bumpTest.onchange();
check(0,-limit);check(limit,0,1000);check(limit,0);
$('levelCar').onclick();
assert.ok(!bumpTest.checked&&!$('frontTravel').disabled&&!$('rearTravel').disabled);
check(0,0);
"""
    subprocess.run(['node','-'],input=js,text=True,check=True)


def test_front_knuckle_interfaces():
    parts = suspension.front_suspension.shapes(m,suspension,820.5)
    body = parts['carrier'].val()
    assert body.isValid() and len(body.Solids())==1
    assert body.isInside((638.4,133,-23))  # installed tapered pin
    assert body.isInside((650,133,-23))
    # Shaft swept the underside of the clamp at -25 mm lift, -36 mm rack.
    assert not body.isInside((600,43,32.3))
    for sign in (-1,1):
        assert not body.isInside((728,-103,sign*64))
        assert body.isInside((728,-113,sign*64))
        for y in (-42,42):
            assert not body.isInside((766,y,42*sign))
            assert body.isInside((766,y,34*sign))
    assert body.distance(parts['caliper'].val())<1e-5


def test_steering_at_bump_and_lock():
    rig = suspension.payload(m)
    geometry = suspension.steering
    for side in ('fl','fr'):
        corner=rig['corners'][side]
        origin=np.array([m.FRAME_X,*corner['face'][1:]])
        def world(point):
            return point*[corner['sign'],1,1]+origin
        for travel in (-25,-10.75,0,18.25,25):
            for rack in np.linspace(-geometry.LIMIT,geometry.LIMIT,25):
                matrices={r['part']:suspension.sample(r,travel,rack)
                          for r in corner['tracks']}
                def move(part,point):
                    mat=matrices[part]
                    return mat[:3,:3]@world(point)+mat[:3,3]
                anchor=world(geometry.INNER)+[rack,0,0]
                tip=move('upright',geometry.END)
                assert np.linalg.norm(move('tie',geometry.INNER)-anchor)<.002
                assert np.linalg.norm(move('tip',geometry.END)-tip)<.01
                assert abs(np.linalg.norm(tip-anchor)-np.linalg.norm(geometry.END-geometry.INNER))<.01
                if abs(rack)==geometry.LIMIT:
                    assert matrices['upright'][1,0]*rack < 0


def test_turning_circle_reference():
    # Outer front wheel centre describes a nominal 10.2 m diameter.
    # Check both directions independently at design ride height.
    rig = suspension.payload(m)
    for direction in (-1, 1):
        for side in ('fl', 'fr'):
            corner = rig['corners'][side]
            track = next(t for t in corner['tracks'] if t['part'] == 'upright')
            pose = suspension.sample(track, 0, direction*rig['steeringLimit'])
            degrees = np.degrees(np.arctan2(pose[1, 0], pose[0, 0]))
            inner = direction*corner['sign'] < 0
            assert -direction*degrees == pytest.approx(41.96 if inner else 30.36, abs=.15)


def test_front_shafts_spin_about_a_single_rigid_line():
    rig = suspension.payload(m)
    for side in ('fl','fr'):
        corner = rig['corners'][side]
        a,b = corner['span']
        inside = np.array([a,*m.Q_AXLE])
        outside = np.array([b,*corner['face'][1:]])
        track = next(t for t in corner['tracks'] if t['part']=='upright')
        for k in corner['barKeys']:
            origin, end, rate = d.motion(m)[k]
            assert np.allclose(origin,inside) and np.allclose(end,outside)
            assert rate == corner['sign']*d.motion(m)[corner['shaft'].replace('halfshaft','inner_cv')][2]
        plunge = []
        for lift in np.linspace(-25,25,21):
            for rack in np.linspace(-rig['steeringLimit'],rig['steeringLimit'],25):
                hub = suspension.sample(track,lift,rack)
                pose = suspension.shaft_pose(m, corner,hub)
                rot = pose[:3,:3]
                assert np.max(abs(rot.T@rot-np.eye(3))) < 1e-10
                assert abs(np.linalg.det(rot)-1) < 1e-10
                tip = rot@outside+pose[:3,3]
                assert np.linalg.norm(tip-hub[:3,:3]@outside-hub[:3,3]) < 1e-9
                start = rot@inside+pose[:3,3]
                assert np.linalg.norm(start[1:]-inside[1:]) < 1e-9
                plunge.append((start[0]-a)*corner['sign'])
        assert min(plunge)<0<max(plunge)
