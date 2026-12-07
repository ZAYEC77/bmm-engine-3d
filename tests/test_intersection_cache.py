import tempfile
import unittest
from pathlib import Path
from models.intersection_cache import IntersectionCache, shape_digest
from models.build import box

class TestIntersectionCache(unittest.TestCase):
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
