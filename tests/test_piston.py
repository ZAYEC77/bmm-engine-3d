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
