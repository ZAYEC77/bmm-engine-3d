import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.ci_local_env import prepare


class TestLocalEnvironment(unittest.TestCase):
    def test_publish_and_reuse(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            cache = root / "cache"
            with patch("scripts.ci_local_env.environment_key", return_value="key"), \
                 patch("scripts.ci_local_env.verify") as verify, \
                 patch("scripts.ci_local_env.subprocess.run") as run:
                def create(command, **kwargs):
                    if "venv" in command:
                        Path(command[-1]).mkdir()
                run.side_effect = create
                env, status = prepare(root, cache)
                self.assertEqual(status, "miss")
                self.assertTrue((env / ".bmm-ready").exists())
                self.assertEqual(prepare(root, cache), (env, "hit"))
                self.assertEqual(run.call_count, 2)
                self.assertEqual(verify.call_count, 2)

    def test_failed_install_is_not_published(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with patch("scripts.ci_local_env.environment_key", return_value="key"), \
                 patch("scripts.ci_local_env.subprocess.run", side_effect=RuntimeError):
                with self.assertRaises(RuntimeError):
                    prepare(root, root / "cache")
                self.assertFalse((root / "cache/key/.bmm-ready").exists())
