"""S19-0301/0302. Check installed interfaces and both sides of each union."""
import cadquery as cq
import pytest

from models import build as m
from models.collision_audit import overlap


@pytest.fixture(scope='module')
def parts():
    details=m.cooling_details.shapes(m)
    p={name:details[key].translate(loc) for key,name,loc in m.cooling_details.poses(m,0)}
    p.update(m.heater_details.shapes(m))
    p.update({k:m.coolant_line(k) for k in m.coolant_paths()})
    p.update(valve_cover=m.valve_cover(),plate_cooler=m.plate_cooler(),
             egr_out=m.egr_coolant_hose(1),water_return=m.jacket_pipe(1))
    return p


@pytest.mark.parametrize('path',[
    'tank_vent upper_pipe coolant_tee radiator_upper',
    'upper_pipe pipe_clip_1 valve_cover pipe_clip_2 upper_pipe',
    'pipe_clip_1 pipe_clip_bolt_1',
    'pipe_clip_2 pipe_clip_bolt_2',
    'radiator_lower upper_pipe_seal g83 radiator_lower',
    'coolant_bypass oil_coolant_feed plate_cooler oil_coolant_return coolant_return_tee radiator_lower',
    'egr_out heater_takeoff heater_supply cabin_core heater_back heater_collar water_return',
])
def test_installed_seats(parts,path):
    keys=path.split()
    for a,b in zip(keys,keys[1:]):
        assert parts[a].val().distance(parts[b].val()) < 1e-6, (a,b)
        assert overlap(parts[a],parts[b]) <= .001, (a,b)


def test_cover_supports_and_clearances(parts):
    for i,x in enumerate(m.VENT_CLIPS,1):
        screw=parts[f'pipe_clip_bolt_{i}']
        assert overlap(screw,parts['valve_cover']) <= .001
        assert screw.val().isInside((x,-70,m.VENT_Z+12.5))
        assert not parts['valve_cover'].val().isInside((x,-70,m.VENT_Z+12.5))
        assert parts['valve_cover'].val().isInside((x,-65,m.VENT_Z+12.5))
    eye=m.accessory_details.lifting_eye(m,True)
    assert parts['tank_vent'].val().distance(eye.val()) > 2
    assert parts['tank_vent'].val().distance(m.guard_piece(2).val()) > 1
    assert parts['upper_pipe'].val().distance(m.fuel_line(True).val()) > 1


def test_vent_and_sender_depth(parts):
    # Probe the stepped hose through the distributor to the first bend.
    x,y,z=m.upper_pipe_path()[-1]
    probe=m.gallery_drill((x,y,m.WATER_Z),(x,y,z+4),2.95)
    for k in ('upper_pipe','coolant_tee','radiator_upper'):
        assert overlap(parts[k],probe) <= .001,k
    x,y,z=m.G83_SEAT
    tip=(x,y,z+4)
    assert parts['g83'].val().isInside(tip)
    assert not parts['radiator_lower'].val().isInside(tip)
    assert not parts['g83'].val().isInside((x,y,z))


def test_cooler_flow_through_host_walls(parts):
    for key,a,b in [('coolant_bypass',m.OIL_WATER_FEED,(16,-140,222)),
                    ('radiator_lower',m.OIL_WATER_RETURN,(-34,-211,-23)),
                    ('coolant_return_tee',m.OIL_WATER_RETURN,(-34,-211,-23)),
                    ('plate_cooler',(77,-170,-52),(123,-170,-52))]:
        assert overlap(parts[key],m.gallery_drill(a,b,5.95)) <= .001,key


def test_heater_bores_and_hot_side_clearance(parts):
    for name,pts in m.heater_details.heater_paths(m).items():
        q=parts[name]
        assert overlap(q,m.service_sweep(pts,5.95,16)) <= .001
        assert q.val().distance(m.dpf_body().val()) > 5
        assert q.val().distance(m.vacuum_hose('vac_bypass').val()) > 1
    core=parts['cabin_core']
    for pts in m.heater_details.matrix_necks(m):
        assert overlap(core,m.service_sweep(pts,5.95,11)) <= .001
    for z in (237,287):
        assert overlap(core,m.box(182,25,2.9,(0,487,z))) <= .001
    assert core.val().isInside((-91,487,257))
    assert not core.val().isInside((91,487,257))


@pytest.mark.parametrize('key',[
    'g83','upper_pipe','upper_pipe_seal','coolant_tee','coolant_return_tee',
    'pipe_clip_1','pipe_clip_bolt_1','heater_takeoff','heater_supply',
    'heater_back','cabin_core','oil_coolant_feed','oil_coolant_return',
])
def test_coolant_service_step(parts,key,tmp_path):
    q=parts[key]
    assert len(q.solids().vals())==1 and q.val().isValid()
    path=str(tmp_path/(key+'.step'))
    cq.exporters.export(q,path)
    other=cq.importers.importStep(path)
    assert len(other.solids().vals())==1 and other.val().isValid()
    assert other.val().Volume(tol=1e-9)==pytest.approx(q.val().Volume(tol=1e-9),rel=1e-6)


def test_g495_lead_clears_optional_heater_pipes(parts):
    # Keep the optional geometry in the check even on the manual car.
    path = m.exhaust_details.probe_paths(m)['lead_g495']
    lead = m.exhaust_details.probe_lead(m, path)
    for key in ('aux_supply', 'aux_return'):
        assert lead.val().distance(parts[key].val()) > 5
        assert overlap(lead, parts[key]) <= .001
