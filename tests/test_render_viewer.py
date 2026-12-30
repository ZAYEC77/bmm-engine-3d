import json
import unittest
from scripts.render_viewer import render

class TestRenderViewer(unittest.TestCase):
    def test_part_tree_translations_cover_current_catalog(self):
        from pathlib import Path
        root = Path(__file__).resolve().parents[1]
        source = (root / 'viewer/template.html').read_text(encoding='utf-8')
        catalog = json.loads((root / 'specs/bmm-parts.json').read_text(encoding='utf-8'))
        titles, _ = json.JSONDecoder().raw_decode(source.split('const titles=', 1)[1])
        self.assertEqual(set(titles), {p['id'] for p in catalog['nodes'] + catalog['parts']})
        self.assertTrue(all(title.strip() for title in titles.values()))

    def test_viewer_instance_state_preserves_hidden_parts_under_isolation(self):
        import shutil
        import subprocess
        from pathlib import Path
        node = shutil.which('node')
        if not node:
            self.skipTest('Node.js required')
        source = (Path(__file__).resolve().parents[1] / 'viewer/template.html').read_text()
        helper = source.split('// BEGIN instance state')[1].split('// END instance state')[0]
        checks = """
const assert=require('node:assert/strict');
const pickableMeshes=[{visible:false,material:{opacity:.37}},{visible:true,material:{opacity:1}}];
const catalogMeshes=new Map([['piston',pickableMeshes]]);
const isolatedCatalogMeshes=new Set([pickableMeshes[0]]);
function setAlpha(mesh,percent){mesh.material.opacity=1-percent/100}
function updateActions(){}
""" + helper + """
const baseline=partState();
assert.deepEqual(baseline,{'piston:0':[false,63],'piston:1':[true,0]});
const preset=partState(true);
assert.deepEqual(preset,{'piston:0':[true,63],'piston:1':[false,0]});
assert.deepEqual(partState(),baseline);
applyParts(preset);
assert.deepEqual(partState(),preset);
applyParts({'piston:0':[false,100],'piston:1':['yes',12]});
assert.deepEqual(partState(),preset);
applyParts(baseline);
assert.deepEqual(partState(),baseline);
"""
        subprocess.run([node, '-e', checks], check=True)

    def test_viewer_embeds_three_without_network(self):
        from pathlib import Path
        root = Path(__file__).resolve().parents[1]
        template = (root / 'viewer/template.html').read_text(encoding='utf-8')
        catalog = (root / 'specs/bmm-parts.json').read_text(encoding='utf-8')
        html = render(template, '{"meshes":{"test":{}}}', catalog)
        self.assertIn('id="sceneLoading" role="status"', html)
        self.assertNotIn('data:image/jpeg;base64,', html)
        self.assertNotIn('__PREVIEW__', html)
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
const mesh=key=>({userData:{catalogKey:key},material:{transparent:false,opacity:1}});
const keys=[...new Set(parts.flatMap(p=>p.mesh_keys))];
const map=new Map(keys.map(key=>[key,[mesh(key),mesh(key)]]));
const {meshSets,partsByMesh,missing,unmapped}=catalogMeshIndex(parts,map);
assert.equal(meshSets.size,520);
assert.equal(partsByMesh.size,1420);
assert.deepEqual(missing,[]);assert.deepEqual(unmapped,[]);
for(const p of parts){
 const expected=new Set(p.mesh_keys.flatMap(k=>map.get(k)));
 assert.deepEqual(meshSets.get(p.id),expected);
 for(const m of expected)assert.ok(partsByMesh.get(m).includes(p));
}
for(const [key,items] of map)for(const m of items)
 assert.deepEqual(partsByMesh.get(m),parts.filter(p=>p.mesh_keys.includes(key)));
for(const [key,id] of [['piston','block.006'],['piston_34','block.034'],
 ['valve','head.009'],['exhaust_valve','head.010'],['egr_motor_housing','air_exhaust.034'],
 ['egr_position_sensor','air_exhaust.024'],['egr_gear_case','air_exhaust.022']])
 assert.deepEqual(partsByMesh.get(map.get(key)[0]).map(p=>p.id),[id]);
