"""Render the standalone viewer without importing CAD dependencies."""
from array import array
from base64 import b64encode
import gzip
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def pack_geometry(payload):
    """Keep WebGL float32 precision. Group like bytes to improve compression."""
    meshes = {}
    raw = bytearray()
    for key, mesh in payload['meshes'].items():
        # These two meshes are replaced by animated procedural surfaces at startup.
        if key in ('valve_spring', 'timing_belt'):
            continue
        positions = array('f', (v for point in mesh['vertices'] for v in point))
        indices = array('I')
        previous = 0
        for face in mesh['faces']:
            for index in face:
                if not 0 <= index < len(mesh['vertices']):
                    raise ValueError(f'Invalid vertex index for {key}')
                indices.append((index - previous) & 0xffffffff)
                previous = index
        meshes[key] = [len(positions), len(indices)]
        for values in (positions, indices):
            if values.itemsize != 4:
                raise ValueError('Viewer requires 32-bit arrays')
            if sys.byteorder != 'little':
                values.byteswap()
            buf = values.tobytes()
            for offset in range(4):
                raw.extend(buf[offset::4])
    encoded = b64encode(gzip.compress(raw, compresslevel=6, mtime=0)).decode('ascii')
    return dict(payload, meshes=meshes, buffers=encoded)


def render(template: str, geometry: str, catalog: str | None = None) -> str:
    if template.count("__GEOMETRY__") != 1:
        raise ValueError("Expected exactly one geometry placeholder")
    payload = json.loads(geometry)
    if not isinstance(payload, dict) or not payload.get("meshes"):
        raise ValueError("Missing geometry meshes")
    if 'id="geometry"' in template and all('vertices' in m and 'faces' in m for m in payload['meshes'].values()):
        geometry = json.dumps(pack_geometry(payload), separators=(',', ':'))
    if '__PREVIEW__' in template:
        preview = (ROOT / 'viewer/preview.jpg.b64').read_text().strip()
        template = template.replace('__PREVIEW__', preview, 1)
    if '__CATALOG_ILLUSTRATIONS__' in template:
        illustrations = (ROOT / 'viewer/catalog-parts.js').read_text(encoding='utf-8')
        if '</script' in illustrations.lower():
            raise ValueError('Unsafe script terminator in catalog illustrations')
        template = template.replace('__CATALOG_ILLUSTRATIONS__', illustrations, 1)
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
