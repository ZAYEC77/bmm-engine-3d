import json
import unittest
from scripts.render_viewer import render

class TestRenderViewer(unittest.TestCase):
    def test_embed(self):
        payload = {"meshes": {"test": {"label": "</script>"}}}
        result = render('<script type="application/json">__GEOMETRY__</script>', json.dumps(payload))
        self.assertEqual(result.count("</script>"), 1)
        self.assertEqual(json.loads(result.split(">", 1)[1].rsplit("<", 1)[0]), payload)

    def test_invalid_template(self):
        for template in ("", "__GEOMETRY____GEOMETRY__"):
            with self.assertRaises(ValueError):
                render(template, '{"meshes":{"test":{}}}')

    def test_missing_meshes(self):
        with self.assertRaises(ValueError):
            render("__GEOMETRY__", "{}")

    def test_invalid_json(self):
        with self.assertRaises(ValueError):
            render("__GEOMETRY__", "invalid")
