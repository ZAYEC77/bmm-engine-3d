"""Render the standalone viewer without importing CAD dependencies."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def render(template: str, geometry: str) -> str:
    if template.count("__GEOMETRY__") != 1:
        raise ValueError("Expected exactly one geometry placeholder")
    payload = json.loads(geometry)
    if not isinstance(payload, dict) or not payload.get("meshes"):
        raise ValueError("Missing geometry meshes")
    # Prevent JSON string values from closing the script element.
    safe = geometry.replace("<", "\\u003c")
    return template.replace("__GEOMETRY__", safe)

def render_viewer(root=ROOT):
    viewer = Path(root) / "viewer"
    html = render((viewer / "template.html").read_text(encoding="utf-8"),
                  (viewer / "geometry.json").read_text(encoding="utf-8"))
    (viewer / "index.html").write_text(html, encoding="utf-8")

if __name__ == "__main__":
    render_viewer()
