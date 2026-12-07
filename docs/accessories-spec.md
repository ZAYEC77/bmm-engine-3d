# v0.13 — Engine accessories
Baseline 91e4f36e, CI #73 success, owner accepted 139/0/49 and 256 tests +199 subtests. Owner hold lifted. Target 163 = 139 +24 physical bodies. This is an educational reconstruction of an AC-equipped Octavia II BMM configuration, not VIN-confirmed equipment.

## Evidence and uncertainty
- BMM air cleaner service: https://workshop-manuals.com/skoda/octavia-mk2/drive_unit/engine_2.0/103_kw_tdi_pd_2.0/100_kw_tdi_pd/fuel_preparation_system_diesel_injection/repairing_diesel_direct_injection_system/removing_and_installing_air_filter_for_engine_with_engine_identification_characters_bmm/ — high confidence separate housing and element.
- BMM tandem pump service: https://workshop-manuals.com/skoda/octavia-mk2/drive_unit/engine_2.0/103_kw_tdi_pd_2.0/100_kw_tdi_pd/fuel_supply_gas_operation/removing_and_installing_parts_of_the_fuel_supply_system/removing_and_installing_tandem_pump_vehicles_with_engine_identification_characters_bmm/ — high confidence pump architecture, internal geometry not verified.
- BMM vacuum routing: https://workshop-manuals.com/skoda/octavia-mk2/drive_unit/engine_2.0/103_kw_tdi_pd_2.0/100_kw_tdi_pd/exhaust_turbocharger_g-charger/charge-air_system_with_exhaust_gas_turbocharger_part_1/connection_diagram_for_vacuum_hoses_for_engine_with_engine_identification_characters_bmm/ — high confidence tandem pump and vacuum circuit.
- Engine removal and accessory interfaces: https://workshop-manuals.com/skoda/octavia-mk2/drive_unit/engine_2.0/103_kw_tdi_pd_2.0/100_kw_tdi_pd/engine_assycylinder_blockcrankcase/removing_and_installing_engine/removing_engine/ — shared engine-family service instructions, confirms alternator and AC compressor removal; exact BMM bracket geometry not verified.
- BMM belt damper service: https://workshop-manuals.com/skoda/octavia-mk2/drive_unit/engine_2.0/103_kw_tdi_pd_2.0/100_kw_tdi_pd/enginecrankshaft_group_pistons/disassembling_and_assembling_engine/removing_and_installing_toothed_belt_for_engine_with_engine_identification_characters_bmm/
- BMM applicable tensioner listing: https://www.skoda-parts.com/catalog/octavia-2/spare-parts/engine/pulleys-timing-kits-belts-and-chains/pulleys-and-tensioners-33.html — medium confidence replacement architecture; exact variant and part number not established.
Before each stage confirm BMM-specific part numbers and architecture where available, recording URL/confidence. Do not infer VIN fitment from generic photos. Fuel filter and valve cover/PCV packaging provisional until their stage-specific evidence check. All geometry seeds below estimated. Existing oil filter cartridge and PD injectors retained; no duplicate components.

## Exact target BOM and stages
| Stage | ID | Estimated geometry seed |
|---|---|---|
| dev.1 | accessory_crank_damper_hub | coaxial hub Ø75×24, keyed schematic interface |
| dev.1 | accessory_crank_damper_ring | Ø145×24 grooved outer ring |
| dev.1 | accessory_crank_damper_elastomer | annular bonded envelope between hub/ring, no material overlap |
| dev.2 | accessory_mount_bracket | one connected ribbed bracket, 8–12 mm webs |
| dev.2 | alternator_housing | Ø130×125 vented envelope, mounting ears |
| dev.2 | alternator_rotor | Ø80×85 rotor with integral shaft |
| dev.2 | alternator_pulley | Ø55×25 grooved pulley, schematic overrunning interface |
| dev.2 | ac_compressor_housing | Ø115×150 with mounting ears and ports |
| dev.2 | ac_compressor_pulley | Ø110×25 with integral shaft, schematic compressor internals |
| dev.3 | accessory_tensioner_arm | connected pivot and arm, ~70 mm reach |
| dev.3 | accessory_tensioner_roller | Ø65×25 smooth roller |
| dev.3 | accessory_belt | one closed ribbed solid, nominal 6 ribs, pitch 3.56 mm, thickness 4.5 mm |
| dev.4 | air_filter_box | hollow 280×190×100 lower housing |
| dev.4 | air_filter_lid | removable hollow lid ~280×190×45 |
| dev.4 | air_filter_element | pleated envelope ~250×160×45 |
| dev.4 | air_filter_to_turbo_duct | hollow OD65/ID59 with MAF envelope and transition to existing Ø42 inlet |
| dev.5 | tandem_pump_housing | ~105×85×55, integrated ports |
| dev.5 | tandem_pump_drive | integral schematic shaft/coupling, cam-driven |
| dev.5 | fuel_filter_housing | Ø85×135 hollow housing, integral lid/ports envelope |
| dev.5 | fuel_supply_line | hollow OD10/ID6 routed filter to pump |
| dev.5 | fuel_return_line | hollow OD10/ID6 return to filter, external boundaries conceptual |
| dev.6 | valve_cover | hollow 380×132×55 shell, integrated breather and filler neck |
| dev.6 | oil_filler_cap | Ø45 removable cap |
| dev.6 | crankcase_breather_hose | hollow OD24/ID18 cover to clean-air duct |

