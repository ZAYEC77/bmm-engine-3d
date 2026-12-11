import pathlib
import shutil
import subprocess
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]

class ChamberOverlayTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "Node.js required for viewer JS test")
    def test_inventory_and_bounds(self):
        source = (ROOT / "viewer/template.html").read_text()
        helper = source.split("// BEGIN chamber overlay helpers", 1)[1].split("\n", 1)[1].split("// END chamber overlay helpers", 1)[0]
        checks = """
const assert=require('node:assert/strict');
const samples=(phase,crown=140,opening=0)=>Array.from({length:64},(_,j)=>chamberSample(phase,crown,240,81,16,17.5,opening,j,64)).filter(p=>p.visible);
assert.equal(samples(360).length,0);
assert.equal(samples(450).length,32);
assert.equal(samples(540).length,64);
assert.equal(samples(690).length,64);
assert.equal(samples(0).length,64);
assert.equal(samples(270).length,32);
assert.equal(samples(450).some(p=>p.burned),false);
assert.equal(samples(90).every(p=>p.burned),true);
for(const crown of [140,200,238.5])for(const opening of [0,7]){
 for(const p of samples(690,crown,opening)){
  assert.ok(Number.isFinite(p.z));
  assert.ok(p.z<=240-1.5-opening+1e-9);
  assert.ok(p.z>=crown-17.5+5-1e-9);
  if(p.z<crown)assert.ok(Math.hypot(p.x,p.y)<=10);
  else assert.ok(Math.hypot(p.x,p.y)<=39);
 }
}
assert.deepEqual(samples(690),samples(690));
"""
        subprocess.run(["node", "-e", helper + checks], check=True)

if __name__ == "__main__":
    unittest.main()
