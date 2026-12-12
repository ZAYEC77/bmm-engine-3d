"""Local checks complement the full assembly sweep."""
import math
import cadquery as cq
import pytest
from models.build import L, PM, RM, S, piston, piston_pin, pin_clip, rod, rod_bush


def overlap(a, b):
    return sum(s.Volume() for s in a.intersect(b).solids().vals())


@pytest.mark.parametrize('side', [-1, 1])
def test_clip_seated_and_retains_pin(side):
    clip = pin_clip(side)
    pin = piston_pin()
    body = piston()
    assert overlap(body, clip) < 1e-5
    assert overlap(pin, clip) < 1e-5
    assert overlap(pin.translate((side, 0, 0)), clip) > 1
    assert overlap(body, clip.translate((side, 0, 0))) > 1
    assert abs(clip.val().Center().x) < PM['boss_outer_x']


def test_hollow_pin_and_small_end():
    pin = piston_pin()
    j = PM['pin_joint']
    area = math.pi*((S['pin_diameter']/2)**2-j['bore_radius']**2)
    assert pin.val().Volume() == pytest.approx(area*S['pin_length'])
    bush = rod_bush()
    assert bush.val().BoundingBox().xlen == pytest.approx(RM['small_end_width'])
    assert overlap(rod(), bush) < 1e-5
    assert overlap(bush, pin.translate((0, 0, L))) < 1e-5
    assert overlap(bush, pin.translate((0, 2*j['bush_radial_clearance'], L))) > 0


@pytest.mark.parametrize('make', [piston, piston_pin, rod, rod_bush,
                                   lambda: pin_clip(-1), lambda: pin_clip(1)])
def test_pin_joint_step_roundtrip(make, tmp_path):
    part = make()
    path = str(tmp_path / 'part.step')
    cq.exporters.export(part, path)
    restored = cq.importers.importStep(path)
    for shape in (part, restored):
        assert len(shape.solids().vals()) == 1
        assert shape.val().isValid()
    assert restored.val().Volume() == pytest.approx(part.val().Volume(), rel=1e-6)
