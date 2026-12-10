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


    def test_catalog_embed(self):
        payload = {"schema_version": 3, "nodes": [], "parts": [
            {"name": "</script>"}]}
        template = ('<script type="application/json">__GEOMETRY__</script>'
                    '<script type="application/json">__PARTS_CATALOG__</script>')
        html = render(template, '{"meshes":{"test":{}}}', json.dumps(payload))
        self.assertEqual(html.count("</script>"), 2)
        self.assertEqual(json.loads(html.split('<script type="application/json">')[2]
                                    .split("</script>")[0]), payload)

    def test_catalog_invalid(self):
        geometry = '{"meshes":{"test":{}}}'
        for payload in (None, '{}', '{"schema_version":2,"nodes":[],"parts":[]}'):
            with self.assertRaises(ValueError):
                render("__GEOMETRY____PARTS_CATALOG__", geometry, payload)

    def test_catalog_template_contract(self):
        from pathlib import Path
        root = Path(__file__).resolve().parents[1]
        catalog = (root / "specs/bmm-parts.json").read_text(encoding="utf-8")
        template = (root / "viewer/template.html").read_text(encoding="utf-8")
        html = render(template, '{"meshes":{"test":{}}}', catalog)
        embedded = html.split('<script id="partsCatalog" type="application/json">')[1]
        self.assertEqual(json.loads(embedded.split("</script>")[0]), json.loads(catalog))
        for marker in ('id="catalogDrawer"', 'id="catalogSearch"', 'id="catalogFilter"'):
            self.assertEqual(html.count(marker), 1)
