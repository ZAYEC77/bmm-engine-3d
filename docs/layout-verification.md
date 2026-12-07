# v0.13.1 — BMM layout verification and refinement

Baseline: v0.13 accepted by owner, release 3d667d48, CI #82; documentation acceptance dd5d4778, CI #83 (47932176268) success. 163 mechanical components, 312 tests, 49 samples, zero collision pairs at 0.001 mm³. STEP rel 1e-6. Preserve these gates. Owner authorized layout correction after comparing screenshots with a real BMM photograph. v0.14 remains on hold.

## Evidence

- [BMM workshop fitting locations](https://workshop-manuals.com/skoda/octavia-mk2/drive_unit/engine_2.0/103_kw_tdi_pd_2.0/100_kw_tdi_pd/fuel_preparation_system_diesel_injection/repairing_diesel_direct_injection_system/fitting_locations_for_engine_with_engine_identification_characters_bmm_overview/), [figure S23-0220](https://workshop-manuals.com/skoda/octavia-mk2/images/octavia-mk2-2095.png), inspected 2026-12-08. Vehicle viewed from radiator: timing end on viewer left, tandem pump on right, filler near timing end, intake flap and EGR behind head, oil filter in front. High confidence qualitative orientation, not dimensions.
- [BMM timing service](https://workshop-manuals.com/skoda/octavia-mk2/drive_unit/engine_2.0/103_kw_tdi_pd_2.0/100_kw_tdi_pd/enginecrankshaft_group_pistons/disassembling_and_assembling_engine/removing_and_installing_toothed_belt_for_engine_with_engine_identification_characters_bmm/): belt-end crank reference and cylinder 1 TDC.
- [BMM tandem pump service](https://workshop-manuals.com/skoda/octavia-mk2/drive_unit/engine_2.0/103_kw_tdi_pd_2.0/100_kw_tdi_pd/fuel_supply_gas_operation/removing_and_installing_parts_of_the_fuel_supply_system/removing_and_installing_tandem_pump_vehicles_with_engine_identification_characters_bmm/): cam coupling and head mount.
- [BMM intake manifold service](https://workshop-manuals.com/skoda/octavia-mk2/drive_unit/engine_2.0/103_kw_tdi_pd_2.0/100_kw_tdi_pd/fuel_preparation_system_diesel_injection/repairing_diesel_direct_injection_system/intake_manifold_summary_of_components_for_engine_with_engine_identification_characters_bmm/): intake flap, electrically actuated EGR and EGR cooler are separate functional assemblies.
- Owner photograph marked BMM: qualitative evidence, not calibrated, not archived or redistributed. Shows timing cover and filler on same end, intake/EGR hardware behind valve cover. Photo alone cannot prove handedness or port geometry.

## Coordinate audit

Existing CAD X is crank/cam axis, Z up. Timing plane X=-213, accessory plane X=-270, tandem head mount X=+190, filler X=-70, XS ascending from negative X (first cylinder). These relationships are internally consistent with timing end versus gearbox end. Retain right-handed CAD coordinates. Intended vehicle radiator side +Y (intercooler center Y=300, accessories Y=175); rear -Y (turbo Y=-195). A camera on +Y looking inward has screen-right toward -X, so the current timing end appears right in that view. This is a genuine coordinate-to-vehicle orientation mismatch if +Y is radiator and the service figure is viewed from radiator. Do not correct by reflecting the whole model: reflection changes handedness and may invalidate crank/cam angular conventions. Determine proper mapping with physical anchors and revise lateral packaging as needed. Camera from -Y has timing on screen-left but is not the radiator view under current convention.

| Item | Existing CAD | Assessment |
|---|---|---|
| Timing, tandem, filler | -X, +X, -X | Relative axial order consistent; absolute vehicle mapping unresolved |
| Intake/exhaust | +Y / -Y, both ports at HEAD_Z+10 | High-priority suspected topology error: BMM intake hardware appears rearward in service figure; verify same-side 8V port casting using identified bare head photographs before CAD edit |
| EGR | overhead cross-head tube | Schematic; service shows separate cooler and electrical valve; reconstruct route |
| Oil filter | existing front-side mounting to be checked | Verify relative to radiator, crank and alternator |
| Airbox/intercooler | remote X600 / Y300 | Schematic, not vehicle fitment; verify actual hose paths |
| Cover | rectangular shell | Shape differs from photo; refine ribs, filler recess and separator envelope |
| Timing cover | absent | Consider separate BOM revision only after scope/evidence review |

## Increments

1. dev.1: reference camera views (+Y radiator assumption, -Y exhaust, both axial ends, near top), no CAD changes. Explicitly distinguish model-side labels from verified OEM mapping. Compare owner and service views.
2. dev.2: obtain bare BMM head images with identifiable timing end and both flange rows, determine intake/exhaust topology, vehicle coordinate mapping, cylinder numbering and signed rotation. Document evidence with confidence; implement first verified interface correction, with regression tests. Do not mirror all geometry or reverse firing order.
3. dev.3: head/block/cover refinement and port continuity; use local estimated geometry only where evidence permits.
4. dev.4: manifold/turbo/EGR correction including cooler architecture, preserve verified rotor motion and clearances.
5. dev.5: compact vehicle routing, accessories and filters, re-evaluate mounting interfaces and optional BOM additions explicitly.
6. Release: full CI, STEP/GLB, 49-position audit, owner reference-view comparison. Zero sampled collisions is not proof of OEM accuracy. No v0.14 without separate authorization.

## dev.1 limitations

Reference views are camera-only, not correction of physical layout. +Y radiator label describes current CAD assumption, not verified OEM mapping. No geometry, pose, tests, collision threshold or BOM changes. CI pending.

## dev.2a — staggered axial interfaces
CI #84 (47939386630) for 9fc8a854 completed/success; assemble log 49 angles, 0 colliding pairs; deploy job success. Direct Pages JSON retrieval unavailable in this run. New evidence: https://avto.pro/part-03G103351C-VAG-937/ (image https://i.avto.pro/img/pi/VAG/03G103351C/vag-03g103351c-bp1a2844.jpg), eight openings of two sizes in one longitudinal machined face; BMM replacement applicability https://www.mrg-motors.de/shop/zylinderkoepfe/vw/b/1/neuer-zylinderkopf-vw-20-tdi--bmm-038103351d-03g103351c-1118995-zk-vw-bmm and https://uus.lakinet.ee/tecdoc/articles/en/p/121/4991/19962/100380/. Strong qualitative evidence for same-side staggered intake/exhaust architecture; exact opening assignment and dimensions not measured. Current opposite-side ports are a known topology defect. First bounded geometry increment staggers the intake and exhaust local ports, matching manifold runners and gasket openings by estimated -7/+7 mm relative to cylinder center; sign follows existing intake/exhaust valve axial order. Update gas overlay endpoints accordingly. This is an interim interface preparation, not an OEM-correct head or same-side conversion. Maintain BOM 163, existing valves/poses, full audit and STEP tolerance. Next dev.2b must relocate intake to exhaust side with separated vertical interface levels, reroute cold charge pipe/EGR and verify oil gallery and valve clearances; do not simply mirror entire assembly. Camera labels now explicitly identify model coordinates, not verified vehicle orientation. CI and local geometry checks of dev.2a pending.

## dev.2b — same-side manifold topology
CI #85 at d3c37322 completed/success: 314 tests in 308.09 s, assembled 49 angles zero pairs, deploy success. Direct live Pages report not independently fetched in this run. Using the same-side evidence above, relocate intake manifold, gasket, flap and local head ports to -Y (same side as exhaust); preserve axial stagger. Estimated intake port Z=HEAD_Z+45, exhaust Z=HEAD_Z+10, intake plenum Y=-125/Z=HEAD_Z+65. The shallow local intake port is blind within the side wall, not a verified valve bowl connection. Vertical separation is a packaging approximation, not a measured BMM port arrangement. Short provisional EGR link from collector roof to plenum floor at X130/Y-120, replacing overhead tube; separate cooler and actual valve remain future work. Cold charge endpoint and route follow relocated flap, overlay updated. No change to shafts, firing order, poses, thresholds, BOM 163, STEP tolerance or sampling. Added same-side/separation test and retained all existing tests. Vehicle coordinate mapping and actual routing remain unresolved; no global mirror. Local CadQuery execution unavailable in this run; CI and actual consolidated audit required before next increment.
