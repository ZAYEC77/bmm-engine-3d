import tempfile
import unittest
from pathlib import Path
from models.intersection_cache import IntersectionCache, shape_digest
from models.build import box
import cadquery as cq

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

    def test_parallel_snapshot_preserves_order_and_exact_inputs(self):
        from models.collision_audit import save_prepared, load_prepared, snapshot_digests, scan, placed
        fixed={'z':box(4,4,4), 'a':box(4,4,4,(1,0,0))}
        templates={'m':box(2,2,2)}
        shaft=box(3,3,3,(10,0,0))
        expected=scan(fixed,{},.001,reference=True,static=True)
        with tempfile.TemporaryDirectory() as d:
            snapshot=save_prepared(fixed,templates,shaft,d)
            ids,template_ids,shaft_id=snapshot_digests(snapshot)
            self.assertEqual(ids,{k:shape_digest(q) for k,q in fixed.items()})
            self.assertEqual(template_ids,{'m':shape_digest(templates['m'])})
            self.assertEqual(shaft_id,shape_digest(shaft))
            first=load_prepared(snapshot)
            second=load_prepared(snapshot)
            for restored in (first,second):
                self.assertEqual(list(restored[0]),['z','a'])
                self.assertEqual(list(restored[1]),['m'])
                self.assertEqual(restored[2].val().Center().toTuple(),shaft.val().Center().toTuple())
                self.assertFalse(restored[0]['z'].val().wrapped.IsPartner(fixed['z'].val().wrapped))
            self.assertFalse(first[0]['z'].val().wrapped.IsPartner(second[0]['z'].val().wrapped))
            fingerprints=[]
            for restored in (first,second):
                parts=restored[0]
                ids,_,_=snapshot_digests(snapshot)
                fingerprints.append(ids)
                cache=IntersectionCache(Path(d)/'volumes.sqlite')
                try:
                    self.assertEqual(expected,scan(parts,{},.001,static=True,persistent=cache,identities=ids))
                    self.assertEqual((cache.hits,cache.misses),(0,1) if restored is first else (1,0))
                finally:
                    cache.close()
            self.assertEqual(*fingerprints)
            self.assertEqual(scan(fixed,{'m':placed(templates['m'],(1,0,0))},.001),
                             scan(second[0],{'m':placed(second[1]['m'],(1,0,0))},.001))
            multi=cq.Workplane('XY').newObject([fixed['z'].val(),fixed['a'].val()])
            with self.assertRaisesRegex(ValueError,'expected one BREP object'):
                save_prepared({'multi':multi},{},shaft,d)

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
