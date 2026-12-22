import json
import math
import unittest

from models import build
from models.datums import project
from scripts.bmm_datums import ROOT, compare


class TestBmmDatums(unittest.TestCase):
    def test_reference_stack(self):
        self.assertEqual(build.XS, [-132, -44, 44, 132])
        self.assertEqual(build.R, 47.75)
        self.assertEqual(build.S['bore'], 81)
        self.assertAlmostEqual(build.D, 237.55)
        self.assertAlmostEqual(build.HEAD_Z, 239.05)
        self.assertAlmostEqual(build.CAM_Z, 326.05)
        self.assertEqual(build.XS[1] + build.XS[2], 0)

    def test_view_handedness(self):
        for side, expected in [('radiator', (1, 3)), ('manifolds', (-1, 3)),
                               ('gearbox', (2, 3)), ('timing', (-2, 3)), ('top', (1, 2))]:
            self.assertEqual(project(side, (1, 2, 3)), expected)

    def test_independent_views(self):
        photos = json.loads((ROOT / 'bmm-photo-landmarks.json').read_text())
        r = compare(build.S, photos)
        self.assertAlmostEqual(r['timing']['apparent_deg'], 13.18, places=2)
        self.assertAlmostEqual(r['gearbox']['apparent_deg'], 14.20, places=2)
        self.assertAlmostEqual(r['timing']['span_proxy_mm'][1], 372.36, places=2)
        self.assertAlmostEqual(r["timing"]["damper_proxy_mm"], 333.68, places=2)
        for cylinder, (dx, dz) in r['rear_upper_minus_lower_in_steps'].items():
            self.assertEqual(math.copysign(1, dx), 1 if cylinder <= 2 else -1)
            self.assertTrue(.40 < abs(dx) < .50)
            self.assertTrue(.28 < dz < .35)
