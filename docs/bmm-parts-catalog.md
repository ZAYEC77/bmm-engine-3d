# BMM engineering parts catalog

The machine-readable [catalog](../specs/bmm-parts.json) is a working engineering inventory for the EA188 2.0 TDI PD BMM in the Octavia II reference installation. Catalog positions, installed instances and orderable parts have separate counts. Use the [inventory check](bmm-modeling.md#inventory) for the current revision.

## Octavia II 4×4 running gear

**Деталі → Ходова частина** contains 63 catalog positions mapped to 130 installed bodies. Each corner uses its own mesh keys. The letters `fl`, `fr`, `rl` and `rr` refer to front left, front right, rear left and rear right as seen from the driver’s seat. A shared position such as `chassis.003` counts all 20 wheel bolts. A piston rod and a stationary bearing ring are individually visible integrated components. Their service assemblies include them.

| Positions | Assembly | Installed bodies | Reference |
| --- | --- | ---: | --- |
| `chassis.001`–`.005` | Wheels, tyres, bolts, centre caps and valves | 36 | [Crateris](https://catalog.skoda-auto.com/eu/eu/en/alloy-wheel-crateris-16-for-octavia-ii/p/1Z0601025T%2B7ZS), [BMM 4×4 tyre sizes](https://www.rupteur.ch/en/targa/1sc506) |
| `chassis.006`–`.017` | Front struts, carriers, lower arms, ball joints and anti-roll bar links | 18 | [Front axle](https://oemwolf.com/skoda/czech_republic/octavia/2010_for_vins_from_1z_a_000_001/front_axle_steering/front_axle.html) |
| `chassis.018`–`.031` | Rear subframe, carriers, four links per side, separate springs and dampers | 23 | [Rear axle, PR 1X1](https://oemwolf.com/skoda/czech_republic/octavia/2010_for_vins_from_1z_a_000_001/rear_axle/rear_axle.html) |
| `chassis.032`–`.037` | Front and rear brake discs and calipers | 8 | [Workshop assignment](https://workshop-manuals.com/skoda/octavia-mk2/brake_systems/technical_data/brakes/brake_variants_and_their_assignment/), [Brembo variants](https://www.bremboparts.com/europe/en/catalogue/skoda-octavia-ii-combi-1z5-2-0-tdi-4x4/000019821-1) |
| `chassis.038`–`.042` | Front arm bushes, pivots, left and right mounting brackets and strut pinch bolts | 8 | [Aluminium subframe, items 3, 4, 10, 26](https://workshop-manuals.com/skoda/octavia-mk2/axles_steering/front_suspension_drive_shafts/summary_of_components_assembly_carrier_anti-roll_bar_track_control_arm_aluminium_assembly_carrier/summary_of_components_aluminium_assembly_carrier_anti-roll_bar_track_control_arm/), [front bush](https://en.zoekonderdeel.nl/product/mounting-control-trailing-arm-863631) |
| `chassis.043`–`.053` | Rear arm fasteners, trailing arm brackets and damper lower bolts | 22 | [Four-wheel-drive links](https://workshop-manuals.com/skoda/octavia-mk2/axles_steering/rear_suspension_drive_shaft/summary_of_components_suspension_arm_track_rod_for_rear_axle_rear_left_side_vehicle_level_sensorg76_%28vehicles_with_four-wheel/), [trailing arm](https://workshop-manuals.com/skoda/octavia-mk2/axles_steering/rear_suspension_drive_shaft/summary_of_components_wheel-bearing_housing_trailing_arm_%28vehicles_with_four-wheel_drive%29/), [shock](https://workshop-manuals.com/skoda/octavia-mk2/axles_steering/rear_suspension_drive_shaft/summary_of_components_shock_absorber_helical_spring_%28vehicles_with_four-wheel_drive%29/) |
| `chassis.054`–`.057` | Rear anti-roll bar, drop links, two bushes and two clamps | 7 | [Four-wheel-drive mounting scheme](https://workshop-manuals.com/skoda/octavia-mk2/axles_steering/rear_suspension_drive_shaft/summary_of_components_anti-roll_bar_%28vehicles_with_four-wheel-drive%29/), [PR 1X1 clamps](https://oemwolf.com/skoda/czech_republic/octavia/2010_for_vins_from_1z_a_000_001/rear_axle/drive_shaft_track_rod_coupling_rod_anti_roll_bar_page_2.html) |
| `chassis.058`–`.063` | Steering housing with motor, slide, bellows, inner rods and outer ends | 8 | [Rack](https://www.autoparts24.at/oem/1K1423055K/) and [SIDEM](https://catalogue.sidem.be/uploads/pdf/CH_SKODA.pdf#page=18) |

The original hubs remain under the two drive axles. The front subframe, mount insert, consoles and anti-roll bar retain their existing positions `remote.070` and `remote.074`–`.081`. These components are counted once.

We reviewed the 1Z front and PR 1X1 rear mounting diagrams on 26 December 2026. The rear bush on each front arm has a side-specific bracket. The rear trailing arms also have separate left and right body brackets. Each trailing arm takes two fasteners into the wheel carrier. `chassis.052` links to all four locations. The front ball-joint socket moves with the lower arm and its stud with the steering knuckle.

The link centre distances use [335 mm at the front](https://www.talosa.com/catalogos/CATTALOSA201710.pdf#page=1660) and [95.5 mm at the rear](https://www.talosa.com/catalogos/TAL_BIELETAS_2010.pdf#page=138). We retained an estimated 23 mm front bar. At the rear the model uses the 20.7 × 2.8 mm option `1K0511409BE` with [`1K0511327AR` bushes](https://www.ocap.it/images/cataloghi/2024/OCAP_STEERING__SUSPENSION.pdf#page=1522). Confirm the bar variant against the car. The link studs, clamp screws and selected nuts share the solids indicated in the mapping notes.

Fastener reference dimensions describe catalog candidates. The rear arm bolts use approximate lengths to match the modeled support widths. The three inner bolts are 65 mm long. The outer upper and toe bolts are 67 mm, the outer lower bolt 71 mm and the trailing arm eye bolt 91 mm. The eccentric pivots are simplified and wheel alignment adjustment is outside the model. The [suspension notes](chassis.md) cover joint locations, movement and limits of the clearance checks.

PR HH7 specifies 205/55 R16 91V. The illustrative Crateris option uses a 6.5J×16 ET50 rim with five bolts on a 112 mm pitch circle. The nominal unloaded diameter is 16 × 25.4 + 2 × 205 × 0.55 = 631.9 mm. Actual rolling radius depends on tyre construction and load. The rim design, spring paint marks, exact suspension package and individual replacement numbers still need confirmation.

The September 2009 reference build falls within the BKD/BMM workshop table for FN3 front brakes (288×25 mm) and CII 41 rear brakes (256×12 mm from April through calendar week 44 of 2009). From week 45 the table lists Bosch BIRIII rear brakes with 272×10 mm discs. The catalog uses 1ZE and 1KF as candidate variants. The wheel seat combines the central disc clamping thickness with the hub flange. Calipers show the outer envelope and the rotors use simplified friction faces.

## Historical inventory of 314 positions

| Group | Rows |
| --- | ---: |
| Block and cranktrain | 34 |
| Head and valve gear | 31 |
| PD injection and tandem pump | 33 |
| Timing | 25 |
| Lubrication | 42 |
| Air and exhaust | 40 |
| Cooling | 18 |
| Accessories | 24 |
| Vehicle systems | 67 |
| Total | 314 |

A shared mesh key can map to multiple inventory rows (e.g. the combined exhaust manifold/turbine casting). Do not sum these mappings to obtain physical instance counts. The assembly includes ten head bolts and ten head bolt washers, ten main cap bolts, eight rod bolts, eight pin clips and four small-end bushes. See [pin joint](pin-joint.md).

## Catalog inspection

In the 314-position inventory, 151 rows linked to assembly meshes (120 represented, 31 partial). The [service assembly](layout-verification.md#catalog-assembly) now includes geometry for every catalog row. Select **Деталі → Опційне обладнання** to inspect detached studies. The 02Q assembly excludes them. Some entries share a casting or only show an exterior envelope. See the mapping notes for individual limitations.

The head fasteners use the ten existing 12 mm bores at Y ±49 mm. Estimated geometry includes a 10 mm smooth shank, 25 mm penetration into the block, a flanged head with a twelve-point recess, and one 19 × 11.2 × 2 mm washer per station. Washer quantity remains unverified. The [BMM glow plug service procedure](https://workshop-manuals.com/skoda/octavia-mk2/drive_unit/engine_2.0/103_kw_tdi_pd_2.0/100_kw_tdi_pd/ignition_system_glow_plug_system/glow_plug_system/removing_and_installing_glow_plugs_for_engine_with_engine_identification_character_bmm/) establishes the component. The illustration uses a [97 mm M10 × 1 example](https://www.auto-doc.ie/car-parts/glow-plug-10252/skoda/octavia/octavia-1z3/20001-2-0-tdi) for proportions only.

## Data contract

- Stable internal `id`, functional `group`, `scope` (core, attached, vehicle), English `name`, nominal `quantity` (null if unresolved), optional `quantity_note`.
- `mesh_keys` identify shape types exported by models/build.py into viewer/geometry.json; they are not GLB node names. For example `piston` maps to piston_1 and piston_2, `piston_34` to piston_3 and piston_4, and the [head](cylinder-head.md) uses separate valve and exhaust_valve meshes for the two banks of four valves.
- `represented`: a named schematic geometry exists. `partial`: shared or incomplete geometry. `unmapped`: no explicit mapping; inspect integrated geometry before creating new solids.
- Schema v2 adds optional per-row `evidence` and `oem_references`. Unannotated rows remain research candidates. No VIN-specific compatibility claims. Nominal quantities and candidate internal supplier parts require further verification, including equipment-dependent items. Do not confuse integral machining features with separately installed parts.

## Validation and next steps

Maintain all existing geometry, kinematics, collision and export gates. A catalog test checks schema invariants and compares mesh keys with the existing build color registry (the registry is used for every exported shape). The current change does not run the CAD generator or alter the viewer.

For the next pass, prioritize confirming the estimated interfaces against the actual vehicle, including the fan pack, heater branch points, starter mount and sensor orientation. Check the catalog row before creating geometry for an integrated feature.

For a truly exhaustive OEM list, establish VIN/production date and equipment, enumerate applicable EPC diagrams and fastener variants, and record per-row evidence, OEM numbers and exact quantities. Supplier-internal parts may require separate technical documentation. This initial engineering inventory does not claim that level of completeness.

## Catalog v2.1 — head and valve gear evidence

At v2.1, 35 rows had explicit evidence; 13 rows had OEM cross-references (including an assembled head reference). The BMM workshop valve-gear diagram distinguishes outer and inner springs (positions 13 and 14), so the original head.012 ID is retained for the outer spring and classified partial. The additional inner spring is head.027 (unmapped). Real nominal total: 16 springs across eight valves; current model: eight schematic springs. No geometry changes in this PR.

Additional rows: head bolt washers, mixing tube and associated seals, coolant flange O-ring. Cam bearing shells: nominal ten. Original IDs and mesh keys preserved.

Evidence objects contain source_id, locator and claim. OEM references additionally contain number, quantity, confidence (candidate or engine_code_match), and scope (component or assembly_containing_component). A component reference is not an order recommendation. Candidate means the mixed-engine secondary EPC row is not explicitly filtered to BMM; engine_code_match means the source explicitly identifies BMM, not VIN verification. The assembled head number must not be interpreted as a bare casting number. Primary workshop diagrams establish component presence, not supplier numbers. Conflicting EPC entries and supersessions must be resolved before claiming exact fitment.

The next increment should investigate injection and timing, then oil/cooling/EGR. Keep geometry fixes separate and respect the existing owner hold on v0.14. Static data checks performed; full CAD CI pending.

## Catalog v2.2 — PD injection and tandem pump

At v2.2, 53 rows had explicit evidence; 16 rows had 17 OEM references. The BMM injector workshop illustration identifies three O-rings, heat-protection seal, circlip, ball pin, adjuster, locknut, clamp and fasteners. The previous seal aggregate ID pd.010 now denotes the upper O-ring; pd.027–030 enumerate the remaining seals and circlip. Four of each are nominal for the four cylinders. pd.031 is the separately identifiable ball pin. The tandem pump procedure confirms camshaft drive engagement, separate supply and return hoses, sealing interface and distinct upper M8/lower M6 mounting screws (pd.032–033). Their exact counts are unresolved; pd.024 is a non-additive family record. The tandem housing is now partial because the modeled shell does not represent the complete fuel/vacuum pump. Supplier internals remain unresolved; the workshop manual prohibits disassembling the pump in service.

Injector 038130073BQ and tandem gasket 038145215 are BMM-listed supplier cross-references, not VIN-verified fitment. Injector 038130073BK and pump 038145209Q are candidates only; no supersession relationship is asserted. Assembly numbers are not component housing numbers.

CI #124 on v2.1 had 372 passed and one failed: Python isupper() rejects digit-only OEM identifiers. The validator now uses ASCII uppercase alphanumeric fullmatch, accepting digit-only identifiers without accepting lowercase or punctuation. Build, all collision shards and both equivalence jobs passed in #124; assemble/deploy skipped. New full CI required; no geometry or audit changes.

## Catalog v2.3 — timing drive and coolant pump

At v2.3: 261 inventory rows, 74 with evidence, 17 with 20 OEM cross-references; all 91 mesh keys retained. The BMM timing workshop overview identifies four separate guards (positions 3, 5, 6, 15), eccentric tensioner (9), cam sprocket (11), hub and Hall sensor G40 rotor (13), rubber grommet (16), coolant pump and O-ring (19, 18), guide pulley (21), crank sprocket (22), and fasteners. The pump procedure independently establishes pump body, seal and mounting fasteners. Added hub bolt, integral sensor rotor, rear guard grommet and engine support fastener family. Rotor is part of the hub, not an extra service assembly. Engine support changes at March 2007, so exact fastener applicability is unresolved. Supplier pump internals and exact tooth count remain unresolved.

### Timing belt discrepancy

| Parameter | Model (estimated, v0.10) | BMM-listed aftermarket reference |
| --- | ---: | ---: |
| Teeth | 104 | 120 |
| Width (mm) | 25 | 30 |
| Pitch (mm) | 9.525 | 9.525 |
| Nominal pitch length (mm) | 990.6 | 1143 |

The SKF VKMT 01142 and 120 HTDP 30 cross-reference pages support the replacement belt dimensions; the latter lists BMM applications. OE 038109119L/P/S are candidate cross-references, not verified VIN-specific or supersession relationships. Nominal pitch length is derived, not measured. The belt mapping is now partial. The current solver and physical assembly are unchanged. Future geometry work must independently verify actual sprocket and pump tooth counts, cover/mount envelope and belt route; then solve tensioner location, synchronize viewer, audit, exports and kinematics and retain the existing full collision gate. Do not simply increase belt length or stretch the path. See [timing-drive-spec.md](timing-drive-spec.md). This is a catalog correction, not authorization for a new geometry stage or v0.14.

## Catalog v2.4 — block and cranktrain

At v2.4: 262 inventory rows, 88 with explicit evidence, 18 with 21 OEM cross-references, all 91 mesh keys retained. BMM-listed MAHLE replacement piston set distinguishes cylinders 1–2 (0280600) and 3–4 (0280700), two each. Preserve block.006 for the first pair and add block.034 for the second pair. Both originally shared a 68.8 mm piston. The [block refinement](block-profile.md) now uses two distinct 70 mm profiles; compression height 45.8 mm, pin diameter 26 mm and length 66 mm agree. Cooling duct and oil jet cut-out are listed, but exact profiles and variant differences are unresolved. OE 038107065KL is a candidate for the first pair, not VIN verified. The listed 81.01 mm bore is not treated as a measured piston diameter.

Optional supplier_references distinguish manufacturer identifiers from OEM numbers; quantity may be null. Reference dimensions cite source IDs and remain independent of CAD parameters. Supplier BMM bearing excerpt supports rod journal range 50.858–50.878 mm and housing range 53.700–53.712 mm, consistent with current model specification; it does not establish upper/lower shell interchange. The thrust washer reference is a candidate, with manufacturer and quantity unresolved; full supplier page could not be opened. Shared 2.0 PD workshop lubrication overview identifies right-angle piston cooling nozzles, associated pressure valves and timing-side sealing flange. No precise BMM-specific crankshaft, flywheel or rear seal part numbers established in this increment. Do not infer them from other EA188 engines. CI #132 on v2.3: tests/build/collision/assemble success, both equivalence jobs cancelled, deploy skipped; latest full CI required. No CAD changes.

## Catalog v2.5 — lubrication

At v2.5: 272 inventory rows, 130 with evidence, 24 with 27 OEM cross-references, all 91 mesh keys retained. Shared 2.0 PD workshop lubrication and filter-holder diagrams establish a gear pump with chain drive, spring tensioner, two locating sleeves, 12 bar pump relief valve, piston jet valves opening at 2.5–3.2 bar, F1 switch nominally 0.7 bar, G266 sender, silicone sump sealing interface, water-cooled oil cooler and integrated oil retaining valve. The valve and tensioner spring are internal service-assembly parts, not additional orderable assemblies. Added ten rows for locating sleeves, retaining bolt, tensioner spring, dipstick funnel, wiring brackets, retaining valve, pressure switch seal, cooler plug and filter holder fasteners. Specific pump internals, exact crank sprocket teeth and chain path remain unresolved.

BMM-listed supplier references: pump assembly 038115105C, pump sprocket 038115121C (23 teeth), chain 038115230D, tensioner 038115130, F1 switch 038919081K; intake pipe 038115251B is only a broad-engine candidate. The iwis kit cross-reference to 038115230D lists 46 links versus 66 in the schematic model. This is a candidate discrepancy, not measured OEM fitment; chain pitch and link counting convention must be checked before changing the solver. MANN HU 719/7 x replacement dimensions 71/33/141 mm match model nominal OD/ID/height; filter housing variants require verification. No VIN-specific claims. No geometry or kinematics changes; full CI required.

## Catalog v2.6 — turbocharger, EGR and intake

At v2.6: 284 rows, 173 evidence-linked, 27 with 35 OEM cross-references; all 91 mesh keys retained. BMM-specific workshop turbo overview establishes the exhaust manifold/turbo as one service assembly (position 10), vacuum boost actuator (5), separate shields (3, 21), oil feed/return connections, support, EGR connecting tube, upstream EGT sensor and turbo/DPF gasket plus clamp. The current combined casting mapping is consistent with service assembly grouping; this does not establish measured casting geometry. Garrett GTB1646MV is a BMM-listed supplier model reference. OE 03G253010, 03G253014N, 03G253016H, 03G253019L, 03G253016M and 03G253010X are supplier cross-references for complete turbo assemblies, not individual turbine housings or simultaneous parts; exact variant and supersession chronology unresolved.

BMM intake and EGR diagrams identify V157 shutdown flap, electric N18 valve with conical tappet, G212 position sensor and V338 motor, separate EGR cooler and its vacuum-actuated bypass controlled by N345. Split G212 from V338 and bypass flap from vacuum actuator while retaining existing IDs. Supplier lists 03G131501N and 03G131512AD for BMM EGR valve and cooler assemblies respectively. The cooler actuator is replaced with the cooler in the workshop procedure. Vacuum diagram confirms N75, reservoir and two non-return valves; separate brake servo is a vehicle-scope item. Twelve added rows cover supports, sealing ring, tappet, motor, oil connection hardware, DPF clamp, cooler actuator, brake servo and check valves. Shared assembly records are not additive OEM quantities. Exact VNT vane count, wheel dimensions, individual part numbers for V157 and sensors, and VIN fitment remain unresolved.

CI #142 on v2.5: tests, build, all four collision jobs, incremental-equivalence and assemble succeeded; equivalence cancelled. New CI required. No CAD, viewer or kinematics changes.

## Catalog v2.7 — cooling

At v2.7: 300 rows, 202 with explicit evidence, 36 with 46 OEM cross-references; all 91 mesh keys retained. BMM engine-side, body-side and coolant circuit workshop diagrams establish the thermostat (87 C initial opening, 102 C fully open, at least 7 mm stroke), G62 and G83 sensors, separate coolant pipes and distributor, V7 and V35 fans, integrated J293 controller, radiator hoses and sealing rings. Split former seal/clip, tank/cap and fan/shroud aggregates while retaining IDs. Added 16 rows; automatic transmission ATF cooler, auxiliary heater and its rear pipes have vehicle scope and unresolved conditional quantities. EGR cooler hoses are two in the dedicated diagram. Cabin heater and oil cooler are distinct heat exchangers. No claim of a complete modeled coolant circuit.

EPC explicitly identifies BMM thermostat 03G121113A; independent supplier lists MAHLE TX10987D. BMM-listed supplier references include cylinder-head flange 03G121132B and thermostat cover 03L121121A. Candidate numbers: thermostat O-ring 038121119B, G83 06A919501A (EPC engine and PR-code labels conflict), pump assemblies 038121011J/JX (D7N row), coolant pipes 03G121065AA/AC (exact position and variant unresolved), expansion tank 1K0121407A and cap 3B0121321. Do not treat alternative references as simultaneous parts. Pump remains cataloged under timing to avoid duplicate count. No VIN verification or measured CAD geometry. CI #148 on previous HEAD was in progress when checked; latest CI required.

## Catalog v2.8 — accessories and electrical equipment

313 rows, 228 with evidence, 38 with 49 OEM cross-references; all 91 original mesh keys retained. The BMM electrical fitting overview identifies J248 ECU, J179 glow controller, G81 fuel temperature sender, G235/G507 upstream turbo, G448/G506 upstream DPF, G495/G527 downstream DPF, G39 lambda probe with Z19 heater, G450 pressure sensor, G28/G40 and G31/G42. Alternative designations do not denote extra sensors. Added 13 vehicle rows including the three-sensor split, fuel temperature sender, relay and fuse carrier, connector carrier, pedal inputs and warning lamp. The clutch sender is conditional on manual transmission; lambda heater and dual pedal channels are integrated components, not separate service assemblies. Injector solenoids N240–N243 and glow plugs Q10–Q13 are mapped to existing family records.

BMM-listed accessory tensioner assembly references 03G903315C/D are alternatives; belt 03G903137B is a mixed-application candidate. A BMM with AC replacement kit specifies 6PK1050S (six ribs, nominal 1050 mm). Alternator pulley mapping is partial because the freewheel mechanism is not represented; kit guidance alone does not establish the exact original alternator/pulley variant. Alternator output, compressor model, starter, engine mount variants and many individual sensor numbers remain unresolved. No CAD changes.

## End of first evidence pass (v2.1–v2.8)

All eight planned research increments are documented. This is not a claim of exhaustive OEM coverage: 85 rows still lack explicit evidence and 275 lack OEM cross-references. Counts include integrated parts, alternatives and vehicle-specific equipment; do not interpret them as a physical BOM. Before merging, verify latest CI and review source links and locators, particularly shared-engine diagrams and mixed-application references. Future viewer integration and geometry corrections require separate changes. Existing roadmap and owner hold remain unchanged.

## Final structural audit — navigation schema v3

Catalog v2 research release uses data schema v3. All 313 stable part IDs and 91 mesh keys are preserved. The separate nodes array contains nine root groups and 36 logical assembly nodes; nodes have no quantity or mesh keys. Each part has parent_id referencing a node in its functional group. The tree is for navigation, not a physical containment graph or an orderable BOM. For example, the turbo/manifold group includes adjacent support and connection hardware. No fictitious physical parent row was introduced.

part_kind is an engineering classification: component (258), component_family (17), integrated_component (20), service_assembly (17), material_interface (1). It does not certify individual service availability. applicability.status is reference_configuration (288), conditional (15), or variant_unresolved (10); the last two require a condition string. Reference configuration means a nominal inventory assumption, not universal BMM fitment. All quantities are nominal per reference engine or unresolved, never per parent. All 65 null quantities now have an explanation; generic unresolved notes do not constitute new evidence. Never sum quantities across overlapping assemblies, integrated parts, families or alternatives.

Static structural review found no duplicate names, 47 source records, and 3 sources without per-row references (workshop, repository, bmm_belt_kit). Retain them as background resources. The 228 evidence-linked rows and 49 OEM references are unchanged; external source availability and every locator have not been independently reverified. Tests cover valid parent references, group consistency, cycles, nonphysical nodes, classifications and conditional quantities. CI #155 on the preceding HEAD was still in progress; full validation of schema v3 is required before merge. No geometry or viewer changes.

## Targeted external source review — 2026-12-10

Reopened BMM valve gear, factory valve dimensions, cooling engine-side overview, aftermarket timing belt, piston and oil chain references. Confirmed dual valve springs, thermostat parameters, 120-tooth 30 mm belt and two piston replacement variants. The belt page explicitly lists BMM and CT1028 pitch 9.525 mm; nominal pitch length 1143 mm. Other listings on the same aggregator may disagree on length, so use pitch-derived nominal length, not a measured outer circumference. Multiple aftermarket chain entries on an Audi A3 quattro BMM application page corroborate 46 links; this is not Octavia VIN confirmation.

| Factory valve table | Inlet | Exhaust |
| --- | ---: | ---: |
| Head diameter (mm) | 35.95 | 31.45 |
| Stem diameter (mm) | 6.980 | 6.965 |
| Length (mm) | 89.45 | 89.05 |
| Seat angle (deg) | 45 | 45 |

Source: [BMM factory valve dimensions](https://workshop-manuals.com/skoda/octavia-mk2/drive_unit/engine_2.0/103_kw_tdi_pd_2.0/100_kw_tdi_pd/engine_cylinder_head_valve_gear/repairing_valve_gear/valve_dimensions_for_engine_with_engine_identification_characters_bmm/). Added reference dimensions to head.009/010, independent of current CAD. Source register now contains 49 entries; 313 rows and 228 evidence-linked rows unchanged. This targeted review does not independently establish all source URLs, locators or OEM cross-references. CI #160 was running on previous schema-v3 HEAD; latest CI is required. No geometry changes.


## v0.13.1 refinement mapping (PR #18)

Ten existing inventory rows now document the scope of the revised eight CAD keys. No new part, mesh, source, OEM reference, quantity, applicability or representation-status claim is introduced. Shared exhaust and EGR keys remain non-additive. In particular, the EGR collar is not a modeled N18 mechanism, and the cooler/bypass remains unresolved. The sump and filter changes are schematic, not factory measurements. Combined final CAD validation is outstanding.
