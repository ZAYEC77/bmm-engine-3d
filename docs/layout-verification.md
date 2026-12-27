# v0.13.1 — BMM layout verification and refinement

Current local axes and dimensional evidence: [BMM datum audit](bmm-datums.md). Earlier coordinate proposals below are historical.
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

## dev.3a — valve cover exterior refinement
CI #86 at c0efdbd2 completed/success, 315 tests in 262.49 s, assemble log 49 angles and zero pairs, deploy success. Direct live Pages report not independently fetched. Owner BMM photograph shows a shaped cover rather than square box. First bounded exterior correction: estimated R10 upper shoulder fillets (inner R7 with 3 mm nominal wall), four integral transverse reinforcement ribs 8×88×3 mm at X=-132,-25,45,115. Preserve lower mounting plane, filler and breather neck coordinates, shaft reliefs and existing motion. Rib positions and radii are modeling estimates, not OEM measurements; no claim of reproducing measured rib pattern. New regression checks rounded corner, rib material, single valid solid and mounting contact; all previous clearance and STEP tests retained. BOM 163, threshold 0.001 mm³, STEP rel 1e-6, 49 positions unchanged. Local CadQuery not executed; new CI and actual report pending. Next dev.3b head/block and local port geometry refinement; absolute vehicle orientation still unresolved.

## dev.3b — bounded exterior casting refinement

CI #87 (47943397892) at 67020878 completed/success: 316 tests in 269.58 s, consolidated audit 49 angles and zero pairs, deploy success. Live Pages JSON not independently fetched. Four shallow obround reliefs on +Y head exterior (48×16×2 mm, center Z=HEAD_Z+60), and four on +Y block deck side (44×4×2 mm, center Z=D−10), centered at cylinder stations. All dimensions and relief patterns are explicit schematic estimates, not measured BMM casting features. Subtractive changes retain sealing planes, bearing geometry, galleries, same-side −Y port interfaces, BOM and kinematics. Regression probes verify relief, backing wall and adjacent land; full CI required. Local port continuity remains unresolved; do not claim OEM geometry or valve-bowl connectivity. No local CadQuery execution. Next evaluate evidence for any remaining dev.3b port changes before dev.4.

## dev.3c — estimated exhaust passage continuity

CI #88 (47946491740) at e03db071 completed/success: 320 tests in 286.16 s, consolidated audit 49 angles, zero pairs, deploy success. Live Pages report not independently fetched. Extend each existing exhaust drill from Y=-42 to Y=0 at unchanged X offset +7, Z=HEAD_Z+10 and radius 6 mm. This estimated subtractive geometry intersects the corresponding existing exhaust valve seat pocket; the regression test checks positive intersection and a newly open interior probe. Flange, valves, cam timing, intake routing, BOM and collision gates unchanged. This is a straight schematic passage, not a measured OEM port or flow simulation. Intake remains blind: its elevated inlet faces an open cam chamber and a real enclosed route requires further casting evidence. No local CadQuery execution; CI required before advancing.

### dev.3c validation correction

CI #89 (47947846087) failed: 323 passed, one legacy topology assertion failed because the extended exhaust drill terminates at Y=0 (bounding box ymax 6.66e-16 mm). All four collision jobs and build succeeded; assembly and deploy skipped. Correct the test to explicitly verify all external entries at Y=-67, intake endpoints strictly negative, exhaust endpoints at Y=0 with 1e-9 mm numerical tolerance. Retain all separation, overlap, manifold and graph assertions and new seat continuity tests. No CAD change, collision tolerance change or pair exclusions. Repeat full CI before advancing.

## dev.3d — estimated enclosed intake continuity

CI #90 (47949143114) rerun at 5c43b902 completed/success: 324 tests in 357.37 s, consolidated audit 49 angles and zero pairs, deploy success. First attempt suffered a crashed pytest-xdist worker during the turbo swept clearance test; exact cause unknown. No changes were needed for rerun. Live Pages report not independently fetched. Retain same-side flange and existing intake entrance radius 6 mm. Add an estimated internal radius 4 mm vertical passage at Y=-60 within the 12 mm side wall, down from HEAD_Z+45 to HEAD_Z+8, followed by a horizontal passage in the existing 20 mm head floor to Y=-2. This is a schematic route, not measured OEM cast geometry; no claim of airflow performance. No added casting material or changed motion. Regression probes verify connected solid void, seat overlap, open floor passage and retained cam chamber side wall; previous oil and exhaust separation, STEP, and collision tests retained. BOM 163 and all collision gates unchanged. Local CadQuery not executed; full CI required before dev.4.

### dev.3d validation correction

CI #91 (47951834464) at c3fc6aa1: 327 passed, one failed in the layout bounding-box coordinate check (-67.0000001 versus -67 ± 1e-9 mm). All four collision shards and build succeeded; assembly/deploy skipped. Use 1e-6 mm absolute tolerance for the three port bounding-box coordinate checks to accommodate OCCT BRep tolerance after Boolean fusion. Retain all port continuity, separation and overlap checks, STEP relative tolerance and collision volume threshold. No CAD changes. Repeat CI before dev.4.

## dev.4a — estimated turbine outlet housing refinement

CI #92 (47952971245) at 8bc2d98b completed/success: 328 tests in 261.27 s, consolidated audit 49 angles and zero pairs, deploy success. Live Pages report not independently fetched. First bounded turbo increment: retain the outlet face and CHRA mounting interface, machine an estimated 8 mm wide annular exterior relief from radius 45 to 41 mm behind a 4 mm wide outlet flange. Subtractive operation applied only to the existing cylindrical turbine housing before union with the collector and neck. Exact BMM volute and flange dimensions are not measured; this is a schematic exterior refinement. Preserve gas voids, rotor geometry, swept envelope, motion, BOM 163 and all validation gates. New test checks retained flange material, relieved exterior, backing material, gas void clearance and valid single solid. Separate EGR valve and cooler remain next; the existing provisional EGR link is unchanged. No local CadQuery execution. Full CI required before advancing.

## dev.4b — air cleaner placement correction

CI #93 (47954103644) at f640e515 completed/success: 329 tests, consolidated audit 49 angles, zero pairs, deploy success. Owner supplied live dev.4a render: conspicuously remote airbox and long charge pipes. Compare BMM S23-0220 (linked above): G70 at gearbox end toward front of vehicle, air cleaner envelope inferred from drawing; exact dimensions and mount points not established. Retain existing provisional +Y radiator mapping, move airbox center from X600/Y-195 to X570/Y150, retain Z and element geometry. Estimated two R45 bends at X340 connect compressor inlet to moved lid; MAF envelope X180..230, breather branch retains its original compressor-side location. Synchronize gas overlay to curved path. Existing fuel filter at X440/Y0 and charge route considered analytically; no local CAD validation. This is a qualitative packaging correction, not validated vehicle fitment. Absolute vehicle handedness remains unresolved; no global reflection. Owner priority is physical layout before cosmetic detail. Preserve 163 components, rotor and engine kinematics, all collision/STEP gates. Existing port, mount, lumen, STEP and clearance tests retained; new layout/graph regression. Full CI required before advancing.

## dev.4c — coordinate audit after owner correction