const casting=map.get('exhaust_manifold_turbine_housing')[0];
assert.deepEqual(partsByMesh.get(casting).map(p=>p.id),['air_exhaust.001','air_exhaust.002']);
const orphan=mesh('orphan');
const broken=new Map(map);broken.delete('egr_motor_housing');broken.set('orphan',[orphan]);
const bad=catalogMeshIndex(parts,broken);
assert.deepEqual(bad.missing,[{part:'air_exhaust.034',key:'egr_motor_housing'}]);
assert.deepEqual(bad.unmapped,['orphan']);
assert.equal(bad.meshSets.get('air_exhaust.034').size,0);
const shell=map.get('block')[0];shell.material.transparent=true;shell.material.opacity=.12;
const hit=m=>({object:m});
assert.equal(catalogHit([hit(orphan),hit(shell),hit(casting)],partsByMesh).object,casting);
assert.equal(catalogHit([hit(orphan),hit(shell)],partsByMesh).object,shell);
assert.equal(catalogHit([hit(orphan)],partsByMesh),undefined);
const sample={instances:{left:['piston',[],0],right:['piston',[],0]},
 optional_keys:['aux'],detail_poses:[['aux','aux_1',[]],['piston','left',[]]]};
const installed=new Map([['piston',map.get('piston')],['aux',[mesh('aux')]]]);
assert.deepEqual(catalogSceneCountIssues(sample,installed),[]);
installed.get('piston').pop();installed.set('extra',[orphan]);
assert.deepEqual(catalogSceneCountIssues(sample,installed),[
 {key:'piston',expected:2,actual:1},{key:'extra',expected:0,actual:1}]);
const ring1=mesh('piston_ring_1'),ring2=mesh('piston_ring_2'),ring3=mesh('piston_ring_2');
for(const m of [ring1,ring2,ring3])m.userData.cylinder=2;
const items=[ring1,ring2,ring3];
const labels=catalogInstanceLabels({mesh_keys:['piston_ring_1','piston_ring_2']},items);
assert.equal(new Set(labels).size,3);
assert.ok(labels.every(label=>label.startsWith('Циліндр 2')));
assert.ok(labels[0].includes('piston ring 1'));
assert.ok(labels[1].includes('piston ring 2'));
assert.ok(selectionStaysIsolated(new Set([ring1]),new Set(items)));
assert.ok(!selectionStaysIsolated(new Set(items),new Set([ring1])));
assert.ok(!selectionStaysIsolated(new Set(),new Set(items)));
assert.ok(!selectionStaysIsolated(new Set(items),null));
"""
        subprocess.run([node, "-"], input=helper + "\nconst parts=" + json.dumps(parts) + ";\n" + checks, text=True, check=True)

    def test_shared_geometry_menu_never_selects_arbitrary_catalog_position(self):
        import shutil
        import subprocess
        from pathlib import Path
        node = shutil.which("node")
        if not node:
            self.skipTest("Node.js required")
        source = (Path(__file__).resolve().parents[1] / "viewer/template.html").read_text()
        helper = source.split("function showMenu(", 1)[1].split("window.addEventListener('blur'", 1)[0]
        checks = """
const assert=require('node:assert/strict');
const mesh={},parts=[{id:'one'},{id:'two'}];
const isolatedCatalogMeshes=new Set([mesh]);
const menu={replaceChildren(){this.items=[]},style:{},offsetWidth:100,offsetHeight:100};
const innerWidth=500,innerHeight=500;
let selected,opened;
function selectCatalogPart(...args){selected=args}
function appendText(parent,tag,text){parent.items.push({tag,text})}
function action(parent,text,fn){parent.items.push({text,fn})}
function titleOf(p){return p.id}
function focusSelection(){}
function isolateSelection(){}
function toggleMeshes(){}
function setCatalogDrawer(){}
function revealCatalogPart(...args){opened=args}
""" + "function showMenu(" + helper + """
showMenu(10,20,parts,mesh);
assert.deepEqual(selected,[null,null,true]);
assert.equal(menu.items[0].text,'Спільна геометрія');
assert.deepEqual(menu.items.slice(1).map(x=>x.text),['one','two']);
menu.items[2].fn();assert.deepEqual(opened,[parts[1],mesh]);
showMenu(10,20,[parts[0]],mesh);
assert.deepEqual(selected,[parts[0],mesh,true]);
assert.ok(menu.items.some(x=>x.text==='Фокус · F'));
"""
        subprocess.run([node, "-"], input=checks, text=True, check=True)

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

    def test_egr_views_use_installed_parts_and_keep_isolation_on_pick(self):
        import shutil
        import subprocess
        from pathlib import Path
        node = shutil.which("node")
        if not node:
            self.skipTest("Node.js required")
        root = Path(__file__).resolve().parents[1]
        source = (root / "viewer/template.html").read_text()
        helper = source.split("// BEGIN EGR view helper")[1].split("// END EGR view helper")[0].split("\n", 1)[1]
        parts = json.loads((root / "specs/bmm-parts.json").read_text())["parts"]
        checks = """