Cumulative BOM: dev.1 142; dev.2 148; dev.3 151; dev.4 155; dev.5 160; dev.6 163. No additional mechanical components for flow overlays or test envelopes. No A/C refrigerant circuit, fuel tank, wiring, complete alternator stator or compressor internals, separate fasteners, alternator freewheel mechanism or calibrated PCV. Revise BOM before implementation if source evidence contradicts architecture.

## Packaging / implementation
X crank axis; Y lateral; Z up. Existing timing plane X=-213 and oil drive X=-237, so do not place accessory damper over these bodies. Inspect actual crank end and all installed ducts before choosing an outboard X plane; initial estimated seed X=-270, subject to real mounting and full collision checks. Extend existing crank shaft only if required, preserving crank pose and bearing fit; damper hub/ring/elastomer rotate together with crank. No floating parts or fake mounting. Alternator/AC axes parallel X, initial Y/Z seeds (+130,+80) and (+130,-65) respectively; actual bracket and clearances determine final positions. Keep filter and charge hoses clear, including existing remote intercooler. Determine belt path from actual pulley pitch radii; use tangent straight/arc segments and smooth backside contact at tensioner, check closure, width and ribs. Angular speed proportional to crank effective radius / each driven pitch radius, with signed wrap direction. No claim of actual freewheel or slip simulation. Belt has longitudinal ribs, not timing teeth; rigid closed envelope is acceptable if material motion illustrated separately. Verify pulley mounts, alignment, speed ratios, conservative rotating envelopes and dynamic audit.
Air cleaner is remote schematic vehicle installation, near compressor inlet only after checking existing hot duct and EGR. Actual open ports and connected hollow duct, sealed element perimeter, no airflow/filtration simulation. Tandem pump at cam end opposite timing, coupled at cam speed; verify end interface, housing clearance, avoid intake flap. Fuel filter location remote and estimated; distinguish open system boundaries from physical tube connections. No claim of complete vacuum/fuel hydraulic system. Valve cover must clear full valve/PD motion and overhead EGR; use solid/ghost/hide controls. Breather connects to clean side upstream of turbo; no duplicate oil filter or PD bodies. New routes should use rounded sweeps and robust finite-overlap unions; avoid pathological cylinder intersection STEP defects.

## Acceptance gates
For each stage integrate CAD, assembly, exports, viewer and collision audit; update BOM assertions, add named tests in tests/test_accessory_damper.py, test_accessory_units.py, test_accessory_belt.py, test_air_filter.py, test_tandem_fuel.py, test_valve_cover.py respectively. Tests: single valid connected solid per ID, actual mounting, hollow lumen continuity where applicable, STEP roundtrip relative volume 1e-6 with converged integration as needed, preservation of existing interfaces, independent rotor envelopes, belt alignment/closure/speed ratios, full moving clearance. Parameterize expensive angle checks and reuse bounding boxes, retain exact booleans. Full audit 49 angles inclusive 0–720° step 15°, 0 pairs, threshold 0.001 mm³ unchanged, no exclusions. Preserve turbo swept-envelope tests. Viewer labels CAD MVP 0.13-dev.N and independent subsystem visibility; final CAD MVP 0.13. Validate exact SHA CI and deployed report before dependent increment; first validate this spec commit. Final docs/validation-v0.13.md with evidence, actual BOM, limitations, test counts, regression history. No OEM/manufacturing/repair certification.

## Requested optional owner references
1. Timing-side accessory belt routing photo, preferably installed and with cover removed, showing crank damper, alternator, compressor, tensioner and bracket.
2. Alternator front/back and label; pulley groove side.
3. AC compressor front/side and label, mounting ears.
4. Airbox open with element, lid, duct and MAF.
5. Tandem pump on gearbox end of head, external ports and label; do not disassemble.
6. Fuel filter housing and hose connections.
7. Valve cover, filler cap and breather routing.
Photos qualitative only; do not delay independent increments for optional photos. Existing oil filter photos refer to already modeled v0.11 subsystem.

