import math
import unittest
from models.build import S, R, P, MAIN_XS, XS, crank, crank_web, cyl

class TestCrankshaft(unittest.TestCase):
    def test_connected_shaft(self):
        q=crank()
        self.assertTrue(q.val().isValid())
        self.assertEqual(len(q.solids().vals()),1)

    def test_web_envelope(self):
        c=S['crank_model']
        self.assertLess(max(math.hypot(y,z) for y,z in c['web_profile']),
                        S['cast_block_model']['skirt_inner_width']/2)
        self.assertGreater(P/2-c['web_offset']-c['web_width']/2,
                           S['main_support_model']['cap_width']/2)
        self.assertGreaterEqual(c['web_offset']-c['web_width']/2,c['pin_width']/2)
        for sign in (-1,1):
            self.assertTrue(crank_web(sign).val().isValid())

    def test_journal_cores(self):
        q=crank()
        for x in MAIN_XS:
            probe=cyl(S['main_journal_diameter']/2-.1,10,(x,0,0),'x')
            self.assertAlmostEqual(q.intersect(probe).val().Volume(),probe.val().Volume(),places=4)
        for i,x in enumerate(XS):
            z=R if i in (0,3) else -R
            probe=cyl(S['rod_journal_diameter']/2-5,10,(x,0,z),'x')
            self.assertAlmostEqual(q.intersect(probe).val().Volume(),probe.val().Volume(),places=4)