const assert=require('node:assert/strict');
const meshes=[...new Set(parts.flatMap(p=>p.mesh_keys))]
 .map(catalogKey=>({userData:{catalogKey}}));
const keys=mode=>[...egrViewMeshes(mode,meshes)].map(m=>m.userData.catalogKey).sort();
assert.deepEqual(keys('assembly'),['egr_valve_and_pipe','egr_gear_case','egr_motor_housing',
 'egr_position_sensor','egr_poppet','egr_gear_0','egr_gear_1','egr_gear_2','egr_gear_3'].sort());
assert.deepEqual(keys('drive'),keys('assembly').filter(k=>!['egr_valve_and_pipe','egr_gear_case'].includes(k)));
assert.equal(keys('unknown').length,0);
"""
        subprocess.run([node, "-"], input=helper+"\nconst parts="+json.dumps(parts)+";\n"+checks,
                       text=True, check=True)
        for mode in ("assembly", "drive"):
            self.assertEqual(source.count(f'data-egr-view="{mode}"'), 1)
        # Exercise the real selection entry point with a minimal stand-in for
        # the detail panel. Picking or dismissing inside the cutaway must not
        # restore the full scene; an ordinary catalog selection still can.
        selection = source.split("function selectCatalogPart(", 1)[1].split(" const close=", 1)[0]
        checks = """
const assert=require('node:assert/strict');
let restored=0,selectedCatalogPart=null,selection;
const meshSets=new Map();
const panel={replaceChildren(){},hidden:false,scrollTop:1};
function $(id){return id==='catalogTree'?{querySelectorAll:()=>[]}:panel}
function restoreCatalogIsolation(){restored++}
function clearCatalogHighlight(){}
""" + "function selectCatalogPart(" + selection + """
}
selectCatalogPart(null,null,true);
assert.equal(restored,0);
selectCatalogPart(null);
assert.equal(restored,1);
"""
        subprocess.run([node, "-"], input=checks, text=True, check=True)
        self.assertIn("Boolean(instance&&isolatedCatalogMeshes?.has(instance))", source)
        self.assertIn("Boolean(isolatedCatalogMeshes?.has(hit.object))", source)
        self.assertIn("Boolean(isolatedCatalogMeshes?.has(mesh))", source)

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
// First paint and an RAF timestamp older than startup must not rewind
// either the crank or particles (negative fractions break CurvePath).
assert.equal(frameDelta(null, null), 0);
assert.equal(frameDelta(400, null), 0);
assert.equal(frameDelta(400, 1125), 0);
assert.equal(frameDelta(416.5, 400), 16.5);
assert.equal(frameDelta(2500, 400), 100);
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
        self.assertIn("const dt=frameDelta(now,last)", source)
        self.assertIn("frame(null)", source)
        self.assertIn("ratio*driveAngle", source)
        self.assertIn("updateBelt(-driveAngle)", source)
        self.assertIn("a=cycleAngle(driveAngle)", source)

    def test_dynamic_spring_outward_normals(self):
        import shutil
        import subprocess
        from pathlib import Path
        node = shutil.which("node")
        if not node:
            self.skipTest("Node.js required")
        root = Path(__file__).resolve().parents[1]
        source = (root / "viewer/template.html").read_text()
        helper = source.split("// BEGIN spring geometry", 1)[1].split("// END spring geometry", 1)[0]
        vendor = (root / "viewer/vendor/three.min.js").read_text()
        spec = json.loads((root / "specs/bmm.json").read_text())["valvetrain_model"]
        checks = """