CI #94 at 598492b1 completed/success: 330 tests, 49 angles, zero colliding pairs, deploy success. Owner pointed out S23-0220 has radiator at bottom, timing at left, gearbox at right; our explanatory diagram put radiator at top while preserving timing at left. That diagram was not a consistent rotation. For a right-handed CAD frame viewed from +Z, +Y up implies +X right, so timing (-X) is left but provisional radiator (+Y) is top. With -Y up, +X is left and timing is right. No proper camera rotation can satisfy all three S23-0220 anchors given the present CAD assignments. Viewer now provides two locked top reference views, explicitly noting the conflict, and resets to Z-up for normal orbit. This is a comparison tool, not physical orientation correction. Airbox dev.4b retains its mechanically validated geometry provisionally; its actual fitment is unverified. S23-0220 places airbox near gearbox/front corner; it does not establish exact coordinates. Next establish handedness by independently checking timing-end direction, exhaust/PD head side and signed crank rotation against BMM evidence, then choose local reconstruction rather than reflecting the assembly. Do not make further packaging moves on the unverified mapping. No CAD, BOM, kinematics or validation thresholds changed. No local browser test; full CI pending.


## dev.4d / dev.5 — resolved layout and head port reconstruction

Owner accepted dev.4d (viewer HEAD 4f7e0c17, CI #107 success). Frame: timing -X, gearbox +X, radiator -Y, firewall +Y. Intake/exhaust and turbo on +Y; front accessories on -Y; airbox +X/-Y. Owner engine-bay photograph supports the visible packaging qualitatively, not internal casting dimensions. dev.4d CAD baseline 614a3d9f (CI #106, 330 tests, 49 angles, zero colliding pairs). Gas-port/PD bore interference was not covered by the sampled mechanical audit.

dev.5a.2 (8698d0fb, CI #110) validated swept lateral bypasses instead of intersecting cylindrical cuts. dev.5b.1 (806284af, CI #111) validated 338 tests, 49 angles, zero colliding pairs and deployment. Bend radius 6.25 mm avoids zero inner radius for the 6 mm exhaust section. PD bore exclusion envelope 1 mm is an estimated minimum, not measured wall thickness.

dev.5b.2: intake floor ellipse semiaxes 0.9r and r/0.9 preserve nominal cross-sectional area, reduce lateral width, and preserve circular external flange and exhaust geometry. Profile is an illustrative design estimate, not a measured OEM section or CFD result. Four added section regressions verify dimensions and area in the straight bypass. Existing continuity, PD isolation, STEP and mechanical gates retained. CI pending.


dev.5b.2 validated at 9d8eb9b3 (CI #112: 342 tests, 49 angles, zero colliding pairs, build and deploy success). dev.5b.3 removes the two unnecessary return bends at the seat end of the floor passages, retaining the lateral bypass axis at +/-20 mm (seat axis +/-19 mm). End planes, inlet flange, section profiles and valve kinematics are unchanged. Eight new terminal-lumen probes cover all seats. Estimated geometry, not OEM measurements; CI pending.


dev.5b.3 validated at 31e3e9b0 (CI #113: 350 tests, 49 angles, zero colliding pairs, build and deploy success). dev.5c.1 adds four shallow upper-wall obround casting recesses on radiator side (-Y), estimated 44 x 16 x 2 mm at Z=HEAD_Z+72. Existing +Y panels retained; corrected outdated side comment. No changes to internal gas/oil passages, cover sealing surfaces, mounting envelopes or kinematics. Owner photograph supports front-side packaging but does not resolve precise casting features, so these are explicitly illustrative estimates. Four tests verify recess, backing and surrounding lands. CI pending.


dev.5c.1 validated at 6f23cd13 (CI #114: 354 tests, 49 angles, zero colliding pairs, build and deploy success). dev.5c.2 introduces estimated R4 mm corner reliefs in the upper head casting between HEAD_Z+20 and HEAD_Z+head_height-4, retaining the bottom deck and top 4 mm sealing land. Only subtractive changes at the four outer corners; no internal passage or kinematic changes. Four added regressions check the relieved corners, retained sealing lands and backing. The abrupt termination of the relief is schematic, and dimensions are not OEM measurements. CI pending.


dev.5c.2 validated at e53f97a1 (CI #115: 358 tests, 49 angles, zero colliding pairs, build and deploy success). dev.5c.3 forms three integral web-aligned vertical ribs on the radiator-side head wall by cutting two shallow vertical obround recesses beside each intermediate bearing web. Estimated recess dimensions 10 x 26 x 1.5 mm, center Z=HEAD_Z+44, offsets +/-8 mm; nominal remaining rib width 6 mm at mid-height. No outward protrusion beyond the existing envelope, no added component and no change to internal passage generators. Three regressions verify pocket, backing and rib material. These are illustrative casting details rather than measured OEM features or verified structural reinforcement; no FEA. CI pending.


dev.5c.3 validated at 0ecdf0df (CI #118: 361 tests, 49 angles, zero colliding pairs, build and deploy success). dev.6a.1 adds four estimated shallow obround radiator-side block deck casting reliefs, 40 x 6 x 1.5 mm at Z=D-8, preserving upper sealing plane, lower deck land and bolt locations. Existing +Y reliefs retained. Subtractive change within the existing envelope; no modifications to cylinder bores, bearing interfaces, oil gallery generators or kinematics. Four regressions verify pocket, backing and upper/lower lands. Dimensions are schematic rather than OEM measurements; CI pending.


dev.6a.1 validated at 7dfab274 (CI #119: 365 tests, 49 angles, zero colliding pairs, build and deploy success). dev.6a.2 adds estimated R3 corner reliefs to the middle 8 mm of the 14 mm upper block deck wall, retaining 3 mm lands at both ends and the complete head gasket mating plane. Subtractive change at the four extreme corners, no changes to bore geometry, bearing seats, oil gallery generators or kinematics. Four regressions check removed corner material, retained lands and backing. Relief termination and radius are schematic rather than OEM measurements. CI pending.


dev.6a.2 validated at 6b02e8d0 (CI #122: 369 tests, 49 angles, zero colliding pairs, build and deploy success). dev.6b.1 rounds the upper and lower circular outer edges of the twelve horizontal barrel-rib primitives with an estimated R1 mm fillet, before union into the casting. Nominal mid-height radius 54 mm, axial thickness 5 mm, underlying barrel radius 49 mm and existing rib elevations are retained. No added outward material or changed bore, bearing, oil gallery or moving component generators. Eight regression cases sample both lateral sides of every cylinder at all three rib levels; verify the retained mid-height/core material and removal at the outer lip. No measured OEM rib section or structural validation; CI pending.

Integration base 47124770 (PR #15 engineering parts catalog, CI #123 success: 371 tests, 49 angles, zero colliding pairs, deploy success). The four changed files were unchanged by PR #15; the catalog and its coverage tests are retained. Expected total after the eight new rib cases: 379 tests. The integrated CAD change still requires its own CI.


dev.6b.1 validated at 93f87020 (CI #125: 379 tests, 49 angles, zero colliding pairs, build and deploy success). dev.6b.2 applies estimated R1 mm vertical-edge fillets to the ten existing web reinforcement primitives (9 x 18 mm sections), before union into the block. Original height, nominal width and depth and web positions retained. Subtractive changes only, with no alteration of internal bore, oil gallery, bearing or moving-part generators. Ten added regression cases sample the outer lip between horizontal ribs. This refines the vertical rib section, not a measured OEM profile or a structurally verified junction blend; junction refinement remains separate. CI pending.


dev.6b.2 validated at aacb5bb1 (CI #134: 389 tests, 49 angles, zero colliding pairs, build and deploy success). dev.6b.3 adds local transverse rounded gussets and necks at the three intermediate webs, both sides and all three horizontal rib elevations. Estimated 44 x 12 x 5 mm bridge (R2 vertical corners) and 9 x 14 x 5 mm neck (R1 vertical corners) link the adjacent barrel ribs to vertical web reinforcement. The additions stay inside existing overall block bounds; bores and galleries are still cut after reinforcement. Six new regression cases verify neck material, separation between levels and web continuity. The geometry is an illustrative junction, not an OEM measured feature or FEA-validated reinforcement. CI pending.

Integration base b4d860b8 (PR #16 Pages preview infrastructure, CI #135 success: 389 tests, 49 angles, zero colliding pairs, assemble success). The four changed files were unchanged by PR #16. Preview infrastructure retained. Expected total 395 tests. Deployment is now managed separately and is not inferred from the build workflow.


dev.6b.3 validated at d94fbe1d (CI #136: 395 tests, 49 angles, zero colliding pairs, build and assemble success). dev.6c.1 refines the existing accessory mounting bracket at the radiator-side block skirt: R2 mm fillets on the four Y-parallel corner edges of its 24 x 10 x 148 mm envelope. Retains nominal dimensions, planar mounting core at Y=-95, accessory positions and all block and oil gallery geometry. Four tests check corner relief, retained contact material, bounds and absence of block overlap. This is a subtractive bracket interface refinement, not a measured OEM bracket or a new bolt pattern. CI pending; deployment separately verified when available.


dev.6c.1 validated at ed68f743 (CI #144: 399 tests, 49 angles, zero colliding pairs, build and assemble success). Owner requested a single separate PR for the remaining dev.6c through dev.8 increments; main remains unchanged until review. dev.6c.2 applies estimated R2 fillets to the four Y-parallel corners of the existing 62 x 35 x 46 mm oil filter adapter mounting foot before union and oil passage cuts. The block-side mating plane Y=-95, feed/return geometry and adapter position are unchanged. Six new cases verify relieved corners, retained mounting lands, no block overlap, solid validity and both open port mouths with surrounding material. Expected total 405 tests. This is an estimated interface refinement, not an OEM measurement or a pressure/seal certification. PR CI pending.


dev.6c.2 PR CI #145 (a1058796) found a blocked return-port probe: 404 passed, 1 failed; measured intersection 37.7148198063455 mm^3 (limit 0.001). CAD build and four collision jobs succeeded, but assemble was skipped. dev.6c.2a addresses the suspected perpendicular-cylinder Boolean issue by cutting the horizontal and vertical return drills separately, with a vertical tool extending down to the horizontal drill bottom. The extension is below the canister base, at the existing core axis, and does not change external mounting dimensions. Existing port-mouth assertions are retained unchanged; one additional regression verifies drill overlap and complete voids in the actual adapter. Expected 406 tests. Root cause and corrected geometry require CI confirmation; no claim of a sealed or hydraulically validated circuit.


dev.6c.2a validated at 5a00d738 (PR CI #161: 406 tests, 49 angles, zero colliding pairs, build, both equivalence jobs and assemble success). dev.6d.1 rounds the four lower oil sump vertical corners with estimated R2 mm reliefs, below the existing 6 mm flange. Retains the full gasket footprint, 3 mm nominal straight wall, 4 mm floor, drain and pump shaft apertures and turbo return generators. The radius is smaller than the nominal wall thickness; the existing inner rectangular cavity is unchanged. Four regressions verify corner relief, retained backing and flange, no gasket overlap and single valid solid. Expected 410 tests on this PR head, excluding concurrent main catalog additions. Dimensions schematic, no OEM measurements or stress/pressure validation. PR CI pending.


dev.6d.1 CI #167: 421 passed, four sump backing probes failed (0.14 vs 0.16 mm^3). The 0.4 mm probe centered 0.15 mm from the outer face extended 0.05 mm outside the nominal wall. dev.6d.1a moves only the backing probe center to 0.25 mm inside the face, retaining its volume and full-material assertion; no CAD geometry or threshold changes. Merge main c358b5c2 (CI #168 success) into PR #18, preserving both histories and all catalog, CI and viewer changes. Combined CI pending.


dev.6d.1a validated at 4f0414b0 (PR CI #171: 426 tests, 49 angles, zero colliding pairs, build, frontend, both equivalence jobs and assemble success). Merge main a658c780 (CI #170 success) retaining valve-gated gas flow overlay, head port wire refactor and tests. The main edits are disjoint from the PR geometry changes. dev.6d.2 adds two estimated internal longitudinal floor-wall reinforcement ribs, 260 x 5 x 4 mm, R1 vertical corners, partially embedded in the existing wall and floor. Maximum protrusion into reservoir is 4 mm from the inner side wall and 3 mm above the inner floor. Outer dimensions, flange, drain and shaft aperture generators retained. Two regressions check rib material, open space above and beyond the ends, and solid validity. No measured OEM rib profile or structural analysis. Combined PR CI pending.


dev.6d.2 validated at 6ebe19c9 (PR CI #173: 429 tests, 49 angles, zero colliding pairs, both equivalence jobs, frontend and assemble success). Merged main 5eabec79 chamber overlay changes, with no overlap in PR files. dev.7a.1 applies estimated R1 mm fillets to both axial outer rims of the turbine housing cylinder before the existing outlet relief and internal gas void cuts. Retains nominal 45 mm radius, 40 mm axial envelope, outlet and CHRA planar contact cores and all original gas cavity generators. Two regressions sample relieved corners and retained seating material opposite the collector, verify gas voids and single valid solid. No measured OEM volute or thermal/structural verification. PR CI pending.


dev.7a.1 validated at 7c189f54 (PR CI #175: 431 tests, 49 angles, zero colliding pairs, build, frontend, both equivalence jobs and assemble success). dev.7a.2 rounds the four longitudinal outer corners of the existing 28 x 55 x 20 mm collector-to-turbine neck with estimated R2 mm fillets parallel to Y. The inner 20 x 47 x 10 mm passage, offset and all interface dimensions are unchanged. Four regressions probe the rounded outer primitive and retained lands, verify the full inner tool stays within the outer primitive and the assembled passage is empty; check single solid validity. Existing full gas void and rotor clearance checks retained. This is a subtractive external transition refinement, not a measured OEM volute or a CFD/thermal validation. Expected 435 tests; PR CI pending.


Owner authorized batching dev.7b through dev.8 without waiting for intermediate CI. CI workflows, acceptance thresholds and final merge gate remain intact. Last confirmed validation is dev.7a.1 / CI #175; all subsequent CAD revisions require combined final validation.

dev.7b rounds the two axial compressor housing cylinder rims with estimated R1 fillets before union with the unchanged square outlet and before passage cuts. Retains CHRA and inlet planar contact cores, outlet transition footprint, cavity and rotor geometry. Two regression cases verify removed outer corners, preserved lands, open voids and valid single solid. No measured OEM compressor volute. Validation deferred.


dev.7c refines the existing provisional EGR link collar (32 mm diameter, 8 mm axial width) with estimated R1 external rim fillets. Unchanged straight tube, bore, end planes and gas graph. Two regressions verify rim removal, retained collar material, open lumen and valid solid. This is deliberately limited to the existing schematic combined mesh; the BMM N18 conical tappet, G212 feedback, V338 actuator, cooler and bypass architecture remain unresolved/unmodeled as cataloged. Do not interpret the collar as a verified valve body. Validation deferred.


dev.7d rounds the existing turbo support bracket lower and upper mounting pad corners with estimated R1 fillets, keeping the central web, interface planes and contact cores. The lower pad remains 12 x 14 x 10 mm; the upper remains 12 x 17 x 5 mm. Two regression cases verify both pad corner reliefs and retained seating material; the existing block/collector contact, clearance, oil-line and full collision tests are retained. Existing charge-air and oil pipe routes and connector footprints are unchanged: there is no BMM vehicle measurement to justify moving them. Validation deferred.


dev.8a–b adds final acceptance regressions for all eight refined solids (STEP validity, one solid, volume and bounds round-trip), mating interfaces, conservative turbo swept clearance and assembly inventory/orientation at five cycle positions. These are supplemental checks; the existing full 49-angle strict collision audit, equivalence jobs, export and frontend checks remain mandatory, unchanged. Tests authored, not executed in this run; validation deferred by owner.


dev.8c synchronizes the existing catalog mapping notes with the eight refined CAD keys (ten inventory rows, unchanged quantities, evidence, hierarchy and mesh coverage). No new OEM claims. Added one catalog regression for refined mapping notes and explicit EGR limitations. Validation deferred.


dev.8d records implementation completion and final acceptance checklist in docs/validation-v0.13.1.md. No final CI result claimed, no release tag or version promotion. Owner-authorized intermediate CI deferral ends here; next action is final combined validation, repair as needed, then owner review. v0.14 remains on hold.

## v0.13.1 release decision

The owner approved promotion after combined validation of dev.6c through dev.8d. See the [acceptance report](validation-v0.13.1.md) for the final evidence superseding the deferred checks above. v0.14 remains on hold.

### BMM firewall-side packaging from owner photographs

Views looking from +Y place the timing end (-X) on the right. The
photographs constrain the relative positions of the upper diaphragm can,
turbo bearing housing, transverse EGR cooler and downturned charge outlet.
They do not provide a dimensioned section. All dimensions below are
estimates in mm, not installation or service specifications.

- Keep the common turbo shaft at Y=195 and the existing collector neck
  and VNT envelope. Fit the inclined upper capsule and separate static
  link against the CHRA. The two turbine shields share a formed strap.
  The shield split and attachment geometry are provisional.
- The 158 mm cooler spans X=-141 to +17 below the shaft, with a saddle
  on the support web. The feed bend stays inboard of the timing cover's
  outer face. The reduced return rises beside the compressor inlet.
  At this stage the hoses ended at the engine boundary. A complete water
  circuit and vacuum supply were pending. See the later BMM connections below.
- Clock the compressor discharge downward. Route the hot pipe along the
  lower rail and sample the same route for the viewer. Preserve the air
  box and intercooler connections. Vehicle-side clearances are unverified.
- Run the oil feed over the scroll, inboard of the air inlet. The
  crankcase vent crosses the cover diagonally to the inlet branch.
  Check mounted contacts, through passages, STEP reimport, gas path
  endpoints, rotor sweep and the full assembly collision report.

### Firewall castings and compressor coupling (estimated)

The owner photographs show raised intake runner shoulders, a broad
turbine entry and a round lower compressor coupling. The four hood
sections and the tapered hot-side entry are visual estimates around
the existing ports. Retain the head flange, EGR seat and common shaft.
The compressor heel sweeps towards the outer scroll and terminates at
a 42 mm OD, 38 mm ID spigot 60 mm below the shaft. The hose and cuff
share one continuous bore. The clamp detail belongs to the hose mesh.
The viewer still samples the first 30 mm separately for the coupling.
This models the exterior and connectivity only. The wheel chamber is
schematic and the dimensions have not been measured on a BMM casting.

### BMM vacuum controls and EGR water connections

See the [BMM vacuum diagram](https://workshop-manuals.com/skoda/octavia-mk2/drive_unit/engine_2.0/103_kw_tdi_pd_2.0/100_kw_tdi_pd/exhaust_turbocharger_g-charger/charge-air_system_with_exhaust_gas_turbocharger_part_1/connection_diagram_for_vacuum_hoses_for_engine_with_engine_identification_characters_bmm/)
(positions 4, 6, 8, 9, 12, 14–17) and catalog sources
`bmm_vacuum_service` and `bmm_egr_cooling`.

- The tandem takeoff splits into an ID10 servo branch and a smaller
  control branch, each with a check valve. The servo hose stops at the
  vehicle boundary. The control branch feeds a reservoir, N75 and N345.
- N75 connects to the inclined VNT capsule. N345 connects to the cooler
  bypass diaphragm. The N18/V338 gas valve retains its electric drive.
  The reference-air hoses join at the clean air duct. The common carrier,
  tee locations, branch layout, port clocking and ID3.2 control hoses are
  estimates. Static valve shells show separate ports. No pressure,
  switching dynamics or brake servo actuation is simulated.
- The EGR cooler feeds the cabin heater in series. Two estimated side
  ports at Z190 meet the existing water cores at Y44 for the feed to the
  EGR cooler and the return from the heater.
  The pipe ends, inferred flow direction and carrier are unsuitable as
  service or fabrication references.

### BMM photo check — charge return and coolant package

In the owner's rear views (+Y), the black timing cover is to the right
(−X). The open charge inlet sits at that end of the intake casting. The
large corrugated duct at the gearbox end serves the compressor inlet.
The vehicle-side charge hose is missing in the loose-engine photographs.
Its path around the timing cover and the placement of the heat exchangers
are estimates. The cooler outlet, open flap, EGR mixing point and successive
runner mouths now follow increasing X. V157 has a separate visible motor
and connector. The EGR return crosses to the relocated mixing point.
The graph shows connectivity, with schematic bends and valve gating.
It does not predict flow rates.

Coolant layout follows the BMM head flange, sender and thermostat service
references in the parts catalogue. All dimensions, gallery paths, brackets
and hose bends are estimated. A drilled connection below the tandem pump
joins the head flange. The lower radiator hose and bypass meet the open
thermostat at the cast neck. Local drillings continue to the existing
belt-driven water pump. The coolant radiator has its own headers and tubes,
separate from the charge cooler. The expansion tank is vented through the upper
hose and cover pipe. The lower hose receives the expansion tank return.
The bypass and lower hose have open branches for the oil cooler. Complete
internal jackets, thermostat motion, hydraulics and heat transfer remain
outside the model.

The [BMM service illustration](https://workshop-manuals.com/skoda/octavia-mk2/images/octavia-mk2-2060.png)
identifies the cooler hose (10), rigid pipe (11), V157 hose (12) and
combined G31/G42 with sealing ring (6–7). These follow the same continuous
bore as the particle path. The probe enters the upper straight radially.
Joint stations, fastening design and sensor clocking are estimated. Each
hose-to-pipe joint has a band and a separate rounded face seal. The
estimated 2 × 2 mm groove spans both ends equally, leaving 0.5 mm of
wall on each side and the full 38 mm bore open. This illustrates the
assembled seal without simulating compression. The groove design and
seal count are unverified. The [cooler removal procedure](https://workshop-manuals.com/skoda/octavia-mk2/drive_unit/engine_2.0/103_kw_tdi_pd_2.0/100_kw_tdi_pd/exhaust_turbocharger_g-charger/charge-air_system_with_exhaust_gas_turbocharger_part_2/removing_and_installing_charge_air_cooler/sticky-snack.php)
references push-fit connections. The cold outlet and V157 inlet use the
same estimated coupling profile here. The service plate identifies the
hoses but does not establish identical hardware at both ends.

Each receiver extends 17 mm towards −X. Its two side windows admit the
legs of a removable 2 mm wire clip into the hose spigot groove. A radial
seal sits between the clip and the stop face, separate from the face
seals at the rigid pipe. Tests check the unobstructed 38 mm bore, contact
on both sides of the seal, interference with the clip during attempted
withdrawal and clearance at three withdrawal positions without the clip.
Spring deflection, release force and seal deformation are not simulated.

The service overview groups the turbo connection at position 14.
The [Octavia BMM parts listing](https://www.lllparts.co.uk/product/3c0145828k/pressure-hose-3c0145828k)
resolves three separate components. Catalogue numbers below refer to
that parts diagram, independently of the workshop illustration.

| Position | Reference | Model |
| --- | --- | --- |
| 7 | 3C0 145 828 K | Compressor hose, `compressor_hose` and `compressor_ferrule` |
| 6 | 3C0 145 840 C | Rigid duct, `charge_pipe_hot` |
| 4 | 3C0 145 832 D | Inlet elbow, `inlet_hose` |

The [pressure pipe listing](https://cbdily.cz/produkt/trubka-tlakova-3c0145840c-skoda-original-11092927)
and [Volkswagen hose listing](https://www.volkswagen-classic-parts.com/catalog/en_global/part/3C0145832D)
support BMM applicability. The references are engine-code matches.

### Compressor elbow and upper pressure pipe, Octavia II 2009 BMM 4×4

[Škoda Parts](https://www.skoda-parts.com/spare-part/3c0145828k-pressure-hose-germany-21511.html)
lists 3C0 145 828 K for the 103 kW BMM 4×4 from November 2008 to May 2010.
The [BMM workshop overview](https://workshop-manuals.com/skoda/octavia-mk2/drive_unit/engine_2.0/103_kw_tdi_pd_2.0/100_kw_tdi_pd/exhaust_turbocharger_g-charger/charge-air_system_with_exhaust_gas_turbocharger_part_2/removing_and_installing_parts_of_the_charge_air_cooling_for_engine_with_engine_identification_characters_bmm/navigation-snack.php)
identifies the hose from the turbocharger as item 14. The owner's three
photographs show a short red elbow with a metal insert, a clamped rubber
end and a descending, angled compressor socket. These supersede the
previous assumption of a vertical nipple and a clip below the gearbox.
The references do not locate the shaft in engine coordinates. Keep the
existing rotor, exhaust flange and oil connections in place.

The casting sweeps to a face at (107.5, 217, 126.05) mm. The wire lock
and radial seal use the same inclined axis as the removable metal insert.
The distance along the curved bore from the socket face to the rigid
pipe mouth is 99.26 mm. This excludes
the overlap of the fittings. The 17 mm insert and 24 mm cuff overlap
give about 140 mm overall along the centreline. These are reconstructed
dimensions, not production measurements. The minimum bore remains 38 mm.

The [oblique OE view](https://i.ebayimg.com/images/g/yTgAAOSwc-dkFITb/s-l1200.jpg)
and [opposite view](https://i.ebayimg.com/images/g/-xwAAOSw7yVhFhlN/s-l1200.jpg)
guide the widened body, projecting eyes and two-hole tab of 3C0 145 840 C.
The cuff points towards +X. The pipe climbs over the bell inboard of the
selector and drops ahead of the clutch bleeder. See the [station and seat
table](bmm-datums.md#bmm-44-static-packaging-and-3c0145840c-attachment-study).
The hot bore, clips, collars and flow samples use the same joint coordinates.

`test_hot_run_reserves_estimated_transmission_space` uses three provisional
cylinders along +X, measured from the engine end face at X=199 mm.
They are layout checks only and are excluded from the exported assembly.

| Volume | X span (mm) | Centre Y, Z (mm) | Radius (mm) |
| --- | --- | --- | --- |
| Bellhousing around the 144 mm radius ring gear | 199–349 | 0, 0 | 174 |
| Gear case | 349–549 | 0, 0 | 151 |
| Differential | 199–444 | 115, −42 | 100 |

The check requires at least 5 mm from each volume to the three hot
sections and their retainers. Other circuits, ground clearance, driveline
motion, driveshafts and vehicle-specific fit are outside this check.
The compressor clip and seal now sit above the gearbox centreline.

The original gauge-only pass identified potential conflicts with both
filters and the oil feed. Retain these cylinders as routing regression
checks. The actual assembly audit now includes the separate 02Q solids.

The oil cooler has separate top and plug seals, `cooler_seal` and
`cooler_plug_seal`. The pressure pipe face seal uses `cooler_face_seal`
in assembly coordinates. The export checks independently verify the
bounds of the three seals and the oil cap stem seal in GLB and the viewer.

## Octavia A5 02Q 4×4 exterior

The five owner photographs show the engine face, differential side,
outboard end, starter side and top. The crank centre and X=199 block
face set the reference frame. The image of the open bell establishes
the axle offset relative to the ring gear. The opposite view locates
the three cover lobes, plug and output flange. Side and top views guide
the selector, bleed fitting and upper mount. All casting dimensions,
holes, fasteners and the estimated axle centre (Y=200, Z=−32) are
visual approximations. The two dowel seats use the existing block model.
There is no measured bolt pattern or vehicle installation drawing.

The 146 mm inner radius encloses the 144 mm starter ring. The split is
at X=315 and the outboard cover ends at X=496. The model includes the
bevel drive register visible on the donor gearbox. The later [4×4 assembly](octavia-4x4.md) adds the clutch and gearing, replaces the right shaft envelope and connects the moving front and rear outputs. Static envelope solids do not predict mass.

The turbo oil feed crosses at Z=210 and drops at Y=−216.
The airbox moves by (+60, −12, 0) and the
fuel canister by (+112, 0, 0) with their connected lines. The selector
clears the inlet duct by 7.50 mm. These are nominal model clearances,
without mount travel, manufacturing tolerances or bodywork.

### Underbody evidence and limits of the current layout

The additional underbody photograph has no verified engine or driveline
identifier. Its central flex joint and threaded probe belong to the exhaust.
The image does not locate the two charge pipes relative to the 02Q.
Use the upper route based on the mounted BMM service view below.
The subframe and right shaft are estimates. Do not infer vehicle ground
clearance from the projected road plane.

The [BMM turbo removal procedure](https://workshop-manuals.com/skoda/octavia-mk2/drive_unit/engine_2.0/103_kw_tdi_pd_2.0/100_kw_tdi_pd/exhaust_turbocharger_g-charger/charge-air_system_with_exhaust_gas_turbocharger_part_2/removing_and_installing_exhaust_gas_turbocharger_for_engine_with_engine_identification_characters_bmm/)
distinguishes the right flange shaft of the angle gearbox on 4×4 cars.
A vertical pipe at Y=195 crossed the projected axle centreline at
Y=200, Z=−32. A separate test now reserves a radius of 30 mm from
X=−181 to X=199. This is an estimated static corridor. It cannot validate
the bevel drive, CV joints, steering or suspension travel.

Before using these envelopes to place new assemblies, verify the following
against measured BMM and 02Q references in a common coordinate frame.

* Locate the gearbox mating plane independently of the sump rail length.
  The current X=199 is half the estimated 398 mm rail length. The gearbox
  dowel centres and their offsets from the crank axis are also estimates.
* Check crank-to-deck height, cylinder pitch, sump contour and axle offset.
  The casting profile originally used related BMP images for visual cues.
* Measure the installed angle drive, subframe and exhaust, then locate the
  pipe mounting eyes and both cooler ports. A view from below alone cannot
  distinguish a pipe above the gearbox from one hidden behind it.

### Evidence for future reconstructions

1. Identify the [vehicle](https://github.com/ZAYEC77/skoda-octavia-history/blob/main/docs/vehicle.md)
   first. Check engine code, build date, drive, gearbox code and PR codes
   against the vehicle label and VIN-filtered Škoda parts catalogue. Record
   the catalogue plate, item, variant and supersession. Part number alone
   does not locate a component in space.
2. Prefer the matching Škoda workshop procedure and mounted detail views.
   Use the [Octavia BMM plate S21-0120](https://workshop-manuals.com/skoda/octavia-mk2/images/octavia-mk2-2060.png)
   for circuit identity, the three item-13 fasteners and connector types.
   Both pipes are labelled 11. Trace from 14 at the compressor. Do not
   scale an exploded drawing or transpose its numbers to a parts catalogue.
3. When the target view is absent, identify the donor explicitly. The
   [SEAT Altea BMM turbo removal procedure](https://workshop-manuals.com/seat/altea/exhaust_turbocharger_g_charger/4_cylinder_tdi_diesel_engine_with_pump_injector_unit_2_0_lit/exhaust_gas_turbocharger_removing_and_installing/)
   shows [A10-10211](https://workshop-manuals.com/seat/altea/assets/e838068cafd9a48fe6c0b08a817cc412395469a516bb8d9fe395296aabc59d3d.png)
   after battery tray removal. Identify the shift turret below the pipe,
   wiring clip 1, bolts 2 and 3 and turbo connection 4. From below,
   [A21-0337](https://workshop-manuals.com/seat/altea/assets/78450867bf270813049cdc8cdbb8da7ccc5acd0d57c339cc0c5cde15ec8ff9c4.png)
   shows the lower bolt 1 and cooler coupling 2. This supports topology.
   Exact 1Z 4×4 bosses, cable paths and tray clearance remain unverified.
4. Use opposite photographs of a marked original part for contour and
   handedness. Prefer calibrated mounted views from above and the left
   wheel arch for positioning. Register the crank axis, bell mating plane
   and drive flange first. Log measured lengths separately from estimates.
   Preserve evidence links and uncertainty in the part mapping and datums.
5. Validate a change against the actual castings, neighbouring pipes,
   intended contact faces, through holes, STEP round trips and the full
   collision report. A clear static route cannot establish factory fit.

### Catalog assembly

The reference vehicle is the left-hand drive Octavia II BMM with manual
02Q 4×4. The crank frame uses millimetres, +X toward the gearbox, +Y toward
the bulkhead and +Z up. Check each part's `mapping_note` in
[the catalog](../specs/bmm-parts.json) where available for the scope of its representation.

| Coverage | Quantity | Interpretation |
| --- | ---: | --- |
| Catalog entries | 340 | 261 represented and 79 partial, all selectable |
| Distinct templates | 427 | One STEP file each, including integrated features shared by several entries |
| Installed instances | 740 | Engine and vehicle context in the 02Q STEP and GLB |
| Detached studies | 4 | One ATF cooler, fuel-fired heater and two hoses |
| Clearance audit | 744 | Installed instances plus the four studies |

The [BMM fitting locations](https://workshop-manuals.com/skoda/octavia-mk2/drive_unit/engine_2.0/103_kw_tdi_pd_2.0/100_kw_tdi_pd/fuel_preparation_system_diesel_injection/repairing_diesel_direct_injection_system/fitting_locations_for_engine_with_engine_identification_characters_bmm_overview/)
guide assignment of the fuel temperature sender, glow electronics and
relays. The [Octavia twin-fan photograph](https://www.autoparts-24.com/item/A_0071_MKP62217/)
guides the offset pair of fan rings and motor supports. The blade sections,
diameters, fixing pads and fan controller envelope are estimates.
The charge cooler and radiator move together by 76 mm toward the vehicle
front to make space behind the fans. Their new estimated Y stations are
−376 and −333 mm. Verify the front panel, condenser and bumper envelope
on the actual car before interpreting these stations as physical clearances.

Only the service interfaces and external envelopes of many electrical parts
are modeled. The G450 branch, bulkhead plugs and ECU trunk do not specify
a complete wiring harness. The G70 connector faces inboard to clear the
heater return. Injector springs, fan blades, pump interiors
and the vehicle-side sensors use schematic or static geometry where the
catalog does not establish motion. Body equipment positions, especially the
rear lift pump, return cooler, pedal sensors and dashboard, are illustrative.
No body fixture measurements or VIN equipment list are implied.

The parts drawer can focus or isolate these objects. `remote.053` describes
an automatic transmission cooler. `remote.054` and `cooling.018` describe a
possible heater installation. These studies are available in the viewer and
as component STEP files. They stay out of the assembled 02Q exports.
An integrated feature can select the same body as another catalog item.

Run `python models/build.py` and `python scripts/verify_exports.py` to check
catalog keys, STEP imports, node identity, scale, orientation and position.
Then run the sampled interference audit in the README. Matching the export
and finding no solid overlap would still leave appearance, connector pinout
and mounting dimensions to be verified against the vehicle.


#### Local inspection on the 93197c7 base

The previous catalog had 90 unlinked rows. The new assembly implements
those entries in six service modules. The first interference check found
overlap between G70 and the heater return, between the fan support pads
and radiator crimps, and at the tank-to-filter line bends. Clocking the
sensor, moving it onto the straight duct section, centring the pads in
crimp gaps and offsetting the fuel lines resolved those local intersections.
At that revision the G70 clamp touched the intake duct and had a
3.45 mm modeled gap to the former heater return. Reproduce the fit checks with
`python -m pytest -q tests/test_catalog_assembly.py`. Inspect the fan pack
from the engine side and the starter from the gearbox end. Local checks
do not replace the complete CI sweep, export checks or vehicle measurements.

The original trial spring can on the accessory tensioner intersected the
front crankcase rib by 146.15 mm³. The revised estimated pack has Ø14 mm
outer ribs and sits 2.5 mm outboard of the arm centreline toward −Y. The
local solid check measured contact with the arm, 3.01 mm to the block and
0.67 mm to the alternator casting. These are modeled static clearances.
The real spring housing and its working travel need measurements.

For the tandem pump, the first inner M8 counterbore cut through the
Ø18 mm feed-port land. The corrected study uses a through ear reaching
the cover face, with the axis 2 mm farther toward +Y. The cylinder head,
pressed gasket and housing use the same four estimated fixing stations
as the screws. The fuel ports and hose seats stay at the prior datums.
Verify this ear and bolt reach on an original pump before using them as
reference dimensions.

## BMM 02Q 4×4 service interfaces, 2026-12-25

The following revisions start from `b539cf3`. The inventory above includes
the new solids. A represented row has identifiable geometry at catalog
level. It can still have estimated dimensions and an unconfirmed supplier.
The measured fit checks in the tests concern CAD geometry only.

### DPF section, pressure ports and sensor wiring

[Škoda diagram S26-0297](https://workshop-manuals.com/skoda/octavia-mk2/images/octavia-mk2-2118.png)
shows a common pressure pipe support (2), the combined front pipe and
filter (7), probes on opposite sides (6, 8) and the front double sleeve (10).
The former blind ports at Z127 and Z38 now open to chambers on opposite
sides of a sectional wall-flow monolith. Its cell pitch is enlarged to
show alternate plugged ends. The filter diameter, gas chamber sections,
stay folds, clamp dimensions and positions are estimates. The flex section
is static. The centre exhaust, its hangers and the differential pressure
response are omitted.

The [removal procedure](https://workshop-manuals.com/skoda/octavia-mk2/drive_unit/engine_2.0/103_kw_tdi_pd_2.0/100_kw_tdi_pd/exhaust_system/removing_and_installing_parts_of_the_exhaust_system/removing_and_installing_pre-exhaust_pipe_with_diesel_particle_filter/)
identifies the G495, G448 and G39 plugs together. Three leads run to
separate positions on the partition carrier. Their order on the modeled
rail and exact fastening routes are estimates. A first G495 route passed
through the front bellows. The revised bend crosses above the flex pipe.
At the optional heater feed the wire stays at Y = 435 until Z = 163.
Modeled clearances to the feed and return are 10.75 and 34.75 mm.
These values are estimates for packaging, without vehicle measurements.
See `tests/test_exhaust_details.py` for the socket, stay, passage and lead
checks.

### Wheel drives

The [GSP replacement catalog](https://www.gspglobal.com/SITEDATA/CATALOG/GSP%20PREMIUM%20DRIVE%20SHAFTS%20CATALOGUE%202026.pdf#page=215)
lists both front and rear drives for the six-speed Octavia estate 4WD BMM.
The [4×4 study](octavia-4x4.md) preserves the right 601 mm envelope,
36 spline lands and 59.5 mm seal land. The front output flange locations
follow the track and replacement drives at an estimated 45 mm hub drop.
Six socket screws share each front flange pattern. Four moving straps
seat on each front pair of boots. The torsional response, installed plunge
and suspension travel remain unknown. See the vehicle packaging and AWD
tests for the length, fastener and journal checks.

### Clean air and brake servo

The [BMM air filter diagram](https://workshop-manuals.com/skoda/octavia-mk2/drive_unit/engine_2.0/103_kw_tdi_pd_2.0/100_kw_tdi_pd/fuel_preparation_system_diesel_injection/repairing_diesel_direct_injection_system/removing_and_installing_air_filter_for_engine_with_engine_identification_characters_bmm/)
identifies G70 at the clean-air outlet. The [074 906 461 B photo](https://shop.ahw-shop.de/original-vw-luftmassenmesser-luftmassensensor-luftmengenmesser-luftfilter-074906461b)
informs the steps, screw ears and electrical head. The blade now enters
the bore through a keyed duct opening. Its sampling window faces the
stream. The booster line has a stepped cuff around a drilled spigot
leading to the vacuum chamber. The cuff, chamber and sensor dimensions
are estimates. See `tests/test_catalog_assembly.py`.

### BMM coolant distributor, remote heater and expansion vent

The [engine layout S19-0301](https://workshop-manuals.com/skoda/octavia-mk2/images/octavia-mk2-1968.png)
and the [coolant schematic S19-0302](https://workshop-manuals.com/skoda/octavia-mk2/images/octavia-mk2-1969.png)
were checked on 2026-12-25 for BMM with a manual gearbox and no auxiliary
heater. Items 1–2 show the upper bleed pipe attached to the cylinder head
cover. The new pipe runs across its radiator side on two drilled clips.
The expansion hose fits a sleeve at the timing end. The other end turns
down to an open distributor on the upper radiator hose. The former extra
radiator tank nipple has been removed. The cover bosses have blind holes.

G83 now projects into the lower hose at the regulator end. The seal
(item 17) fits the groove under the sensor shoulder. Its original mesh key
`upper_pipe_seal` is kept for compatibility. The oil cooler hoses now open
through the bypass and lower hose walls. In the old assembly, Ø11.9 mm
test cylinders at those takeoffs overlapped the hose walls by 375.55 and
344.23 mm³ respectively.

The coolant leaving the EGR cooler passes through the cabin heat exchanger
before returning to the engine. Both hose reducers and the core nipples
are open. This replaces the direct return from EGR to the block and the
two closed heater saddles near the radiator. The cooler feed and heater
return still use estimated jacket drillings. The modeled coolant passages in both
heat exchangers illustrate connectivity. Internal plate geometry, flow,
pressure, actual hose profiles, insertion depths, clip positions, screw
count and firewall location remain unverified.

The [Octavia 1K0819031B donor photo](https://shop.euroimpex.lt/en/p/1k0819031b-skoda-octavia-2007-heater-radiator-heater-matrix-P458523)
checked on 2026-12-25 shows a single-sided pair of bent necks and a flat
matrix. The two-pass layout, internal divider, fourteen schematic channels
and installed clocking are estimates. The donor does not prove applicability
to this specific VIN.

### Fuel filter, G81 and the 4×4 return circuit

The selected 1K0 127 400 K housing uses the [MANN PU 936/1 x](https://www.mann-filter.com/uk-en/catalogue/search-results/product.html/pu936/1x_mann-filter.html) reference cartridge. Its published 84 mm OD, 19 mm bore and 116 mm total height replace the previous 84/26/120 mm envelope. The height includes the projecting upper lip. The carrier now supports the cartridge at the canister floor and the lid registers in the bore. The pleats fit between the end plates. A separate clear return passage and a compressed annular seal are integrated into the lid mesh.

The Octavia II 103 kW PD manual shows the [four hoses and G81 fitting in S20-0318](https://workshop-manuals.com/skoda/octavia-mk2/drive_unit/engine_2.0/103_kw_tdi_pd_2.0/100_kw_tdi_pd/fuel_supply_gas_operation/removing_and_installing_parts_of_the_fuel_supply_system/removing_and_installing_fuel_filter/), [4×4 tank plumbing in S20-0227](https://workshop-manuals.com/skoda/octavia-mk2/drive_unit/engine_2.0/103_kw_tdi_pd_2.0/100_kw_tdi_pd/fuel_supply_gas_operation/removing_and_installing_parts_of_the_fuel_supply_system/fuel_tank_with_component_parts_for_vehicles_with_four-wheel_drive/) and [underfloor cooler in S20-0225](https://workshop-manuals.com/skoda/octavia-mk2/drive_unit/engine_2.0/103_kw_tdi_pd_2.0/100_kw_tdi_pd/fuel_supply_gas_operation/removing_and_installing_parts_of_the_fuel_supply_system/removing_and_installing_fuel_cooler/). Both old solid lines used to cross the cooler. The hollow supply bypasses it. The return runs through two same-end unions with an estimated U-shaped liner attributed to the return line. The G81 probe reaches through the return wall upstream of the filter. The viewer samples both vehicle lines from the CAD bends when their meshes are visible. Flow markers stop on opposite sides of the media.

The reference does not establish the VIN-specific housing. The lift unit, bracket holes, locking ring, filter lid and seal section, cartridge internals, hose paths, cooler dimensions, sender depth and body coordinates remain estimates. The preheating valve uses a fixed through-return state. No filtration, heat transfer, lift pump hydraulics, fuel level or saddle-tank transfer is simulated. See `tests/test_fuel_installation.py` for contact, passage and overlay checks.

### Піддон, корпус фільтра та теплообмінник

В [інструкції для 2.0 PD](https://workshop-manuals.com/skoda/octavia-mk2/drive_unit/engine_2.0/103_kw_tdi_pd_2.0/100_kw_tdi_pd/engine_lubrication/removing_and_installing_parts_of_the_lubrication_system/removing_and_installing_oil_pan/)
рисунки S17-0160 і S17-0124 показують 20 гвинтів до блока і замкнений
валик герметика з внутрішнього боку отворів. Розмір 2–3 мм стосується
нанесення герметика. Для змонтованого піддона прийнято орієнтовний
переріз 2,4 × 1 мм із заокругленими краями. На коротких стінках блока
додано опорні смуги під валик. Усередині переглядача збережено старий
ключ `oil_sump_gasket` для сумісності з каталогом.

Окремо для стику з КПП використано [схему N34-11723 для 02Q, позиція 5](https://workshop-manuals.com/skoda/octavia-mk2/power_transmission/gearbox_02q/gearbox_mechanicsoperation_constructiondiff./removing_and_installing_the_gearbox/installing_gearbox_front-wheel_drive_and_four-wheel_drive_%28octavia_ii_and_superb_ii%29/tightening_torques/).
У загальній ілюстрації піддона стрілками показані три нижні точки.
Для цієї коробки таблиця задає два нижні гвинти M10 × 50.
Оцінкові осі нижніх бобишок у площині YZ скориговано до (−35, −170)
і (73, −160) мм, щоб залишити доступ до вертикальних гвинтів.
Опорна площина головок має X = 239 мм. У моделі стрижні заходять
у піддон на 10 мм з радіальним зазором 0,15 мм. Ці розміри
потрібно перевірити на литві. Різьбу не моделювали.

За [рисунками S17-0162 і S17-0163](https://workshop-manuals.com/skoda/octavia-mk2/drive_unit/engine_2.0/103_kw_tdi_pd_2.0/100_kw_tdi_pd/engine_lubrication/removing_and_installing_parts_of_the_lubrication_system/disassembling_and_assembling_oil_filter_holder/)
верхні отвори корпуса фільтра суміщено з бобишками блока. Раніше
їхні осі потрапляли у вибірки на площині стику. Між блоком та
корпусом встановлено одну профільну прокладку з чотирма отворами
кріплення. У кришки є перфорований стрижень і два кільця на різних
висотах. Верхнє ущільнення теплообмінника огинає фіксатори,
нижнє прилягає до фланця довгої пробки. Канали мастила і рідини
проходять окремо. Геометрія внутрішніх каналів показує зв’язок
патрубків і не відтворює пакет пластин у розрізі. Гідравліку
та роботу фільтра не перевіряли.

Вертикальний канал чистої оливи заглиблено на 1 мм за нижню
твірну поперечного отвору. Це оцінковий припуск для моделі.
Попередній дотик порушував орієнтацію поверхні в імпортованому STEP.
Тест після повторного імпорту перевіряє цілісність корпуса, об’єм
і прохідність обох отворів.

Перевірки монтажу наведені в `tests/test_oil_installation.py`.

### Посадка напрямної щупа в блоці BMM

[Каталог Octavia II 2009](https://oemwolf.com/skoda/czech_republic/octavia/2009_for_vins_from_1z_9_000_001/engine/oil_pump_filter_and_cooler_page_2.html) відносить 03G103634AF до BMM з PR D7N. [Опис ECS](https://www.ecstuning.com/b-genuine-volkswagen-audi-parts/oil-dipstick-tube/03g103634af/) вказує на ущільнення в блоці. За [фото напрямної](https://assets.ecstuning.com/product_library/606331_x800.jpg) та [виглядом передньої стінки](https://www.ekodiely.sk/galeria/produkty/max/2022/11/22/90340712826-1669128558.jpg) відтворено бурт, вигини й опорне вушко. Посадка в моделі оцінкова. Центр гнізда (4, −110,2, −20) мм, напрямок (0, 0,38, −1), центр вушка (4, −106,5, 52) мм. У піддон через цей канал заходить лише стрижень. Кріпильного болта вушка немає.

Для пластикового щупа 03G115611Q у каталозі є позначення BMM, але запис має інший PR-код MS9. Потрібна звірка за VIN. Як орієнтир прийнято загальну довжину [аналога TOPRAN 116 560](https://www.autoersatzteile.de/oen-03g115611q) 616 мм уздовж осі від кінця щупа на Z = −164 мм до верху ручки. Точну форму стрижня та відмітки MIN/MAX за цими даними встановити неможливо.

### BMM rear gas path, casting and return revision

The supplied bare-head view locates both sets of ports on the same face.
Use the assembled rear view for the plenum above the exhaust log, the
compressor on the timing side, the elevated VNT can and the transverse cooler
below the turbo. Preserve the head port wires, studs and turbo core axis.
Machine the enlarged exhaust roots back to the collector end planes before
cutting the EGR take-off.

Cross-check the [BMM vacuum diagram](https://workshop-manuals.com/skoda/octavia-mk2/drive_unit/engine_2.0/103_kw_tdi_pd_2.0/100_kw_tdi_pd/exhaust_turbocharger_g-charger/charge-air_system_with_exhaust_gas_turbocharger_part_1/connection_diagram_for_vacuum_hoses_for_engine_with_engine_identification_characters_bmm/)
for actuator connections and the [Octavia II BMM cooler listing](https://www.mototech.sk/Chladic-vedenia-spalin-OCTAVIA-II-2-0-BMM-03G131512AP-d400.htm)
for part identification. Neither provides measured installation coordinates.
The 11/8 mm OD/ID return, R11 bends, Y155 riser, bellows stations,
compressor sections and valve drillings are CAD estimates. The short valve
body still limits the return diameter. Verify against a measured cooler
outlet and installed mixing housing before treating them as production data.
Run tests/test_rear_gas_fit.py for seal seating, lumen and nearby components.

### BMM N18 mixer and V338 exterior

[Octavia II BMM intake overview, item 8](https://workshop-manuals.com/skoda/octavia-mk2/drive_unit/engine_2.0/103_kw_tdi_pd_2.0/100_kw_tdi_pd/fuel_preparation_system_diesel_injection/repairing_diesel_direct_injection_system/intake_manifold_summary_of_components_for_engine_with_engine_identification_characters_bmm/)
groups N18, G212 and V338. Check the [BMM EGR service view](https://workshop-manuals.com/skoda/octavia-mk2/drive_unit/engine_2.0/103_kw_tdi_pd_2.0/100_kw_tdi_pd/exhaust_system/exhaust_gas_recirculation_system/removing_and_installing_parts_of_the_exhaust_gas_recirculation_system_for_engine_with_engine_identification_characters_bmm/)
alongside the supplied installed rear photo. Parts photos of 03G131502B
serve as visual analogues for the offset can, gear housing and connector.
Retain the catalog reference 03G131501N pending VIN verification.

Split the inlet end of the casting at the first runner, maintaining the
original gas passages. V157 seats against N18 at X −155 mm. The four
captive screw axes follow the existing modeled flange. The register at
Y 158 mm supports the rear cover. These datums, screw count, 26 × 32 mm
motor can and plug orientation are estimates. The cover includes the
sensor envelope. Internal gearing, wiring and measured valve travel remain
unresolved. Check test_n18_mixer_and_drive_contacts after changing any face.

### Upper bay, owner photographs of 28 December 2026

Viewed from the radiator, timing is left and gearbox is right in the photos.
The wide shot locates the filter forward of the battery and the E-box
outboard. The close view identifies Bosch S5 008. Use the
[Bosch catalog](https://www.boschaftermarket.com/xrm/media/images/country_specific/ru/downloads_14/xx_pdfs_39/bosch_battery_catalog.pdf#page=58)
for 278 × 175 × 190 mm. The modeled tray, terminals, handle, orientation
and offsets are estimates. The tray rests at Z202 above the transmission
mount envelope. The battery cables and body-side support are unresolved.
The two blue caps are separate. Only the washer neck and lid are visible,
so the buried reservoir and tube bends remain provisional.

The two clip stations carry three lines. Keep the expansion bleed at the
top and the two diesel runs below. Their functions follow the existing
model. The photo alone does not establish flow direction. G81 is clocked
down for clearance. The MAF probe retains its previously tested axis.
Air intake box lid recesses, grille snorkel rise and throat, cover skirt,
VNT rings, tandem ribs, regulator socket and filter cap use visual proportions.
Hidden mounting holes, duct cross sections and relative heights need
physical measurements. Preserve the rotation and suspension audits after
moving the airbox, electrical carrier or washer reservoir.
