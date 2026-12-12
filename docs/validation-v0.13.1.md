# v0.13.1 final acceptance — PR #18

Status: **implementation complete; final validation deferred, not a release**.

Owner authorized the remaining dev.7b–dev.8 implementation without waiting for intermediate CI. No CI workflow or tolerance has been disabled. Last confirmed validation: dev.7a.1, 7c189f54, CI #175 (431 passed, 49 sampled crank positions, zero colliding pairs, both equivalence jobs, build/frontend/assemble succeeded). That result does not validate later commits.

## Implemented scope

| Stage | Implementation |
| --- | --- |
| dev.6c | Mounting bracket, oil filter mounting foot, independent return drill cuts |
| dev.6d | Lower sump corner reliefs and internal floor-wall ribs |
| dev.7a | Turbine axial rims and collector neck exterior |
| dev.7b | Compressor axial rims; square outlet and mating footprint retained |
| dev.7c | Schematic EGR collar exterior only |
| dev.7d | Turbo support mounting pads; existing pipe routes retained |
| dev.8a–b | STEP round-trip and assembly interface/inventory regressions |
| dev.8c | Catalog mapping notes for ten existing rows / eight CAD keys |
| dev.8d | Acceptance checklist and handoff |

Historical pre-CI-refactor estimate of final pytest collection: 456 tests (431 last confirmed + 4 neck + 2 compressor + 2 EGR + 2 support + 14 acceptance + 1 catalog). This is an estimate, not an executed test count. The current main CI changes split several loop-based tests into individually parameterized cases and add infrastructure tests; the final count must be measured again. The integrated branch retains the main rotor fixture and parameterized sweep tests plus all new turbine/compressor rim and neck tests.

## Required before merge/release

- [ ] Confirm final PR HEAD includes current main, or integrate and rerun final validation.
- [ ] All required CAD build, tests, frontend, equivalence and incremental-equivalence jobs succeed.
- [ ] Consolidated strict collision report covers 0..720 degrees inclusive at 15-degree increments (49 positions), threshold 0.001 mm^3, all pairs, zero colliding pairs, 163 components.
- [ ] STEP import/export and GLB/Viewer payload verification succeed, including refined-solid round-trip tests and full rotor swept clearance.
- [ ] Review deployed PR Viewer preview against accepted +Y exhaust/intake orientation, -Y radiator side and accessory packaging; inspect port/pipe junctions and material surfaces.
- [ ] Record actual final SHA, CI run IDs, test count, collision report and preview URL in this document; resolve failures without weakening thresholds.
- [ ] Owner accepts and authorizes merge/release. Production deployment must be verified separately.

## Known limitations

This is an educational reconstruction, not measured OEM CAD. External radii and rib dimensions are estimates. EGR N18 tappet, feedback/actuator, cooler and bypass remain unmodeled; no verified volute or complete sealed oil circuit. No CFD, FEA, heat transfer, pressure or continuous motion certification. Catalog v3 still records known differences, including valve dimensions/dual springs, timing belt and oil chain; these are not resolved by cosmetic refinement. No new physical mesh keys or components are intended. No tag, version promotion or production deployment is performed by this implementation handoff. v0.14 remains on owner hold.
