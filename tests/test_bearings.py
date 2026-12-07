import unittest
from models.build import MAIN_XS, P, M, SHELL_ID, HOUSING, SHELL_WIDTH, S, main_cap, main_shell, main_saddle

class TestMainBearings(unittest.TestCase):
    def test_layout(self):
        self.assertEqual(len(MAIN_XS), 5)
        self.assertEqual(MAIN_XS, [-2*P,-P,0,P,2*P])
        self.assertLess(SHELL_WIDTH, M['cap_width'])
        self.assertLess(M['cap_width']/2, P/2-22-10)

    def test_shell_clearance(self):
        self.assertAlmostEqual(SHELL_ID-S['main_journal_diameter'], M['diametral_clearance'])
        self.assertGreater(HOUSING, SHELL_ID)

    def test_solids(self):
        for part in (main_cap(), main_saddle(), main_shell(True), main_shell(False)):
            self.assertTrue(part.val().isValid())
            self.assertGreater(part.val().Volume(), 0)
        self.assertAlmostEqual(main_shell(True).val().Volume(), main_shell(False).val().Volume(), places=5)
