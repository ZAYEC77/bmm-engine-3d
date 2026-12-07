# v0.12 — Turbocharger and manifolds validation

## Verified functional baseline
- [6d1bb8024e4c00d237457b597f5de63f117a1fa6](https://github.com/ZAYEC77/bmm-engine-3d/commit/6d1bb8024e4c00d237457b597f5de63f117a1fa6)
- [CI #72, run 47869045734](https://github.com/ZAYEC77/bmm-engine-3d/actions/runs/47869045734): completed/success, independently checked via GitHub API.
- Tests: 256 passed in 227.57 s. Owner clean checkout with CadQuery 2.8.0: 256 passed, 199 subtests passed, 7:21.
- Build: Exported 139 components; STEP, GLB and HTML smoke checks passed.
- Collision shards 0–3, assemble and deploy: success. Assemble log: Validated 49 angles; 0 colliding pairs.
- Owner confirmed deployed [collisions.json](https://zayec77.github.io/bmm-engine-3d/downloads/collisions.json): 139 components, no_sampled_collisions, 49 positions 0..720 inclusive, step 15°, zero pairs. Threshold 0.001 mm³ unchanged, no exclusions.
- [Live viewer](https://zayec77.github.io/bmm-engine-3d/) externally confirmed CAD MVP 0.12-dev.5.

## Stage history
| Stage | Commit | CI | BOM | Result |
|---|---|---|---:|---|
| v0.11 release | 60846810 | #63 success | 119 | Baseline |
| v0.12 specification | e742f56f | #64 success | 119 | Sources and BOM |
| dev.1 | 7cfec591 | #65 success | 121 | Exhaust casting and gasket |
| dev.2 initial | 3553510e | #66 failure | 126 target | Mount, swept clearance, STEP volume failures |
| dev.2 fix | 57b57bf2 | #67 success | 126 | 184 tests, clean audit |
| dev.3 | 2d14073f | #68 success | 131 | 191 tests, clean audit |
| dev.4 | 66c820f0 | #69 canceled twice | 136 target | Build/shards passed; test timeout, no deploy |
| Timeout fix | 7c69149f | #70 | 136 target | 60 min tests timeout, two workers; final outcome not relied on |
| dev.4 performance fix | f5eafacc | #71 success | 136 | 249 tests, 204.36 s, clean audit and deploy |
| dev.5 | 6d1bb802 | #72 success | 139 | 256 tests, clean audit and deploy |

Earlier stage outcomes combine owner reports and previous API checks; final CI #72 independently checked. No failed/canceled stage counted as validated.

## Final mechanical BOM
119 + 20 = 139. Overlay particles, routes, physical voids and test swept envelopes are not mechanical components.

| Stage | Added IDs |
|---|---|
| dev.1 (+2) | exhaust_manifold_turbine_housing, exhaust_manifold_gasket |
| dev.2 (+5) | turbo_center_housing, turbo_compressor_housing, turbo_rotor, turbo_vnt_ring, turbo_vacuum_actuator |
| dev.3 (+5) | intake_manifold, intake_manifold_gasket, intake_flap_housing, intake_flap_disc, egr_valve_and_pipe |
| dev.4 (+5) | intercooler_core, intercooler_inlet_tank, intercooler_outlet_tank, charge_pipe_hot, charge_pipe_cold |
| dev.5 (+3) | turbo_oil_feed_line, turbo_oil_return_line, turbo_support |

## Geometry and provenance
BMM-specific service/catalogue evidence, URLs, part numbers and confidence are recorded in [turbo-manifolds-spec.md](turbo-manifolds-spec.md). Garrett 765261 family and VAG 03G253010X / 03G253019L replacement applicability, intake 03G129713K and charge cooler 1K0145803R support the architecture, not exact VIN fitment or CAD dimensions. Owner photographs are qualitative references only.

| Subsystem | Actual estimated CAD parameters |
|---|---|
| Exhaust | Four OD22/ID14 runners, R90 / 24° bends; flange 300×22×8 mm; gasket 1 mm; collector 292×42×42 mm |
| Turbine | OD90×40, chamber Ø64; outlet Ø40; common axis Y=-195, Z=HEAD_Z-25 |
| Collector neck | 28×55×20 outer, 20×47×10 inner |
| CHRA | Ø54×35; shaft Ø8 / bore Ø8.4 |
| Rotor | Turbine Ø58, 9 blades; compressor Ø62, 12 blades; independent illustrative speed 0–600 rpm |
| Compressor | Ø94×45, inlet Ø42; rectangular outlet 38×38 |
| VNT / actuator | Fixed annular envelope, schematic canister and rod; final rod X offset +13 mm |
| Intake | Four OD22/ID14 runners; plenum 310×48×44; gasket 1 mm |
| Flap / EGR | Ø60×45 housing, Ø39×2 open disc; EGR OD22/ID14, R20 bends |
| Intercooler | 500×40×300 core; 15 open rectangular 28×12 channels, pitch 20; two hollow tanks |
| Charge ducts | OD44/ID38, R35; 55 mm square-to-round loft, estimated remote routing |
| Turbo oil lines | Feed OD8/ID4 R12; return OD18/ID14 R10; pan opening Ø14 at X37.5 Z-145 |
| Support | 12 mm wide schematic bracket |

## Regression and performance validation
- CI #66: mount gap, rotor envelope/exhaust overlap 1293.0702 mm³ and STEP volume discrepancy. Shifted common axis from Y=-150 to -195, added hollow collector neck, revised compressor outlet and actuator placement. Verified #67.
- CI #69: twice canceled at 25 minute test limit. Geometry build and all collision shards passed. Timeout raised to 60 min and workers reduced to two in 7c69149f.
- f5eafacc parameterized 49 clearance positions and five STEP roundtrips, reused bounding boxes and used ordinary volume integration with refinement at 1e-7 when necessary. Relative acceptance 1e-6 and collision threshold 0.001 mm³ preserved. Owner review and local tests confirmed 26:47 -> 6:47 (3.95x) with unchanged geometry and audit. CI #71 success.
- Final CI #72 verifies all retained regressions plus seven dev.5 cases. No performance improvement claimed for unmeasured configurations.

## Acceptance checklist
| Criterion | Evidence | Result |
|---|---|---|
| Mechanical BOM | 139 exported components | Pass |
| Exhaust | Connected local runner/collector/chamber voids, flange/gasket, STEP | Pass |
| Turbo | Single-solid rotor, mounts, independent kinematics, swept envelope | Pass |
| Rotor clearance | Full rotational envelope against fixed and moving bodies at 49 crank samples; 5° containment checks | Pass within sampled engine model |
| Intake/EGR | Local passages, mounting, open flap clearance, EGR endpoints | Pass |
| Charge cooler | 15 passages, tank/duct interfaces, square-to-round transition, clearance | Pass |
| Oil lines/support | Hollow tubes, CHRA and return interface, bracket fit | Pass within schematic model |
| Gas overlay | Directed graph, 15 channels, 4 cylinder branches, EGR, physical/conceptual labels; no BOM increment | Pass for illustrative graph |
| Tests | 256 CI; owner 256 +199 subtests | Pass |
| Exchange | STEP/GLB/HTML smoke checks | Pass |
| Full audit | 49 positions 0..720°, 15° step, zero pairs | Pass |
| Functional deployment | CI #72 and owner viewer/report verification | Pass |
| Release-label deployment | 91e4f36e, CI #73 success and owner screenshot | Pass |

## Visual verification register
Owner-supplied screenshots in the project conversation are qualitative visual evidence, not archived repository image assets or measurements.
| Version | Owner screenshot evidence |
|---|---|
| dev.1 | 7cfec591: integral exhaust collector and turbine casing, solid housing |
| dev.2 | 57b57bf2: corrected turbine, CHRA, compressor and actuator packaging |
| dev.3 | 2d14073f: intake/EGR and overhead EGR route, crank 375° |
| dev.4 | f5eafacc: remote cooler and hot/cold ducts, crank 157° |
| dev.5 | 6d1bb802: gas overlay, transparent turbo/intake housings, oil lines, crank 151° |
| v0.12 | 91e4f36e: owner screenshot, CAD MVP 0.12, crank 202°, engine, turbo, cooler and oil lines |

Screenshots are recorded as owner-supplied conversation evidence, not embedded image assets.

## Limitations
Educational reconstruction, not OEM CAD or repair/manufacturing guidance. All geometry/packaging dimensions above estimated. Local head ports do not reconstruct verified valve-bowl paths. Turbine/compressor chambers not calibrated aerodynamic volutes; VNT is fixed, actuator schematic. Rotor demo RPM is not a real turbo operating speed or crank ratio. EGR cooler, DPF canister, air filter, actual vehicle hose packaging, heat shields and fastening details not reconstructed. Feed line upstream connection is provisional, no sealed hydraulic loop claim. Gas graph represents local physical voids and conceptual connections, not CFD, mass balance, pressure, temperature or measured speed. No thermal, stress, fatigue or continuous clearance validation; STEP/GLB capture zero-angle reference geometry.

## Release gate and owner hold
Release commit changes documentation and viewer heading only; geometry, tests, collision threshold, workflow and BOM unchanged from 6d1bb802. Verify its exact SHA CI, deployed 139/0/49 report and CAD MVP 0.12 screenshot before marking release fully accepted. No tag required by specification. Owner provided explicit authorization on 2026-12-07 after release acceptance; hold lifted. See AGENTS.md.

## Final release acceptance
Release SHA 91e4f36e04a15fc25c1c17a8444197f371ba2f20; [CI #73](https://github.com/ZAYEC77/bmm-engine-3d/actions/runs/47872439172) completed/success independently checked via API. Owner confirmed deployed 139/0/49, CAD MVP 0.12 screenshot, clean checkout 256 tests +199 subtests in 7:14 and documentation/viewer-heading-only diff. Owner accepted v0.12 and authorized v0.13. All release gates closed.
