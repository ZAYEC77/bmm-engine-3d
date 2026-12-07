# v0.11 — підсумкова валідація системи змащування

## Verified functional baseline

- SHA: [352209a0407bc6309da0175b520b3fe8e5c246c1](https://github.com/ZAYEC77/bmm-engine-3d/commit/352209a0407bc6309da0175b520b3fe8e5c246c1).
- [CI #62](https://github.com/ZAYEC77/bmm-engine-3d/actions/runs/47826986872): completed/success, independently checked via GitHub API.
- Tests job: 172 passed in 118.75 s (1:58).
- Build job: “Exported 119 components”; “STEP, GLB and HTML smoke checks passed”.
- All four collision shards and assemble succeeded. Assembly log: “Validated 49 angles; 0 colliding pairs”. Deploy succeeded. PR-only equivalence and incremental-equivalence jobs were skipped on this push.
- Owner externally verified the deployed report: 119 components, status=no_sampled_collisions, 0 pairs, 49 crank angles 0..720 inclusive, step 15°. Audit threshold 0.001 mm³ unchanged, no pair exclusions.
- Owner verified CAD MVP 0.11-dev.4 and supplied a screenshot with the oil-flow overlay and legend visible. Browser screenshot is qualitative evidence, not a hydraulic or dimensional measurement.

## Stage-by-stage validation

Stage results below combine owner-reported external validation for earlier commits with independently checked final CI #62 logs.

| Stage | Commit | CI | Components | Outcome |
|---|---|---|---:|---|
| v0.10 baseline | 3dc84c06 | #53 success | 103 | 49 angles, 0 pairs |
| v0.11 specification | fdf7ddf8 | #54 success | 103 | Documentation only |
| dev.1a sump, seal, plug | a40413f1 | #55 success | 106 | 5 named sump regressions; 49 angles, 0 pairs |
| dev.1b pickup, strainer | 7f552097 | #56 success | 108 | 4 named pickup regressions; 49 angles, 0 pairs |
| dev.2a pump | f4a81a0b | #57 success | 112 | 4 named pump regressions; local phase scan at 1 degree; 49 angles, 0 pairs |
| dev.2b chain drive, tensioner | a146a6fd | #58 success | 116 | 4 named drive regressions; 49 angles, 0 pairs |
| dev.3 cartridge assembly | 1dbe692b | #59 failure | 119 target | Invalid housing BREP and port/cartridge intersections; deploy skipped |
| dev.3 correction | e42afdcb | #60 success | 119 | Ports lowered, fifth filter regression; 49 angles, 0 pairs |
| dev.4 galleries and flow | e1490231 | #61 failure | 119 target | In-memory tests and collision shards passed, but reimported head STEP invalid; deploy skipped |
| dev.4 correction | 352209a0 | #62 success | 119 | Square head branches; 7 gallery regressions including STEP round-trip; 49 angles, 0 pairs |

No failed intermediate stage is marked as validated. Final suite includes 29 named lubrication tests (5+4+4+4+5+7) and all retained engine regressions, 172 total collected tests passed.

## Final mechanical BOM delta

103 baseline + 16 lubrication bodies = 119.

| ID | Implemented model |
|---|---|
| oil_sump | Open hollow pan, integral drain boss |
| oil_sump_gasket | Perimeter seal |
| oil_drain_plug | Stem and hex head |
| oil_pickup_tube | Open swept annular tube |
| oil_pickup_strainer | Hollow perforated cup |
| oil_pump_housing | Schematic external gear pump with chamber and ports |
| oil_pump_cover | Separate cover |
| oil_pump_drive_gear | 12T gear with integral extended shaft |
| oil_pump_driven_gear | 12T counterrotating gear with integral shaft |
| oil_drive_crank_sprocket | Estimated 23T |
| oil_drive_pump_sprocket | 23T replacement-catalogue evidence |
| oil_drive_chain | One closed envelope, not resolved chain links |
| oil_drive_chain_tensioner | Fixed guide shoe envelope |
| oil_filter_adapter | Reusable housing and integrated mount |
| oil_filter | Pleated cartridge envelope |
| oil_filter_cap | Removable cap and hex boss |

Gallery cuts modify existing block, head and gasket bodies. Flow graphics and particles are not mechanical components.

## Actual model parameters and provenance

| Parameter | Value |
|---|---|
| Sump flange / wall / floor | 398 × 190 / 3 / 4 mm |
| Pan top / bottom Z | −103 / −170 mm |
| Seal thickness | 1 mm |
| Drain stem / bore | Ø14 / Ø14.1 mm |
| Pickup tube OD / ID / bend radius | 18 / 14 / 20 mm |
| Strainer | Ø48 × 12 mm, 49 holes Ø3 mm |
| Nominal strainer open area / floor gap | 346.36 mm² / 10 mm |
| Pump body / cover | 60 × 54 × 42 / 5 mm |
| Pump gears / center spacing | 12T / 12T, 18 mm |
| Gear tip / chamber radius | 9.5 / 9.75 mm |
| Nominal radial gear/chamber gap | 0.25 mm |
| Pump suction / discharge | Ø14 / Ø10 mm |
| Chain sprockets / model ratio | 23T / 23T, 1:1 estimated |
| Chain pitch / intervals / length | 6.35 mm / 66 / 419.1 mm |
| Chain plane X / width / thickness | −237 / 8 / 3 mm |
| Nominal tensioner gap | 0.15 mm |
| Cartridge OD / ID / height | 71 / 33 / 141 mm, MANN catalogue |
| Filter housing OD / height / wall | 80 / 153 / 3 mm |
| Filter horizontal ports | Ø10 mm, axis Z25, upper edge Z30 |
| Cartridge lower face / feed axial gap | Z31 / nominal 1 mm |
| Block dirty / clean local gallery | Ø5 mm, Y91, Z12 / Z38 |
| Head longitudinal gallery | Ø6 mm, X −160..160, Y60, HEAD_Z+30 |
| Head branches | Four square 6 × 6 mm passages |
| Head-to-deck local drain | Ø6 mm, X22, Y−50 |

All dimensions and packaging are estimated unless explicitly attributed. BMM-specific chain-drive evidence and cartridge architecture supersede earlier provisional assumptions. See [lubrication-spec.md](lubrication-spec.md) for source URLs, catalogue numbers, confidence and detailed stage decisions. MANN HU 719/7 x catalogue dimensions support cartridge architecture; housing/cap dimensions are estimated. Crank sprocket tooth count and actual pump ratio remain unverified. Generic owner photographs are qualitative references, not BMM fitment evidence.

## Regression corrections

- CI #59: owner reproduced invalid filter housing BREP, feed/cartidge overlap 1841.6 mm³ and return/cartridge overlap 69.3 mm³. Both horizontal ports lowered to Z25, retaining vertical clean return into the cartridge core. Added explicit axial-clearance regression. Validated by CI #60.
- CI #61: owner isolated invalid reimported STEP face at perpendicular circular head-gallery intersections despite valid in-memory BREP. Kept longitudinal Ø6 gallery and centerlines, changed four branches to square 6 × 6 mm. Added STEP export/reimport test for validity, single solid, volume and void preservation, plus branch dimension test. Validated by CI #62.

## Physical passages versus conceptual flow

Physical local voids: pickup lumen and strainer perforations, pump chamber and ports, filter ports, two block longitudinal galleries and their local branches, head longitudinal gallery with square branches, drain across head/gasket/deck.

Conceptual links: pump discharge to block dirty gallery, filtration through media, main-bearing feed paths, block-to-head connection, and gravity return through crankcase. Graph connectivity is tested but does not prove an uninterrupted sealed fluid path. Viewer uses separately exported graph, blue suction, yellow pressure-side supply, green return; dashed lines mark conceptual links. Instanced particles follow demo speed and stop when paused. No CFD or measured flow-rate/pressure claims.

## Acceptance checklist

| Criterion | Evidence | Result |
|---|---|---|
| Mechanical BOM | 119 physical components, oil overlay excluded | Pass |
| Sump and pickup | Solid validity, open cavity, seal/plug fit, lumen, perforations and clearances | Pass |
| Pump and drive | Port/chamber connectivity, phase, sampled gear and sprocket clearances, chain closure, tensioner gap | Pass within schematic model |
| Cartridge assembly | Catalogue architecture, valid housing, port separation and mounting clearance | Pass within schematic model |
| Local galleries | Void removal, branch connectivity, preserved bearing interfaces, head STEP round-trip | Pass |
| Flow overlay | Directed graph reachability, physical/conceptual distinction, no BOM increment | Pass for illustrative graph |
| Regression suite | 172 tests passed | Pass |
| Exchange exports | STEP, GLB, HTML smoke checks | Pass |
| Consolidated audit | 49 angles, zero colliding pairs | Pass |
| Functional deploy | CI #62 and owner browser/report confirmation | Pass |

## Limitations

Educational reconstruction, not OEM CAD, machining or repair guidance. The pump has estimated non-conjugate clearance-fit teeth, not a validated displacement or sealing mechanism. The chain is a continuous envelope on an external schematic plane with integral shaft extensions and a pan wall opening; actual sealed packaging, links, mounts, tensioner spring and shaft seal are not reconstructed. Filter media, actual threads/seals, bypass/relief valves and oil cooler are not physically validated. The system is not a sealed hydraulic circuit; several links are explicitly conceptual. Square head branches are a deliberate STEP-compatible geometric approximation, not an OEM drilling claim. No hydraulic, thermal, stress, fatigue, wear or continuous-clearance validation. STEP/GLB capture crank angle zero; collision sampling is not proof of continuous clearance.

## Release gate

The v0.11 release-label commit changes documentation and viewer heading only, with unchanged CAD geometry from the verified functional SHA. Its own CI and deployed report/viewer must be verified before v0.12 begins. Record actual release run number only after success. Next P0: v0.12 turbocharger and intake/exhaust manifolds specification, then staged CAD implementation.
