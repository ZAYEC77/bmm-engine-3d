# v0.13 — Engine accessories validation

## Verified functional baseline

- [b5e45f7c084725935aad5ed3c8d6b3b75bc3c7fa](https://github.com/ZAYEC77/bmm-engine-3d/commit/b5e45f7c084725935aad5ed3c8d6b3b75bc3c7fa).
- [CI #81, run 47927764224](https://github.com/ZAYEC77/bmm-engine-3d/actions/runs/47927764224): completed/success, independently verified via GitHub API.
- Tests: 312 passed in 273.05 s. Build: 163 components exported; STEP, GLB and HTML smoke checks passed.
- Collision shards 0–3, assemble and deploy succeeded. Assemble log: Validated 49 angles; 0 colliding pairs.
- Owner confirmed deployed collisions.json: 163 components, no_sampled_collisions, 49 samples 0–720 inclusive, step 15°, threshold 0.001 mm³, zero pairs.
- Owner supplied screenshot of CAD MVP 0.13-dev.6. Pull-request-only equivalence jobs skipped on main, not counted as passed.

## Verified release

- [Release commit 3d667d48be2f103395145afc02a06f0b50a1a07f](https://github.com/ZAYEC77/bmm-engine-3d/commit/3d667d48be2f103395145afc02a06f0b50a1a07f).
- [CI #82, run 47930411961](https://github.com/ZAYEC77/bmm-engine-3d/actions/runs/47930411961): completed/success, confirmed via GitHub API.
- Owner external verification: 312 passed in 259.83 s; build, collision shards 0–3, tests, assemble and deploy succeeded. Equivalence skipped, not counted as passed.
- Owner verified deployed collisions.json: 163 components, 0 pairs, 49 positions 0–720° inclusive at 15° increments, threshold 0.001 mm³, status no_sampled_collisions.
- Owner supplied release screenshot showing CAD MVP 0.13 and explicitly accepted the release. Screenshot evidence remains in the conversation, not archived in this repository.

## Stage history

| Stage | Commit | CI | BOM | Evidence |
|---|---|---|---:|---|
| v0.12 release | 91e4f36e | #73 success | 139 | Owner accepted |
| Specification | d5033c62 | #74 success | 139 | Sources and target BOM |
| dev.1 | 8e4da8d1 | #75 success | 142 | 263 tests, owner 199 subtests |
| dev.2 | 5ba0d76a | #76 success | 148 | 272 tests, owner 199 subtests |
| dev.3 | 338b87c7 | #77 success | 151 | 280 tests, owner 199 subtests |
| dev.4 | 2e6fc872 | #78 success | 155 | 287 tests |
| dev.5 | 79382215 | #79 success | 160 | 295 tests |
| dev.6 initial | aaea41c9 | #80 failure | 163 target | 9 failed, 303 passed; deploy skipped |
| dev.6 fix | b5e45f7c | #81 success | 163 | 312 tests, clean assembled audit, deploy |
| v0.13 release | 3d667d48 | #82 success | 163 | 312 tests, owner-confirmed 163/0/49 and release screenshot |

Prior successful stages have owner-confirmed zero-pair deployed reports at 49 positions; final baseline independently checked. Failed stage not counted as validated.

## Final physical BOM

139 + 24 = 163. Overlays, voids and test envelopes are not extra components.

| Stage | Added IDs |
|---|---|
| dev.1 (+3) | accessory_crank_damper_hub, accessory_crank_damper_ring, accessory_crank_damper_elastomer |
| dev.2 (+6) | accessory_mount_bracket, alternator_housing, alternator_rotor, alternator_pulley, ac_compressor_housing, ac_compressor_pulley |
| dev.3 (+3) | accessory_tensioner_arm, accessory_tensioner_roller, accessory_belt |
| dev.4 (+4) | air_filter_box, air_filter_lid, air_filter_element, air_filter_to_turbo_duct |
| dev.5 (+5) | tandem_pump_housing, tandem_pump_drive, fuel_filter_housing, fuel_supply_line, fuel_return_line |
| dev.6 (+3) | valve_cover, oil_filler_cap, crankcase_breather_hose |

## Geometry and provenance

Actual estimated CAD parameters and BMM-specific catalogue/service evidence are recorded in [accessories-spec.md](accessories-spec.md) and specs/bmm.json. Reference photos are qualitative, not dimensional or VIN-specific evidence.

| Subsystem | Estimated parameters |
|---|---|
| Damper and units | Ø145 damper, pulley plane X=-270 mm; alternator Ø130×125 with Ø55 pulley, AC Ø115×150 with Ø110 pulley; axes Y175, Z95/-65 |
| Accessory drive | Six ribs, pitch 3.56 mm, belt width 23 mm, thickness 4.5 mm, roller Ø65×25, backside gap 0.15 mm; signed effective radii |
| Air cleaner | 280×190×100 lower housing, 70 mm lid, 3 mm walls, 25-pleat media envelope, OD65/ID59 duct, Ø42 compressor interface; MANN C 35 154 supports architecture but CAD differs from catalogue size |
| Fuel | Cam-driven tandem pump, 55×85×105 envelope, Ø16 shaft; Ø100×145 remote cartridge housing, OD10/ID6 R12 lines; 038145209Q and PU 936/1 x replacement references |
| Cover | 380×132×56 shell, 3 mm walls, Ø45 filler cap, OD24/ID18 R18 breather, integrated clean-air duct branch; EGR top offset raised 35 mm |
| End reliefs | Cam Ø34 and rocker Ø8.5, estimated radial clearances 1 and 0.25 mm respectively |

## Regression history

CI #80 failed nine cover moving-clearance tests at camshaft. All four collision jobs completed but each reported two pairs: camshaft × valve_cover 228.4224 mm³ and rocker_axis × valve_cover 301.5929 mm³. The audit CLI was non-strict; job success was not zero-pair evidence. Fix b5e45f7c added end-wall reliefs without shaft or pose changes, strengthened all nine existing tests to explicitly require positive clearance for both shafts, retained other moving-pair checks. CI #81 verifies the fix. Threshold 0.001 mm³, STEP relative tolerance 1e-6, sample count and pair coverage unchanged.

## Acceptance checklist

| Criterion | Evidence | Result |
|---|---|---|
| Mechanical BOM | 163 components exported | Pass |
| Damper and accessory units | Mounts, alignment, clearance, valid solids | Pass |
| Belt and tensioner | Closed tangent path, six ribs, signed speed ratios and clearances | Pass |
| Air cleaner | Hollow ports/duct, sealed media perimeter, packing | Pass within schematic model |
| Fuel system | Cam coupling, local ports and hollow line interfaces | Pass within schematic model |
| Cover and breather | Mount, cap, clean-side interface, moving and EGR clearance | Pass |
| Full regression suite | 312 passed | Pass |
| Exchange | STEP roundtrip tests and STEP/GLB/HTML smoke checks | Pass |
| Collision audit | 49 positions, 0 pairs, 0.001 mm³ | Pass |
| Functional deployment | CI #81 plus owner screenshot/report | Pass |
| Release-label deployment | CI #82 success, owner-confirmed 163/0/49 and CAD MVP 0.13 screenshot | Pass |

## Visual verification register

Owner-supplied conversation screenshots, not archived repository image assets or metrology.

| Version | Evidence |
|---|---|
| dev.1 | Damper on crank nose |
| dev.2 | Alternator, AC and common bracket |
| dev.3 | Closed accessory belt and backside roller |
| dev.4 | Remote air cleaner and MAF inlet duct |
| dev.5 | Tandem pump, remote fuel housing and lines |
| dev.6 fix | Transparent cover, shaft reliefs, raised EGR and full accessory assembly |
| v0.13 | Owner-confirmed release screenshot: CAD MVP 0.13, deployed assembly |

## Limitations and release gate

Educational reconstruction, not OEM CAD, manufacturing or repair guidance. Estimated vehicle packaging; no VIN-confirmed fitment. No alternator electromagnetic simulation, freewheel/slip, calibrated tensioner travel, refrigerant circuit, fuel pumping/filtration, complete hydraulic/vacuum circuit, or calibrated PCV/oil separation. Gas/oil overlays are schematic, not CFD. Sampled clearance is not proof of continuous clearance, thermal behavior or durability. Existing STEP/GLB exports represent reference pose.

Release commit changes documentation and viewer heading only; geometry, kinematics, BOM, tests, workflow and acceptance thresholds unchanged from b5e45f7c. No tag required by specification. Exact release CI, deployed 163/0/49 and viewer CAD MVP 0.13 have been confirmed; all release acceptance criteria are closed. Owner accepted v0.13 but explicitly withheld authorization to start v0.14. OWNER HOLD: do not begin v0.14 until separate owner authorization. This documentation-only acceptance update does not modify code, geometry, kinematics, tests or thresholds.
