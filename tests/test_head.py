import unittest
from models.build import block, cylinder_head, head_gasket, D, HEAD_Z, HM
from models.collision_audit import overlap

class TestHead(unittest.TestCase):
    def test_valid_solids(self):
        for q in (head_gasket(),cylinder_head()):
            self.assertTrue(q.val().isValid())
            self.assertEqual(len(q.solids().vals()),1)
    def test_interfaces(self):
        g=head_gasket(); h=cylinder_head(); b=block()
        self.assertAlmostEqual(g.val().BoundingBox().zmin,D,places=5)
        self.assertAlmostEqual(h.val().BoundingBox().zmin,HEAD_Z,places=5)
        for a,c in ((b,g),(g,h),(b,h)):
            self.assertLessEqual(overlap(a,c),0.001)
