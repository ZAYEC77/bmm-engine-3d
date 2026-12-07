import os
import tempfile
import unittest
from unittest.mock import patch
from models.build import piston, piston_ring
from models.geometry_cache import generator_inputs, digest

class TestGeometryCache(unittest.TestCase):
    def test_roundtrip(self):
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ,{'BMM_CAD_CACHE':d}):
            for fn,args in ((piston,()),(piston_ring,(0,))):
                a=fn(*args).val()
                b=fn(*args).val()
                self.assertTrue(b.isValid())
                self.assertAlmostEqual(a.Volume(),b.Volume(),places=5)
                self.assertLess(a.cut(b).Volume()+b.cut(a).Volume(),1e-4)
    def test_dependencies(self):
        fn=piston.__wrapped__
        before=digest(generator_inputs(fn))
        with patch.dict(fn.__globals__['PM'],{'ring_gap':999}):
            self.assertNotEqual(before,digest(generator_inputs(fn)))

    def test_cold_warm_placed_identity(self):
        from models.build import block, main_cap, main_shell, head_gasket, cylinder_head
        from models.collision_audit import placed
        from models.intersection_cache import shape_digest
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ,{'BMM_CAD_CACHE':d}):
            def identities():
                return [shape_digest(placed(fn(*args),loc)) for fn,args,loc in (
                    (block,(),(0,0,0)),
                    (head_gasket,(),(0,0,0)),
                    (cylinder_head,(),(0,0,0)),
                    (main_cap,(),(44,0,0)),
                    (main_shell,(True,),(44,0,0)),
                    (main_shell,(False,),(44,0,0)))]
            self.assertEqual(identities(),identities())