const assert=require('node:assert/strict');
const n=(springSegments+1)*springSides;
for(const inner of [false,true]){
 const m={geometry:springGeometry(),userData:{}},prefix=inner?'inner_spring_':'spring_',hand=inner?-1:1;
 const r=(vm[prefix+'outer_radius']+vm[prefix+'inner_radius'])/2,wire=(vm[prefix+'outer_radius']-vm[prefix+'inner_radius'])/2,turns=vm[prefix+'turns'],gap=vm.spring_end_clearance;
 for(const h of [vm.spring_height,vm.spring_height-vm.valve_lift,vm.spring_height]){
  updateSpring(m,h,inner);
  const p=m.geometry.attributes.position,normal=m.geometry.attributes.normal,rise=h-2*(wire+gap);
  assert.equal(p.count,n+2*springSides);
  for(let j=1;j<springSegments;j++){
   const t=turns*j/springSegments,phi=hand*2*Math.PI*t,[z,pitch]=springPitchLaw(t,rise,turns,wire);
   const center=[r*Math.cos(phi),r*Math.sin(phi),wire+gap+z];
   for(let k=0;k<springSides;k++){
    const i=j*springSides+k;
    assert.ok(p.getZ(i)>=gap-1e-5 && p.getZ(i)<=h-gap+1e-5);
    if(p.getZ(i)<=gap+1e-5||p.getZ(i)>=h-gap-1e-5)continue;
    const d=[p.getX(i)-center[0],p.getY(i)-center[1],p.getZ(i)-center[2]];
    assert.ok(Math.abs(Math.hypot(...d)-wire)<1e-5);
    assert.ok(d[0]*normal.getX(i)+d[1]*normal.getY(i)+d[2]*normal.getZ(i)>wire*.65);
    assert.ok(Math.abs(d[0]*(-hand*r*Math.sin(phi)*2*Math.PI)+d[1]*hand*r*Math.cos(phi)*2*Math.PI+d[2]*pitch)<.001);
   }
  }
 }
}
"""
        subprocess.run([node, "-"], input=vendor+"\nconst vm="+json.dumps(spec)+";\n"+helper+checks, text=True, check=True)

    def test_animated_timing_belt_keeps_roller_sleeves_static(self):
        import re
        import shutil
        import subprocess
        from pathlib import Path
        node = shutil.which("node")
        if not node:
            self.skipTest("Node.js required")
        source = (Path(__file__).resolve().parents[1] / "viewer/template.html").read_text()
        selection = re.search(r"const bp=data\.timing_path,beltMesh=[^;]+;", source)
        self.assertIsNotNone(selection)
        checks = """
const assert=require('node:assert/strict');
const data={timing_path:{}};
const belt={userData:{catalogKey:'timing_belt'},geometry:{}};
const sleeves=['timing_tensioner_inner_sleeve','timing_idler_inner_sleeve']
 .map(catalogKey=>({userData:{catalogKey},geometry:{}}));
const timingParts=[belt,...sleeves];
""" + selection.group(0) + """
assert.equal(beltMesh,belt);
timingParts.reverse();
""" + "{ " + selection.group(0) + " assert.equal(beltMesh,belt); }"
        subprocess.run([node, "-e", checks], check=True)

    def test_air_system_mesh_identity_and_independent_casing_modes(self):
        import shutil
        import subprocess
        from pathlib import Path
        node = shutil.which("node")
        if not node:
            self.skipTest("Node.js required")
        source = (Path(__file__).resolve().parents[1] / "viewer/template.html").read_text()
        helper = source.split("// BEGIN air casing helpers", 1)[1].split("// END air casing helpers", 1)[0]
        checks = """
