"""Regression checks for the BMM turbo fittings, DPF and intake support."""

import pytest

from models import build as m
from models import exhaust_details as details
from models.collision_audit import overlap, placed


@pytest.fixture(scope='module')
def installed():
    templates = details.shapes(m)
    poses = list(details.poses(m, 0))
    assert {key for key, _, _ in poses} == set(templates)
    assert len({name for _, name, _ in poses}) == len(poses)
    for key, part in templates.items():
        assert part.val().isValid() and len(part.solids().vals()) == 1, key
    return {name: placed(templates[key], xyz) for key, name, xyz in poses}


def fitted(a, b):
    assert overlap(a, b) <= .001
    assert a.val().distance(b.val()) == pytest.approx(0, abs=1e-5)


def test_g450_independent_high_and_low_lines(installed):
    high = installed['dpf_high_line']
    low = installed['dpf_low_line']
    body = installed['dp_sender_g450']
    dpf = m.dpf_body()
    assert high.val().distance(low.val()) > 4
    for pipe, (z, x) in zip((high, low), details.TAPS):
        fitted(pipe, dpf)
        fitted(pipe, body)
        for node, axis in (((-174, details.SENSOR_Y, z), 'x'),
                           ((x, details.SENSOR_Y, details.SENSOR_BASE), 'z')):
            bore = m.cyl(1.9, 4, node, axis)
            for part in (pipe, dpf, body):
                assert overlap(part, bore) <= .001


def test_probe_and_bung_interfaces(installed):
    dpf = m.dpf_body()
    fitted(installed['lambda_g39'], installed['probe_heater_z19'])
    for key in ('lambda_g39', 'egt_g448', 'turbo_outlet_seal', 'turbo_outlet_clamp'):
        fitted(installed[key], dpf)
    fitted(installed['egt_g495'], m.exhaust_front())


def test_manifold_fixings_and_collector_probe(installed):
    casting = m.exhaust_manifold_turbine_housing()
    for i, x in enumerate(m.exhaust_stud_xs(), 1):
        stud, nut = installed[f'exhaust_stud_{i}'], installed[f'exhaust_nut_{i}']
        fitted(stud, nut)
        assert overlap(stud, casting) <= .001
        assert overlap(nut, casting) <= .001
        assert stud.val().Center().x == pytest.approx(x)
    assert overlap(installed['egt_g235'], casting) <= .001
    assert overlap(installed['egt_g235'], m._rear_side(m.exhaust_gas_voids()[4])) > 0


def test_turbo_journals_and_return_joint(installed):
    rotor = m.turbo_world(m.turbo_swept_envelope())
    housing = m.turbo_center_housing()
    for i in (1, 2):
        for key in ('turbo_journal', 'turbo_end_seal'):
            part = installed[f'{key}_{i}']
            fitted(part, housing)
            assert rotor.val().distance(part.val()) == pytest.approx(.2, abs=1e-5)
    fitted(installed['turbo_feed_washer'], housing)
    line = m.turbo_oil_line(False)
    for key in ('turbo_drain_seal', 'turbo_drain_union'):
        fitted(installed[key], line)


def test_folded_brace_interfaces(installed):
    fitted(installed['intake_flap_ring'], m.intake_flap_housing())
    fitted(installed['intake_brace'], installed['intake_saddle'])
    fitted(installed['intake_saddle'], m.air_filter_to_turbo_duct())
    assert overlap(installed['intake_brace'], m.intake_manifold()) <= .001
    assert overlap(installed['intake_saddle'], m.turbo_oil_line(True)) <= .001


def test_filter_chambers_and_alternate_wall_flow_cells(installed):
    body = m.dpf_body()
    core = installed['dpf_core']
    fitted(core, body)
    # Probe through both complete ferrules. The previous blind drills passed
    # a gauge at the outer face while the inside remained solid.
    for (z, _), station in zip(details.TAPS, m.DPF_TAP_Z, strict=True):
        assert station == z
        gauge = m.q_axial(-175, -94, 1.9, details.SENSOR_Y, z)
        for part in (body, core):
            assert overlap(part, gauge) <= .001
    for z0, z1, radius in [(3, 43, 22.8), (121, 158, 19.8)]:
        bore = m.cyl(radius, z1-z0, (-94, details.SENSOR_Y, (z1+z0)/2))
        assert overlap(body, bore) <= .001
    lo, hi = m.DPF_CORE_Z
    for i, closed in enumerate([hi-1, lo+1]):
        x = -94 + 10*i
        assert overlap(core, m.cyl(2, 1, (x, details.SENSOR_Y, closed))) > 12
        assert overlap(core, m.cyl(2, 1, (x, details.SENSOR_Y, lo+hi-closed))) <= .001


def test_pressure_stay_and_centre_pipe_socket(installed):
    stay = installed['pressure_stay']
    for other in (installed['dpf_high_line'], installed['dpf_low_line'], m.dpf_body()):
        fitted(stay, other)
    clamp = installed['front_double_clamp']
    fitted(clamp, m.exhaust_front())
    assert overlap(clamp, m.cyl(25.9, 73, m.DPF_EXIT[-1], 'y')) <= .001


def test_sensor_leads_connect_distinct_partition_sockets(installed):
    rail = m.vehicle_details.electrics(m)['bulkhead_plugs']
    leads = []
    for lead, probe in [('lead_g39', 'lambda_g39'), ('lead_g448', 'egt_g448'),
                        ('lead_g495', 'egt_g495')]:
        wire = installed[lead]
        fitted(wire, installed[probe])
        fitted(wire, rail)
        for other in leads:
            assert overlap(wire, other) <= .001
        leads.append(wire)
    # The former bend of G495 clipped the first crest of the flex link.
    assert installed['lead_g495'].val().distance(m.exhaust_front().val()) > 1
    # Check both auxiliary lines, including the detached option in the audit.
    heater = m.heater_details.shapes(m)
    for key in ('aux_supply', 'aux_return'):
        assert installed['lead_g495'].val().distance(heater[key].val()) > 3
