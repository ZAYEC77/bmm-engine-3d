import unittest
from models.collision_audit import shard_angles
from scripts.merge_collision_reports import merge

def report(i):
    return dict(schema=1,step_deg=180,threshold_mm3=.001,equivalent_cycle_deg=720,
                components=3,shards=2,shard=i,sample_angles_deg=shard_angles(180,i,2),
                collision_pairs=[dict(parts=['a','b'],max_overlap_mm3=2,
                                      angle_deg=360 if i==0 else 180,samples=1)])

class TestShards(unittest.TestCase):
    def test_coverage(self):
        for step in (15,90,144):
            angles=[shard_angles(step,i,4) for i in range(4)]
            self.assertEqual(sorted(a for group in angles for a in group),list(range(0,720,step)))
    def test_merge(self):
        r=merge([report(1),report(0)])
        self.assertEqual(r['collision_pairs'][0]['samples'],2)
        self.assertEqual(r['collision_pairs'][0]['angle_deg'],180)
    def test_missing(self):
        with self.assertRaises(ValueError): merge([report(0)])
    def test_duplicate(self):
        with self.assertRaises(ValueError): merge([report(0),report(0)])
    def test_wrong_angle(self):
        r=report(1);r['sample_angles_deg']=[0,540]
        with self.assertRaises(ValueError): merge([report(0),r])
