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
