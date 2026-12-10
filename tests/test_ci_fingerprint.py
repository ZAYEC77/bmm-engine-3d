import pathlib
import subprocess
import tempfile
import unittest
from scripts.ci_fingerprint import fingerprint

class TestFingerprint(unittest.TestCase):
    def test_inputs(self):
        with tempfile.TemporaryDirectory() as d:
            root=pathlib.Path(d)
            subprocess.run(['git','init','-q',d],check=True)
            (root/'model.py').write_text('one')
            (root/'README.md').write_text('readme')
            (root/'viewer').mkdir()
            (root/'viewer/template.html').write_text('old __GEOMETRY__')
            subprocess.run(['git','add','.'],cwd=d,check=True)
            original=fingerprint(root)
            (root/'README.md').write_text('changed')
            self.assertEqual(original,fingerprint(root))
            (root/'viewer/template.html').write_text('new __GEOMETRY__')
            self.assertEqual(original,fingerprint(root))
            (root/'model.py').write_text('two')
            self.assertNotEqual(original,fingerprint(root))
