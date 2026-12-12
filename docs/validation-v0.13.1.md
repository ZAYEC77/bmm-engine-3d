# v0.13.1 final acceptance — PR #18

**Combined CAD checks passed. Owner authorized v0.13.1 on 12 December 2026.**

## Evidence from 12 December 2026

- [PR #18](https://github.com/ZAYEC77/bmm-engine-3d/pull/18) head `3e31798a9558ee59261aca873da618dee2c16690` was merged as `5ad0c03a`. [CI #215](https://github.com/ZAYEC77/bmm-engine-3d/actions/runs/48919759523) passed 686 tests, build, frontend, reference comparison, incremental equivalence and assembly. The export contained 163 components. STEP, GLB and geometry payload checks passed. The consolidated audit found zero colliding pairs at 49 angles.
- [Main CI #221](https://github.com/ZAYEC77/bmm-engine-3d/actions/runs/48922143635) at `097b67ba28da3d544ce3f776e72ac1f954fac130` passed 30 CI-specific tests, export smoke checks, frontend and assembly. It reused collision results and validated 49 angles with zero colliding pairs. Equivalence jobs were skipped. The [comparison](https://github.com/ZAYEC77/bmm-engine-3d/compare/3e31798a...097b67ba) shows no intervening CAD changes.
- [Pages #104](https://github.com/ZAYEC77/bmm-engine-3d/actions/runs/48922466785) deployed that main SHA. The [live report](https://zayec77.github.io/bmm-engine-3d/downloads/collisions.json) listed 163 components, 0–720° in 15° steps, a 0.001 mm³ threshold and an empty collision list. Sampling cannot establish continuous clearance.
- Reviewed the [production Viewer](https://zayec77.github.io/bmm-engine-3d/) after merge in place of a PR preview. The radiator-side accessories and opposite intake, exhaust and turbo group matched the intended layout. Inspected visible charge connections, camshaft and belt surfaces. The oil circuit remains incomplete. The static dev.4d / #106 caption was stale.

- [CI #222](https://github.com/ZAYEC77/bmm-engine-3d/actions/runs/48922698414) checked the updated Viewer at `1d84efae` and validated the reused audit (49 angles, zero colliding pairs). [Pages #105](https://github.com/ZAYEC77/bmm-engine-3d/actions/runs/48923120823) published the reviewed dev.8d candidate. Release promotion preserves its geometry and kinematics.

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

## Release decision

- [x] Integrated CAD and checked export, equivalence, sampled collisions and production rendering.
- [x] Owner approved promotion to v0.13.1.

## Known limitations

This is an educational reconstruction, not measured OEM CAD. External radii and rib dimensions are estimates. EGR N18 tappet, feedback/actuator, cooler and bypass remain unmodeled; no verified volute or complete sealed oil circuit. No CFD, FEA, heat transfer, pressure or continuous motion certification. Catalog v3 still records known differences, including valve dimensions/dual springs, timing belt and oil chain; these are not resolved by cosmetic refinement. No new physical mesh keys or components are intended. v0.14 remains on owner hold.
