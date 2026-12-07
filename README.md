# BMM engine 3D — MVP 0.1

Parametric educational reconstruction of the VW EA188 2.0 TDI PD BMM engine (Škoda Octavia II). Not OEM CAD or a manufacturing drawing.

## Build

Python 3.11 (or another version supported by CadQuery wheels).

```sh
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python models/build.py
python -m unittest discover -s tests -v
```

Open `viewer/index.html` in a WebGL browser after building. Three.js is loaded from jsDelivr. STEP is in mm, Z-up; GLB in metres, Y-up.

## Scope

Block, crankshaft, four pistons, rods and wrist pins. Exact slider-crank kinematics for selected dimensions. Unknown casting shapes, bearing details, piston pockets, clearances and counterweight geometry are schematic. No collision, stress or OEM tolerance validation. Not for machining or repair decisions.

## Roadmap

1. Verify cylinder spacing, deck height, crankshaft and block geometry against BMM measurements.
2. Reconstruct piston variants, rods, bearings and caps.
3. Add 8V SOHC head, PD injectors and timing belt.
4. Add lubrication, cooling, turbo, EGR and accessories.

Parameter provenance is in `specs/bmm.json`.
