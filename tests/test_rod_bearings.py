import unittest
from models.build import RM, ROD_HOUSING, ROD_SHELL_ID, ROD_SHELL_WIDTH, S, rod, rod_cap, rod_shell

class TestRodBearings(unittest.TestCase):
    def test_dimensions(self):
        self.assertGreater(ROD_HOUSING, ROD_SHELL_ID)
        self.assertAlmostEqual(ROD_SHELL_ID-S['rod_journal_diameter'], RM['diametral_clearance'])
        self.assertLess(ROD_SHELL_WIDTH, RM['big_end_width'])
        self.assertLess(RM['big_end_width'], 24) # current crankpin span, schematic

    def test_shapes(self):
        parts=[rod(),rod_cap(),rod_shell(True),rod_shell(False)]
        for part in parts:
            self.assertTrue(part.val().isValid())
            self.assertEqual(len(part.solids().vals()),1)
            self.assertGreater(part.val().Volume(),0)
        for i,a in enumerate(parts):
            for b in parts[i+1:]:
                overlap=a.intersect(b)
                self.assertLess(sum(v.Volume() for v in overlap.solids().vals()),1e-5)
