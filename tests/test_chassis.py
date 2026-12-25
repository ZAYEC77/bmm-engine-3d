"""Physical directions, mounting coordinates and viewer linkage endpoints."""
import json
import shutil
import subprocess

import cadquery as cq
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


@pytest.mark.skipif(not shutil.which('node'), reason='Requires Node.js')
def test_viewer_suspension_pivots_and_reset():
    source = (m.ROOT/'viewer/template.html').read_text()
    # Use the shipped THREE bundle, including its restricted exports.
    js = (m.ROOT/'viewer/vendor/three.min.js').read_text()
    js += '\nconst drive='+json.dumps(d.payload(m))+';\n'
    js += """
const assert=require('node:assert/strict');
const meshes=Object.fromEntries([...drive.keys,...Object.keys(drive.axes)].map(k=>[k,new THREE.Object3D()]));
const driveMesh=k=>meshes[k], inputs={}, $=k=>inputs[k]??={checked:false,value:0};
function scheduleViewerSave(){}
"""
    js += source.split('// BEGIN suspension travel')[1].split('// END suspension travel')[0]
    js += """
function near(a,b){assert.ok(a.distanceTo(b)<1e-7,a.toArray()+' != '+b.toArray())}
function check(front,rear,dt=0){
  for(const k of Object.keys(drive.axes))driveMesh(k).position.set(0,0,0);
  suspensionTravel(dt);
  for(const [id,r] of Object.entries(chassis.corners)){
    const lift=id.startsWith('f')?front:rear, prefix='susp_'+id+'_';
    const delta=vec(r.rod[1]).sub(vec(r.rod[0]));
    delta.multiplyScalar(lift/delta.z);
    for(const key of r.rigid)near(driveMesh(key).position,delta);
    near(driveMesh(prefix+'mount').position,vec([0,0,0]));
    function endpoints(key,[a,b],factor=1){
      const matrix=driveMesh(key).matrix;
      near(vec(a).applyMatrix4(matrix),vec(a));
      near(vec(b).applyMatrix4(matrix),vec(b).addScaledVector(delta,factor));
    }
    endpoints(prefix+'rod',[r.rod[1],r.rod[0]]);
    endpoints(prefix+'spring',[r.spring[1],r.spring[0]],r.leverage);
    for(const [key,span] of Object.entries(r.links))endpoints(key,span);
  }
}
const limit=chassis.limit;
for(const [f,r] of [[0,0],[limit,-limit],[-limit,limit],[0,limit]]){
  $('frontTravel').value=f;
  $('rearTravel').value=r;
  check(f,r);check(f,r);
}
bumpTest.checked=true;bumpTest.onchange();
check(0,-limit);check(limit,0,1000);check(limit,0);
$('levelCar').onclick();
assert.ok(!bumpTest.checked&&!$('frontTravel').disabled&&!$('rearTravel').disabled);
check(0,0);
"""
    subprocess.run(['node','-'], input=js, text=True, check=True)
