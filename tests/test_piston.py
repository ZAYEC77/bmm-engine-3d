import unittest
from models.build import S, PM, PISTON_R, piston, piston_ring

class TestPiston(unittest.TestCase):
    def test_piston_solid(self):
        p=piston()
        self.assertTrue(p.val().isValid())
        self.assertEqual(len(p.solids().vals()),1)
        self.assertAlmostEqual(p.val().BoundingBox().zlen,S['piston_height'],places=5)

    def test_rings_fit(self):
        p=piston()
        for i,g in enumerate(PM['grooves']):
            with self.subTest(ring=i+1):
                q=piston_ring(i)
                self.assertTrue(q.val().isValid())
                self.assertEqual(len(q.solids().vals()),1)
                self.assertGreater(q.val().Volume(),0)
                self.assertLess(sum(v.Volume() for v in p.intersect(q).solids().vals()),1e-5)
                self.assertLess(q.val().BoundingBox().xlen,S['bore'])
                self.assertLess(q.val().BoundingBox().ylen,S['bore'])
                self.assertAlmostEqual(q.val().BoundingBox().zlen,g['width']-PM['ring_axial_clearance'],places=5)


def test_crown_orientation_and_cooling(tmp_path):
    import cadquery as cq
    import pytest
    from models.collision_audit import moving_poses
    templates = {'piston': piston(), 'piston_34': piston(True)}
    poses = [(k, name) for k, name, *_ in moving_poses(templates, 90) if k in templates]
    assert poses == [('piston', 'piston_1'), ('piston', 'piston_2'),
                     ('piston_34', 'piston_3'), ('piston_34', 'piston_4')]
    for key, sign in [('piston', 1), ('piston_34', -1)]:
        body = templates[key]
        assert body.val().isValid() and len(body.solids().vals()) == 1
        inside = body.solids().val().isInside
        assert not inside((36*sign, 0, S['compression_height']-.5))
        assert inside((-36*sign, 0, S['compression_height']-.5))
        assert not inside((29, 0, 32))
        assert inside((29, 0, 37))
        for y in (-27.4, 27.4):
            assert not inside((9.5, y, 23))
        path = str(tmp_path / (key+'.step'))
        cq.exporters.export(body, path)
        restored = cq.importers.importStep(path)
        assert restored.val().isValid() and len(restored.solids().vals()) == 1
        assert restored.val().Volume() == pytest.approx(body.val().Volume(), rel=1e-6)
