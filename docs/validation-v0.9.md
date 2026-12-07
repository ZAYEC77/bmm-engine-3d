# v0.9 — підсумкова валідація клапанного механізму

## Перевірена база

- SHA: [1a9d83eebb91638e3f7d66fec71cb4abf2c34ce9](https://github.com/ZAYEC77/bmm-engine-3d/commit/1a9d83eebb91638e3f7d66fec71cb4abf2c34ce9).
- [CI #41](https://github.com/ZAYEC77/bmm-engine-3d/actions/runs/47760344862): completed/success.
- 122 passed; STEP, GLB and HTML smoke checks passed; 97 components exported.
- All four collision shards, assemble and deploy succeeded; assembly log: “Validated 48 angles; 0 colliding pairs”.
- Audit: crank angles 0–705° inclusive in 15° increments, 720° cycle, threshold 0.001 mm³, no pair exclusions. External owner verification of deployed JSON: 97 components, zero pairs.
- PR-only equivalence and incremental-equivalence jobs were skipped on this push; no claim that they ran in this validation.

## Checklist

| Criterion | Evidence | Result |
|---|---|---|
| Valve cam / tappet | tests/test_cam_contact.py: support law at every crank degree, 0.02 mm tolerance, footprint and stack; 48 × 8 exact intersection checks | Pass within model tolerance |
| Rocker rotation | tests/test_pd_linkage.py: external tangent geometry over 721 angles for each cylinder; actual roller/pivot clearance at 30° samples | Pass |
| PD plunger coupling | pd_linkage and top_poses: shoe height determines plunger translation; guide engagement, periodicity, stroke and sampled clearance tested | Pass |
| Helical spring compression | tests/test_spring_compression.py: 8 springs, height 32→25 mm, six turns, 3 mm wire, fixed lower seat, changing pitch; nominal 0.05 mm end gap; solid validity and deformation cache regression | Pass as kinematic approximation |
| Whole-engine audit | 48 sampled angles, 97 components, 0 reported pairs | Pass |

Deformed spring pairs bypass rigid and persistent intersection reuse and execute fresh boolean intersections whenever bounding boxes overlap. No thresholds relaxed. Viewer screenshot 007 supplied by owner is qualitative evidence only, not proof of contact or dimensional accuracy.

## Limitations

This milestone validates the educational CAD model, not the production BMM engine. Timing, valve and PD cam profiles, dimensions, injector stroke and rocker geometry remain estimated. Polygonal valve cam support has a tolerance of 0.02 mm, not a proof of continuous exact contact. PD roller spin, injector spring, rocker mounting brackets, valve retainers and ground spring ends are not modeled. Spring end clearance is nominal; preload, force, stress, fatigue, contact pressure and continuous collision clearance are not validated. Do not use for machining or repair decisions.

## Release

The v0.9 label changes documentation and viewer heading only; geometry remains that of the validated SHA above. The release commit requires its own CI confirmation before starting v0.10 timing drive.
