# BMM engine 3D — MVP 0.10

Parametric educational reconstruction of the VW EA188 2.0 TDI PD BMM engine (Škoda Octavia II). Not OEM CAD or a manufacturing drawing.

[Interactive viewer](https://zayec77.github.io/bmm-engine-3d/) · [v0.10 validation report](docs/validation-v0.10.md) · [v0.9 validation report](docs/validation-v0.9.md) · [Collision report](https://zayec77.github.io/bmm-engine-3d/downloads/collisions.json)

## Build

Python 3.11 (or another version supported by CadQuery wheels).

```sh
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt -r requirements-test.txt
python models/build.py
python -m pytest tests
python -m models.collision_audit --step 15 --workers 2 --strict
```

Open `viewer/index.html` in a WebGL browser after building. Three.js is loaded from jsDelivr. STEP is in mm, Z-up; GLB in metres, Y-up. Assembly exchange files capture crank angle zero; viewer animates the 720-degree cycle.

## Scope

103 components: cranktrain, block, head and gasket, 12-lobe camshaft, eight valves/tappets/helical springs, four PD injector linkages and common rocker axis; six timing-drive bodies (22T crank and pump, 44T cam, two smooth rollers and a single 104-tooth belt). The live viewer animates the belt in material coordinates. The physical audit rebuilds the belt at 49 sampled crank angles including 720°. Sampled geometric interference audit; not a continuous clearance, stress, manufacturing or OEM tolerance validation. Not for machining or repair decisions.

## Roadmap

Next: v0.11 lubrication (specification first, then staged implementation), then turbo/manifolds, accessories, exploded view and v1.0 assembly validation. See [AGENTS.md](AGENTS.md) for current priorities.

Parameter provenance is in `specs/bmm.json`.
