import tempfile
import unittest
from pathlib import Path
from models.intersection_cache import IntersectionCache, shape_digest
from models.build import box

class TestIntersectionCache(unittest.TestCase):
    def test_shared_castings_survive_cold_and_warm_static_scans(self):
        from models.build import cyl
        from models.collision_audit import audit_instances, scan
        # The same live solids are returned by the LRU on both passes.
        # Include contact without interference and a real positive volume.
        shared = {'housing': cyl(12, 8, (0, 0, 0), 'x'),
                  'seat': cyl(12, 7, (7.5, 0, 0), 'x'),
                  'pin': box(2, 2, 2)}
        original = {k: shape_digest(q) for k, q in shared.items()}
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'static.sqlite'
            for run in range(2):
                parts = audit_instances(shared)
                for name, q in parts.items():
                    self.assertFalse(q.val().wrapped.IsPartner(shared[name].val().wrapped))
                ids = {k: shape_digest(q) for k, q in parts.items()}
                cache = IntersectionCache(path)
                try:
                    hits = scan(parts, {}, .001, static=True, persistent=cache, identities=ids)
                    self.assertEqual([pair for pair, _ in hits], [('housing', 'pin')])
                    self.assertAlmostEqual(hits[0][1], 8)
                    if run == 0:
                        misses = cache.misses
                        self.assertGreater(misses, 0)
                    else:
                        self.assertEqual((cache.hits, cache.misses), (misses, 0))
                finally:
                    cache.close()
                self.assertEqual(original, {k: shape_digest(q) for k, q in shared.items()})

    def test_persistence_and_invalidation(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'cache.sqlite'
            a=shape_digest(box(2,2,2))
            b=shape_digest(box(3,3,3))
            c=IntersectionCache(p)
            self.assertEqual(c.volume(a,b,[0,0],lambda:0.0),0)
            c.close()
            c=IntersectionCache(p)
            self.assertEqual(c.volume(a,b,[0,0],lambda:self.fail('cache miss')),0)
            self.assertEqual(c.volume(a,b,[0,1],lambda:1.0),1)
            self.assertEqual(c.volume(b,b,[0,0],lambda:2.0),2)
            self.assertEqual((c.hits,c.misses),(1,2))
            c.close()

    def test_real_intersection_and_changed_pose(self):
        from models.collision_audit import scan
        a=box(4,4,4)
        b=box(4,4,4)
        ids={'a':shape_digest(a),'b':shape_digest(b)}
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'cache.sqlite'
            for i in range(2):
                cache=IntersectionCache(p)
                for dx in (1,2):
                    movers={'b':b.translate((dx,0,0))}
                    poses={'b':((dx,0,0),0)}
                    expected=scan({'a':a},movers,.001)
                    self.assertGreater(expected[0][1],0)
                    self.assertEqual(expected,scan({'a':a},movers,.001,transforms=poses,
                                                  persistent=cache,identities=ids))
                self.assertEqual((cache.hits,cache.misses),(0,2) if i==0 else (2,0))
                cache.close()
