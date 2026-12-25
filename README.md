# BMM engine 3D — v0.13.2-dev.2

Parametric educational reconstruction of the VW EA188 2.0 TDI PD BMM engine (Škoda Octavia II). Not OEM CAD or a manufacturing drawing.

[Interactive viewer](https://zayec77.github.io/bmm-engine-3d/) · [v0.13.1 validation report](docs/validation-v0.13.1.md) · [v0.13 validation report](docs/validation-v0.13.md) · [v0.12 validation report](docs/validation-v0.12.md) · [v0.11 validation report](docs/validation-v0.11.md) · [v0.10 validation report](docs/validation-v0.10.md) · [v0.9 validation report](docs/validation-v0.9.md) · [Collision report](https://zayec77.github.io/bmm-engine-3d/downloads/collisions.json)

[Методика моделювання механізмів](docs/modeling-methodology.md) · [Паспорт BMM і порядок перевірок](docs/bmm-modeling.md)

[Зчеплення, 02Q та повний привод Octavia II Combi 4×4](docs/octavia-4x4.md)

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

Open `viewer/index.html` in a WebGL browser after building. The HTML embeds Three.js r169 and OrbitControls and needs WebGL 2. No CDN is required. To refresh the checked-in runtime, copy `viewer/vendor/entry.js` into a clean temporary directory, install `three@0.169.0` and `esbuild@0.28.2` there, then run `npx esbuild entry.js --bundle --format=iife --global-name=THREE --minify --legal-comments=none --outfile=three.min.js`. Preserve the Three.js MIT license header when replacing `viewer/vendor/three.min.js`. STEP is in mm, Z-up; GLB in metres, Y-up. Assembly exchange files capture crank angle zero; viewer animates the 720-degree cycle.

## Scope

For current catalog and assembly counts, follow the [BMM inventory check](docs/bmm-modeling.md#inventory). The assembly includes the [cylinder head hardware](docs/cylinder-head.md), ten main cap bolts, eight connecting rod bolts, four hollow piston pins, eight retaining clips and four small-end bushes. Bolt profiles, pin bore, extended bosses, bush and clip dimensions are estimates. See [pin joint](docs/pin-joint.md).

The assembly includes the cranktrain, block, head and gasket, 12-lobe camshaft, eight valves with tappets and springs, four PD injector linkages and a common rocker axis. The [model parameters](specs/bmm.json) specify the timing pulleys and belt.

- The lubrication system includes the sump, seal, drain plug, pickup and strainer, schematic gear pump and chain drive, and cartridge filter assembly. Local oil galleries are voids in the block, gasket and head.
- The turbo and air system includes an integral exhaust manifold/turbine casting, CHRA, independently animated rotor, schematic VNT and actuator, intake/EGR, intercooler and ducts, turbo oil lines and support. The oil and gas overlays distinguish modeled passages from conceptual links. Both are qualitative.
- The accessories include the crank damper, alternator and AC compressor, common bracket, six-rib accessory belt and backside tensioner, air cleaner and MAF duct, cam-driven tandem pump, fuel filter housing and lines, valve cover, filler cap and crankcase breather.

The timing belt is animated in material coordinates. Accessory pulley rotation follows ideal signed pitch-radius ratios. The physical audit rebuilds the belt at 49 sampled crank angles including 720°. Continuous clearance, stress and OEM tolerances remain unverified. Do not use this model for machining or repair decisions.

## Roadmap

v0.13.1 refines the BMM layout, mounting interfaces, sump and turbo assembly. The proposed v0.14 exploded view awaits separate approval. See [AGENTS.md](AGENTS.md) for current priorities.

Parameter provenance is in `specs/bmm.json`.


### Viewer controls

- **Деталі** combines the assembly tree and catalog. Search by Ukrainian or English name, ID, OEM or supplier number. Select a group, part or individual instance to adjust transparency. Click the eye to switch visibility. Use **Опційне обладнання** for [detached studies](docs/layout-verification.md#catalog-assembly). Focus or isolate a hidden part to inspect it. The initial view hides the underbody fuel runs and cabin equipment.
- Click the model to locate a part or right-click for actions. With a selection, **F** focuses, **I** isolates and **H** toggles visibility. **Esc** closes the menu, exits isolation or clears the selection.
- **Симуляції → Трансмісія 4×4** opens the whole drive and five inspection views. Select R, N or 1–6, press the clutch pedal or disconnect Haldex. Read the two axle speeds and propshaft speed in rpm.
- **Симуляції** controls gas, oil and low-pressure fuel markers, turbo speed and EGR. Fuel markers illustrate feed and return between the filter and tandem pump. Flow markers are qualitative. Playback, crank angle and speed remain accessible below the model.
- **Вигляд** controls lighting, background and fullscreen. Named views store the camera, appearance and visible parts locally in the browser.