## dev.1 implementation checkpoint
Specification d5033c62 CI #74 success, assemble log 49 angles and zero pairs. BMM-specific catalogue https://oemwolf.com/skoda/shanghai/octavia_cz_/2006_for_vins_from_1z_6_000_001/engine/crankshaft_page_2.html lists damper 03G105243 for BMM FWD (medium-high confidence applicability, market-specific); https://nemigaparts.com/cat_spares/etka/part/03G105243/ lists a 6PK pulley set cross-reference (medium confidence groove architecture). Exact VIN variant and measured profile not verified. Owner supplied alternator cutaway and disassembled alternator, engine model belt routing, generic fuel filter and generic hollow airbox photographs; qualitative only, not BMM identification or scale, not redistributed. Dev.1 uses three concentric physical bodies at X=-270, width24, hub radius37.5, elastomer outer radius43, ring radius72.5, six trapezoidal grooves pitch3.56, depth2, top/root widths2.8/1.1 mm. Existing crank extension extended to X=-270 with overlap at -243..-241; blind hub bore radius16.05 seats on shaft end, schematic attachment not actual OEM bolts/key. All three rotate with crank, no damping deformation model. Preserve 49-angle audit, no exclusions, threshold .001, STEP relative 1e-6. Target 142. Actual clearance and exports pending CI. Next dev.2 only after validation.

## dev.2 checkpoint
Owner confirmed both pulleys remain in dev.2 (148 bodies); belt/tensioner in dev.3. Baseline 8e4da8d1 CI #75 success, assembled 49 angles zero pairs, owner 263 tests +199 subtests. Estimated axes Y175 Z95/-65, X-parallel, pulley plane X=-270. Alternator vented housing with simplified integral ear, cylindrical rotor and shaft, 6PK pulley; AC housing and grooved pulley with integral shaft, common schematic bracket at Y95..105. Ideal speed ratios based on estimated groove pitch radii, provisional until belt. No electromagnetic or compressor thermodynamic simulation. Owner alternator images qualitative, not proof of BMM fitment. Exact unit part numbers and dimensions not verified. Full CAD tests and audit pending; do not advance until green and zero pairs. No new belt or tensioner yet.

## dev.3 checkpoint
Baseline 5ba0d76a CI #76 success, assembled 49 angles zero pairs, owner local 272 tests +199 subtests. Three bodies: accessory_tensioner_arm, accessory_tensioner_roller, accessory_belt. Signed tangent solver reused: crank (0,0), AC (175,-65), alternator (175,95), backside roller (100,105) in YZ, pitch radii 71.5,54,26.5,-36.65 mm; plane X=-270. Belt width23, total thickness4.5, six narrow rectangular longitudinal ribs width0.9 and pitch3.56, integral backing with finite 0.2 overlap; clearance-fit approximation to trapezoid grooves, not OEM profile. Backside gap0.15 mm, roller Ø65×25, axle Ø10, bore Ø10.2. Fixed schematic arm seated on bracket top, no spring travel. Belt geometry stationary because longitudinal ribs are invariant under material travel; pulleys rotate at signed pitch ratios, backside roller opposite sign. No slip/freewheel or tension mechanics. Full 49-angle audit and STEP acceptance unchanged. Local CAD not yet verified; validate before dev.4.

## dev.4 checkpoint
Baseline 338b87c7 CI #77 success, assembled 49 angles zero pairs, owner 280 tests +199 subtests. BMM applicability confirmed by manufacturer https://www.mann-filter.com/mea-en/catalogue/search-results/product.html/c35154_mann-filter.html (Octavia II BMM, C 35 154, catalog 345×136×70, high confidence replacement element); cold-climate alternative C 35 154/1 https://www.mann-filter.com/en/catalog/search-results/product.html/c35154/1_mann-filter.html. Exact airbox part number/VIN unverified. Retain owner's compact 280×190×100 schematic housing and 250×160×45 media seed, not catalog-size representation; lid height increased to 70 for Ø59 lumen with wall clearance. Remote +X placement at X600, Y=-195, lid center on compressor inlet axis, housing left face X460. Straight coaxial duct X100..460, OD65/ID59 with integral MAF sleeve OD75 and taper to Ø42 inlet; avoids hot duct's negative-Y route and overhead EGR by estimated spatial layout. Dirty inlet 50×40, continuous perimeter media seal across 274×184 lumen. Media is solid geometric envelope, no porous flow/filtration. Existing illustrative gas graph extended through airbox and duct, passage through media explicitly conceptual. Four physical bodies, 155 target; independent viewer solid/ghost/hide. GLB extent bound updated to 1.1..1.2 m for remote airbox, not collision threshold change. Full CI and audit pending, no local CAD execution.
