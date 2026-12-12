import json
import unittest
from scripts.render_viewer import render

class TestRenderViewer(unittest.TestCase):
    def test_viewer_embeds_three_without_network(self):
        from pathlib import Path
        root = Path(__file__).resolve().parents[1]
        template = (root / 'viewer/template.html').read_text(encoding='utf-8')
        catalog = (root / 'specs/bmm-parts.json').read_text(encoding='utf-8')
        html = render(template, '{"meshes":{"test":{}}}', catalog)
        self.assertIn('data:image/jpeg;base64,/9j/', html)
        self.assertNotIn("cdn.jsdelivr.net", html)
        self.assertNotIn('<script src=', html)
        self.assertLess(html.index('var THREE='), html.index('const {OrbitControls}=THREE'))
        self.assertIn('Не вдалося запустити WebGL 2', html)

    def test_browser_mesh_decoder(self):
        import shutil
        import subprocess
        from pathlib import Path
        from scripts.render_viewer import pack_geometry
        node = shutil.which('node')
        if not node:
            self.skipTest('Node.js required')
        source = (Path(__file__).resolve().parents[1] / 'viewer/template.html').read_text()
        decoder = source.split('// BEGIN mesh decoder')[1].split('// END mesh decoder')[0]
        mesh = {'vertices': [[0, 1, -2], [3.14, 4, 5], [6, 7, 8]], 'faces': [[2, 0, 1]]}
        payload = pack_geometry({'meshes': {'one': mesh, 'two': mesh}})
        checks = """
const assert = require('node:assert/strict');
decodeMeshes(payload).then(result => {
 for(const name of ['one', 'two']){
  assert.deepEqual(result[name].vertices, new Float32Array([0,1,-2,3.14,4,5,6,7,8]));
  assert.deepEqual(result[name].indices, new Uint32Array([2,0,1]));
 }
}).catch(e => {console.error(e);process.exitCode=1});
"""
        subprocess.run([node, '-e', 'const payload='+json.dumps(payload)+';'+decoder+checks], check=True)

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


    def test_catalog_instance_matching(self):
        import shutil
        import subprocess
        from pathlib import Path
        node = shutil.which("node")
        if not node:
            self.skipTest("Node.js required")
        root = Path(__file__).resolve().parents[1]
        source = (root / "viewer/template.html").read_text(encoding="utf-8")
        helper = source.split("// BEGIN catalog instance helpers", 1)[1].split("\n", 1)[1].split("// END catalog instance helpers", 1)[0]
        parts = json.loads((root / "specs/bmm-parts.json").read_text())["parts"]
        checks = """
const assert=require('node:assert/strict');
const byId=id=>parts.find(p=>p.id===id);
const pistons=Array.from({length:4},(_,i)=>({userData:{catalogKey:'piston',cylinder:i+1}}));
const valves=Array.from({length:8},(_,i)=>({userData:{catalogKey:'valve',cylinder:Math.floor(i/2)+1,valveType:i%2?'exhaust':'intake'}}));
const map=new Map([['piston',pistons],['valve',valves]]);
assert.deepEqual([...catalogInstancesForPart(byId('block.006'),map)],pistons.slice(0,2));
assert.deepEqual([...catalogInstancesForPart(byId('block.034'),map)],pistons.slice(2));
assert.deepEqual([...catalogInstancesForPart(byId('head.009'),map)],valves.filter(m=>m.userData.valveType==='intake'));
assert.deepEqual([...catalogInstancesForPart(byId('head.010'),map)],valves.filter(m=>m.userData.valveType==='exhaust'));
assert.equal(catalogPartMatchesMesh(byId('head.009'),pistons[0]),false);
const casting={userData:{catalogKey:'exhaust_manifold_turbine_housing'}};
assert.ok(catalogPartMatchesMesh(byId('air_exhaust.001'),casting));
assert.ok(catalogPartMatchesMesh(byId('air_exhaust.002'),casting));
"""
        subprocess.run([node, "-"], input=helper + "\nconst parts=" + json.dumps(parts) + ";\n" + checks, text=True, check=True)

    def test_viewer_module_syntax(self):
        import shutil
        import subprocess
        from pathlib import Path
        node = shutil.which("node")
        if not node:
            self.skipTest("Node.js required")
        root = Path(__file__).resolve().parents[1]
        source = (root / "viewer/template.html").read_text(encoding="utf-8")
        module = source.split('<script type="module">', 1)[1].split("</script>", 1)[0]
        subprocess.run([node, "--input-type=module", "--check"], input=module, text=True, check=True)


    def test_catalog_isolation_restores_visibility(self):
        import shutil
        import subprocess
        from pathlib import Path
        node = shutil.which("node")
        if not node:
            self.skipTest("Node.js required")
        source = (Path(__file__).resolve().parents[1] / "viewer/template.html").read_text()
        helper = source.split("// BEGIN catalog visibility helper", 1)[1].split("\n", 1)[1].split("// END catalog visibility helper", 1)[0]
        checks = """
const assert=require('node:assert/strict');
const a={visible:false},b={visible:true},c={visible:true},overlay={visible:true};
const meshes=[a,b,c],overlays=[overlay],selected=new Set([a,c]);
const state=()=>[a.visible,b.visible,c.visible,overlay.visible];
assert.equal(withCatalogIsolation(meshes,overlays,selected,()=>{
 assert.deepEqual(state(),[true,false,true,false]);return 7;
}),7);
assert.deepEqual(state(),[false,true,true,true]);
assert.throws(()=>withCatalogIsolation(meshes,overlays,selected,()=>{
 throw new Error('render failure');
}),/render failure/);
assert.deepEqual(state(),[false,true,true,true]);
withCatalogIsolation(meshes,overlays,null,()=>assert.deepEqual(state(),[false,true,true,true]));
b.visible=false;
withCatalogIsolation(meshes,overlays,selected,()=>assert.deepEqual(state(),[true,false,true,false]));
assert.deepEqual(state(),[false,false,true,true]);
"""
        subprocess.run([node, "-e", helper + checks], check=True)

    def test_viewer_uses_only_exported_three_symbols(self):
        import re
        from pathlib import Path
        root = Path(__file__).resolve().parents[1]
        source = (root / "viewer/template.html").read_text()
        entry = (root / "viewer/vendor/entry.js").read_text()
        exports = set()
        for names in re.findall(r"export\s*\{([^}]+)\}", entry):
            exports.update(name.strip().split(" as ")[-1] for name in names.split(","))
        used = set(re.findall(r"\bTHREE\.([A-Za-z_]\w*)", source))
        self.assertFalse(used - exports, sorted(used - exports))

    def test_drive_clock_continues_across_engine_cycles(self):
        import shutil
        import subprocess
        from pathlib import Path
        node = shutil.which("node")
        if not node:
            self.skipTest("Node.js required")
        source = (Path(__file__).resolve().parents[1] / "viewer/template.html").read_text()
        helper = source.split("// BEGIN drive clock", 1)[1].split("// END drive clock", 1)[0]
        checks = """
const assert=require('node:assert/strict');
for(const ratio of [1, .5, 2.35, -1.73]){
 const before=719.9,after=advanceDriveAngle(before, 10, 30);
 assert.ok(cycleAngle(after)<2);
 const angle=d=>ratio*d*Math.PI/180;
 assert.ok(Math.abs(angle(after)-angle(before)-ratio*1.8*Math.PI/180)<1e-10);
}
let drive=1439.9;
drive=advanceDriveAngle(drive,10,30);
assert.ok(drive>1440 && cycleAngle(drive)<2);
"""
        subprocess.run([node, "-e", helper + checks], check=True)
        self.assertIn("ratio*driveAngle", source)
        self.assertIn("updateBelt(driveAngle)", source)
        self.assertIn("a=cycleAngle(driveAngle)", source)