const assert=require('node:assert/strict');
const mesh=key=>({userData:{catalogKey:key},material:{},visible:true});
const bolt=mesh('intake_mount_bolt_1'),poppet=mesh('egr_poppet'),flap=mesh('egr_bypass_flap');
const parts=[bolt,flap,poppet];
assert.equal(airPart(parts,'egr_poppet'),poppet);
parts.reverse();
assert.equal(airPart(parts,'egr_poppet'),poppet);
assert.equal(airPart(parts,'egr_bypass_flap'),flap);
assert.throws(()=>airPart(parts,'missing'),/Missing air-system mesh/);
const cooler=mesh('egr_cooler'),pipe=mesh('egr_feed_pipe');
applyCasingMode([cooler],true,'ghost',.44);
assert.equal(cooler.material.opacity,.44);
assert.equal(cooler.material.depthWrite,false);
assert.equal(pipe.visible,true);
applyCasingMode([pipe],true,'hide',.3);
assert.equal(pipe.visible,false);
assert.equal(cooler.visible,true);
applyCasingMode([cooler],true,'solid',.44);
assert.equal(cooler.material.opacity,1);
assert.equal(cooler.material.depthWrite,true);
applyCasingMode([cooler],false,'solid',1);
assert.equal(cooler.visible,false);
const edge={kind:'egr',source:'egr_tube_in_3',target:'egr_tube_out_3'};
assert.equal(egrDemoWeight(edge,0,0,3),0);
assert.equal(egrDemoWeight(edge,100,0,3),1);
assert.ok(egrDemoWeight(edge,100,20,3)<1);
assert.equal(egrDemoWeight({...edge,kind:'cold'},0,20,3),1);
assert.equal(egrDemoWeight({...edge,source:'egr_tube_in_0',target:'egr_tube_out_0'},100,20,3),1);
"""
        subprocess.run([node, "-e", helper + checks], check=True)
        self.assertIn("const egrPoppet=airPart(intakeInternals,'egr_poppet');", source)
        self.assertIn("const egrBypass=airPart(intakeInternals,'egr_bypass_flap');", source)
        for mode in ('turboMode','egrValveMode','egrCoolerMode'):
            for suffix in ('','Opacity','OpacityControl','OpacityValue'):
                self.assertEqual(source.count('id="'+mode+suffix+'"'),1)

    def test_all_standalone_catalog_illustrations(self):
        import shutil
        import subprocess
        from pathlib import Path
        if not shutil.which('node'):
            self.skipTest('Node.js required')
        root = Path(__file__).resolve().parents[1]
        subprocess.run(['node', '-e', """
const fs=require('node:fs'), vm=require('node:vm'), assert=require('node:assert/strict');
for(const file of ['viewer/vendor/three.min.js','viewer/catalog-parts.js'])
 vm.runInThisContext(fs.readFileSync(file,'utf8'));
const parts=JSON.parse(fs.readFileSync('specs/bmm-parts.json')).parts;
// Keep exercising the historical preview library after all catalog entries
// gain installed meshes, including the fan and the cooling hose illustrations.
const previews=new Set([...fs.readFileSync('viewer/catalog-parts.js','utf8')
 .matchAll(/case '([^']+)'/g)].map(m=>m[1]));
assert(previews.size>0);
for(const p of parts.filter(p=>!p.mesh_keys.length||previews.has(p.id))){
 const model=catalogIllustration(p.id);
 if(p.id==='cooling.008'){
  // Every collar must overlap the hose end after its local 90-degree rotation.
  const [hose,...collars]=model.children;
  const tube=new THREE.Box3().setFromObject(hose);
  assert.equal(collars.length,4);
  for(const collar of collars){
   const bounds=new THREE.Box3().setFromObject(collar);
   assert(tube.intersectsBox(bounds));
   const center=bounds.getCenter(new THREE.Vector3());
   assert(Math.abs(center.z-Math.sign(center.x))<1e-5);
  }
 }
 const b=new THREE.Box3().setFromObject(model);
 const r=b.getBoundingSphere(new THREE.Sphere()).radius;
 assert(Number.isFinite(r)&&r>0,p.id);
 for(const mesh of model.children){
  const g=mesh.geometry;
  assert(g.attributes.position.array.every(Number.isFinite),p.id);
  assert(g.attributes.normal.array.every(Number.isFinite),p.id);
  assert(g.index.array.every(i=>i<g.attributes.position.count),p.id);
 }
}
"""], cwd=root, check=True)
