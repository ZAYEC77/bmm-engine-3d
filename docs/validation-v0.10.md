# v0.10 — підсумкова валідація приводу ГРМ

## Перевірена функціональна база

- SHA: [05a723fe7467b5484803b3e49d04b35ec3fe89d2](https://github.com/ZAYEC77/bmm-engine-3d/commit/05a723fe7467b5484803b3e49d04b35ec3fe89d2).
- [CI #52](https://github.com/ZAYEC77/bmm-engine-3d/actions/runs/47809595462): completed/success.
- 143 tests passed (57.44 s); build exported 103 components; STEP, GLB and HTML smoke checks passed.
- All four collision shards, assemble and deploy succeeded. Assembly log: “Validated 49 angles; 0 colliding pairs”.
- Owner independently verified deployed collisions.json: 103 components, status=no_sampled_collisions, 0 pairs, 49 angles from 0 through 720 inclusive, step 15°, threshold 0.001 mm³. No pair exclusions.
- PR-only equivalence and incremental-equivalence jobs skipped on this push. The ordinary test suite includes a direct belt/wheel reference-audit regression.
- Owner verified viewer CAD MVP 0.10-dev.2b and supplied screenshots at 20° and 85°; these are qualitative browser evidence, not a continuous-motion or dimensional measurement.

## Actual model parameters (estimated, not OEM)

| Parameter | Value |
|---|---:|
| Assembly components | 103 (97 + 6 timing bodies) |
| Crank / cam / water pump teeth | 22 / 44 / 22 |
| Belt teeth | 104 |
| Pitch | 9.525 mm |
| Pitch length | 990.6 mm |
| Belt width / backing thickness | 25 / 2.5 mm |
| Raised-cosine tooth width / height | 3.4 / 0.85 mm |
| Tooth flank subdivisions | 8 |
| Sprocket face width | 27 mm |
| Sprocket pitch radii crank / cam / pump | 33.35 / 66.70 / 33.35 mm |
| Sprocket root / tip relative to pitch radius | −2.5 / −1.4 mm |
| Sprocket profile samples per tooth | 12 |
| Nominal radial tip-to-backing gap | 0.15 mm |
| Nominal groove-bottom gap at centered tooth | 0.40 mm |
| Smooth tensioner / idler nominal radius | 28 / 24 mm |
| Nominal roller-to-backing gap | 0.05 mm |
| Common timing plane X | −213 mm |
| Minimum specified belt-to-block axial gap | 1.5 mm |
| Crank / cam / pump bore radii | 20.05 / 16.05 / 8.05 mm |
| Material travel per 720° crank cycle | −419.1 mm (44 pitches) |
| Viewer longitudinal samples | 64 per pitch, 6656 total |

Values describe the implemented model, not measured BMM specifications. The legacy tooth_depth=2.5 parameter is an initial design estimate; actual belt_tooth_depth=0.85 controls the physical teeth. Gaps above are nominal geometric values, not certified minimum flank clearances.

## Checklist

| Criterion | Evidence | Result |
|---|---|---|
| Closed belt path | Analytic signed tangents, arcs, integer pitch length, tangent continuity and path tests | Pass |
| Mounting | Crank/cam bore engagement, integral cam extension, common axial plane, positive block clearance regression | Pass within schematic model |
| Phase / rotation | 22:44 tooth ratio, analytic groove phase, pump 1:1, reverse backside rollers, material travel and 720° periodicity tests | Pass |
| Single-solid toothed belt | Raised-cosine material-coordinate inner contour, valid solid, 104 teeth, geometry changes with angle and repeats after 720° | Pass |
| Dynamic interference | Rebuild BREP at each of 49 angles; both rigid pair caches bypassed for timing_belt; synthetic and actual BREP reference parity tests | Pass |
| Exchange and viewer | 103 components, STEP/GLB/HTML smoke tests, live indexed belt buffer from shared Python path payload | Pass |
| Consolidated audit | 49 positions, 0 reported pairs | Pass |

## Limitations

Educational reconstruction, not OEM CAD, machining or repair guidance. Tooth profiles are estimated clearance-fit cosine profiles, not verified conjugate profiles; nominal gaps do not establish loaded tooth contact, force transfer or continuous clearance. The belt display samples the continuous profile, while CAD uses chordal tooth flanks. STEP/GLB capture zero angle. Rollers have schematic bores and pump has a pulley/hub; actual mounting brackets, bearings, pump housing and impeller are not modeled. No preload, material compliance, hydraulic behavior, strength, fatigue or stress validation. Discrete interference sampling is not proof of uninterrupted clearance. A marked belt tooth travels 44 pitches per cycle, not a complete loop; unlabeled periodic geometry repeats. See [timing-drive-spec.md](timing-drive-spec.md) for reference attribution and staged decisions.

## Release gate

The v0.10 release-label commit changes only documentation and viewer heading; CAD geometry is unchanged from the validated functional SHA. Its own CI and deployed viewer/report must be verified before v0.11 begins. Record the actual release run number only after success. Next P0: lubrication specification, then staged CAD implementation.
