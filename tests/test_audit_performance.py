import unittest
from models.collision_audit import scan, boxes_overlap
from models.build import box

class TestAuditPerformance(unittest.TestCase):
    def test_bounds(self):
        self.assertFalse(boxes_overlap(((0,1),(0,1),(0,1)),((1,2),(0,1),(0,1))))
        self.assertTrue(boxes_overlap(((0,2),(0,2),(0,2)),((1,3),(1,3),(1,3))))

    def test_pair_equivalence(self):
        fixed={'a':box(4,4,4),'b':box(4,4,4,(20,0,0))}
        moving={'c':box(4,4,4,(2,0,0)),'d':box(4,4,4,(3,0,0))}
        self.assertEqual(scan(fixed,moving,.001),scan(fixed,moving,.001,reference=True))
        self.assertEqual(scan(fixed,{},.001,static=True),scan(fixed,{},.001,reference=True,static=True))
        self.assertEqual(len(scan(fixed,moving,.001)),3)
