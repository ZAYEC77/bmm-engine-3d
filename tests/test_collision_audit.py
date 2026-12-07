import unittest
from models.build import box
from models.collision_audit import overlap, placed, audit

class TestCollisionAudit(unittest.TestCase):
    def test_overlap_volume(self):
        a=box(10,10,10)
        self.assertAlmostEqual(overlap(a,placed(a,(5,0,0))),500)
        self.assertEqual(overlap(a,placed(a,(10,0,0))),0)
        self.assertEqual(overlap(a,placed(a,(11,0,0))),0)

    def test_separated_solids(self):
        a=box(2,2,2)
        self.assertEqual(overlap(a,placed(a,(3,0,0))),0)

    def test_invalid_parameters(self):
        for step in (0,-1,7):
            with self.assertRaises(ValueError):
                audit(step)
        with self.assertRaises(ValueError):
            audit(30,-1)
