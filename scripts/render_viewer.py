"""Render the standalone viewer without importing CAD dependencies."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def render(template: str, geometry: str, catalog: str | None = None) -> str:
    if template.count("__GEOMETRY__") != 1:
        raise ValueError("Expected exactly one geometry placeholder")
    payload = json.loads(geometry)
    if not isinstance(payload, dict) or not payload.get("meshes"):
        raise ValueError("Missing geometry meshes")
    # Prevent JSON string values from closing the script element.
    safe = geometry.replace("<", "\\u003c")
    html = template.replace("__GEOMETRY__", safe)
    count = template.count("__PARTS_CATALOG__")
    if count:
        if count != 1 or catalog is None:
            raise ValueError("Expected exactly one catalog placeholder and catalog data")
        parts = json.loads(catalog)
        if (not isinstance(parts, dict) or parts.get("schema_version") != 3
                or not isinstance(parts.get("parts"), list)
                or not isinstance(parts.get("nodes"), list)):
            raise ValueError("Invalid parts catalog schema")
        html = html.replace("__PARTS_CATALOG__", catalog.replace("<", "\\u003c"), 1)
    runtime_tag = '<script src="vendor/three.min.js"></script>'
    if runtime_tag in template:
        runtime = (ROOT / "viewer/vendor/three.min.js").read_text(encoding="utf-8")
        if "</script" in runtime.lower():
            raise ValueError("Unsafe script terminator in Three.js bundle")
        html = html.replace(runtime_tag, f"<script>{runtime}</script>", 1)
    return html

def render_viewer(root=ROOT):
    viewer = Path(root) / "viewer"
    html = render((viewer / "template.html").read_text(encoding="utf-8"),
                  (viewer / "geometry.json").read_text(encoding="utf-8"),
                  (Path(root) / "specs" / "bmm-parts.json").read_text(encoding="utf-8"))
    (viewer / "index.html").write_text(html, encoding="utf-8")

if __name__ == "__main__":
    render_viewer()
