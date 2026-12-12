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

    def test_domain_invalidation(self):
        with tempfile.TemporaryDirectory() as d:
            root = pathlib.Path(d)
            subprocess.run(['git', 'init', '-q', d], check=True)
            cases = {
                'models/build.py': {'geometry','export','collision','frontend'},
                'models/geometry_cache.py': {'geometry','export','collision','frontend'},
                'specs/bmm.json': {'geometry','export','collision','frontend'},
                'models/collision_audit.py': {'collision'},
                'models/audit_schedule.py': {'collision'},
                'models/intersection_cache.py': {'collision'},
                'scripts/merge_collision_reports.py': {'collision'},
                'viewer/template.html': {'frontend'},
                'scripts/render_viewer.py': {'frontend'},
                'tests/test_block.py': set(),
                'scripts/verify_exports.py': set(),
                'docs/head.md': set(),
                '.github/workflows/build.yml': {'geometry','export','collision','frontend'},
                'requirements.txt': {'geometry','export','collision','frontend','environment'},
                'future_input.json': {'geometry','export','collision','frontend'},
            }
            domains = ('geometry','export','collision','frontend','environment')
            for name in cases:
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text('old')
            subprocess.run(['git','add','.'],cwd=d,check=True)
            from unittest.mock import patch
            with patch('scripts.ci_fingerprint.environment_values', return_value=('env',)):
                before = {domain:fingerprint(root,domain) for domain in domains}
                for name, expected in cases.items():
                    with self.subTest(name=name):
                        path = root / name
                        path.write_text('new')
                        changed = {domain for domain in domains
                                   if fingerprint(root,domain)!=before[domain]}
                        self.assertEqual(expected,changed)
                        path.write_text('old')
                (root/'models/build.py').unlink()
                with self.assertRaises(ValueError):
                    fingerprint(root,'collision')

    def test_environment_invalidation(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as d:
            subprocess.run(['git','init','-q',d],check=True)
            with patch('scripts.ci_fingerprint.environment_values',return_value=('old',)):
                before=fingerprint(d,'collision')
            with patch('scripts.ci_fingerprint.environment_values',return_value=('new',)):
                self.assertNotEqual(before,fingerprint(d,'collision'))
