import unittest
from models.build import block, XS, S, D, cyl

class TestBlock(unittest.TestCase):
    def test_connected_casting(self):
        b=block()
        self.assertTrue(b.val().isValid())
        self.assertEqual(len(b.solids().vals()),1)

    def test_bores_open(self):
        b=block()
        for x in XS:
            probe=cyl(S['bore']/2-.1,100,(x,0,D-55))
            overlap=b.intersect(probe)
            self.assertLess(sum(v.Volume() for v in overlap.solids().vals()),1e-5)
