# BMM — charge-air routing and 02Q AWD packaging: independent research

Research date: 2026-12-23. Target: Škoda Octavia II FL Combi (1Z5), 09/2009, EA188 BMM 103 kW, six-speed manual, AWD. Companion to [engine/gearbox interface research](bmm-bellhousing-interface-research.md). KXU is the likely factory 02Q code; actual gearbox stamp remains unverified. Existing CAD was not used as evidence. This document is a qualitative reconstruction specification, not a dimensioned OEM drawing.

> **Integration note (2026-12-29):** The current model uses an estimated upper run of 3C0 145 840 C, a front drop, three proposed fastening points and the 3C0 145 832 D terminal hose; see [02Q bevel drive and attachment study](bmm-datums.md) and [layout verification](layout-verification.md). The owner's video supports the upper elbow but does not show the full rigid section. The CAD clearance checks establish consistency with the modeled packaging, not the actual OEM route. The unknowns below refer to independent physical evidence, not missing CAD geometry; do not replace the current route with an unverified alternative.

## 1. What is established and what remains open

Use F = applicable factory workshop documentation; C = catalog/identified donor (not a manufacturing drawing); O = firsthand owner observation or repair of a stated BMM AWD; I = inference; U = unknown. The vehicle-specific owner observations are from earlier BMM AWD cars, not this particular car. A catalog illustration may be generic, even if the part list is correct.

| Finding | Status | Evidence |
|---|---|---|
| BMM has distinct turbo-to-intercooler (hot) and intercooler-to-V157 (cold) connections. | F | R1 |
| Turbo outlet has a curved flexible elbow connecting to a rigid charge-air pipe proceeding towards the front of the car. | O, F (elbow) | R1, R2, R3 |
| Elbow is behind engine, between engine and firewall; replacement possible from above after removing intake duct. Turbo-end clip has awkward access from underneath. | O | R2, R3, R4 |
| Hot route descends to lower intercooler port on vehicle-left (gearbox side); cold returns horizontally from upper port on vehicle-right toward V157, according to a 2007 BMM 4×4 owner who then repaired the turbo elbow. | O; port side interpreted from explicit front-facing viewpoint | R2 |
| Red/orange elbow 3C0 145 828 K fits catalog-listed 11/2008–05/2010 BMM 4×4. | C, O | R2, R5 |
| Rigid hot pipe 3C0 145 840 C is a strong BMM candidate; physical shape and mounts available as detached-part photos. | C, I for target VIN | R6–R9 |
| Rigid cold pipe 3C0 145 770 E is a BMM candidate, associated with IC–intake by an Octavia BMM owner; verify suffix and assembly. | C, O (not AWD-specific) | R10–R12 |
| Exact 3D trajectory relative to top, bottom and side faces of the 02Q housing, bellhousing, output flange and angle drive. | **U** | No continuous, oriented, scaled BMM AWD installed-view evidence found. |
| Exact diameters, centerline points, mounting-hole coordinates, bracket angles, bend radii and clearances. | **U** | No dimensioned drawing/CAD or direct measurements located. |

**Do not assert that the rigid hot pipe goes wholly over or beneath the gearbox.** The evidence establishes a descending rear-to-front route ending at the low vehicle-left IC connection. It does not establish the pipe's intermediate height relative to the gearbox. An adjacent/side route is also possible. The elbow's service access from above does not mean the rigid pipe crosses above the gearbox; a low intercooler port does not mean the rigid pipe crosses underneath. A low crossing near the front is distinct from a crossing under the gearbox itself. No CAD path is accepted as OEM-correct on this basis.

## 2. Orientation and topology

Vehicle convention (not an assumption based on a viewer image): left/right refer to seated driver facing forward; a person standing in front of the vehicle sees vehicle-left on their right. Front = radiator; rear = firewall. For conversion to the engine frame defined in the companion document, use a verified installed-engine pose; do not mirror photos or assume the IC exploded-view perspective is vehicle orientation.

Topological schematic, not projected geometry and not to scale:

```text
rear / firewall
    compressor outlet
        | curved flexible elbow (3C0 145 828 K)
        v
    rigid hot pipe (candidate 3C0 145 840 C)
        | path forward; local Z / gearbox relation UNKNOWN
        v
    terminal flexible hose
        |
front   IC lower vehicle-left port  -->  IC core
                                             |
        V157 / intake <--- cold pipe <--- IC upper vehicle-right port
                           + G31/G42
```

The IC port orientation is the firsthand report R2, not a dimensional or VIN-specific assertion. Do not infer hot/cold assignment by comparing drawing positions 7 and 13 without reading the BMM-specific part list: the discussion R2 explicitly encounters a generic illustration misleading for the BMM, and initially disagrees on the hose position.

## 3. Factory service illustrations and catalog identities

R1 is explicitly for BMM, rather than the 16-valve BKD/BMN or longitudinal variants. It identifies the IC (3), supports (2, 8), upper seal (4), combined G31/G42 pressure/temperature sender (6), O-ring (7), connecting hose (10), rigid pipe (11), V157 connection (12), and turbo connection (14). The support is position-sensitive. The schematic lacks the gearbox, a scale, and mounting coordinates. Figure numbers here are *factory service-manual* numbers, not the ETKA-style numbers in R2/R13.

| Part | Candidate code | Confidence and handling |
|---|---|---|
| Turbo outlet elbow | 3C0 145 828 K | High for model/engine/date; R5 lists older/superseded equivalents. Confirm actual stamp. R2/R3 show curved red replacement, not a precise 90-degree specification. |
| Hot rigid pipe | 3C0 145 840 C | Strong BMM candidate R6, R7, R8; detached photos R9. R7's engine production table covers early BMM dates only, so not a facelift VIN confirmation. Candidate H explicitly listed for BLS in R14; do not automatically substitute H for C. |
| Hot terminal hose | ETKA-style position 4 in R2 | Exact code U for target. |
| Intercooler | 1K0 145 803 R | BMM catalog candidate R13; VIN/installed stamp confirmation required. |
| Cold terminal hose(s) | ETKA-style positions 9 and 13 in R2 | Do not assign suffix without VIN-filtered catalog. |
| Cold rigid pipe | 3C0 145 770 E | Candidate R10–R12. Seller descriptions alone do not establish routing; verify sensor mount on actual part. |
| G31/G42, O-ring, retaining clips, supports | R1 positions 2, 6, 7, 8 | Separate as catalog-level functional pieces where appropriate; exact OE numbers/dimensions U. |

R15 is the workshop procedure for 02Q AWD on Octavia II/Superb II. After lifting the vehicle, removing the lower liner/undertray and starter, the procedure disconnects G31 and removes the IC-to-intake air guide pipe (figure S34-1179). This confirms a service conflict involving the **cold** pipe in that procedure; it is not a BMM-only illustration and not proof of hot pipe routing. The procedure also identifies relevant packaging obstacles: angle gearbox, propshaft, both axle shafts, engine-to-angle-drive support, exhaust brackets, DPF and pendulum support. They must appear in the eventual interference audit.

## 4. Photograph and donor register

Open linked sources rather than redistributing third-party images. A detached part is a shape reference only, not a vehicle-position reference. The single published close-up cannot determine the pipe's full centerline in installed coordinates. No numerical dimensions were extracted from these unscaled photographs.

- **R3:** [2008 Scout BMM repair thread](https://www.briskoda.net/forums/topic/494294-is-it-turbo-or-split-hose/) — [installed close-up](https://www.briskoda.net/forums/uploads/monthly_2021_06/70E5ED42-AF07-4013-9F3B-7D50E30C2713.jpeg.ae47bcf386bec47f71af9b53594114b6.jpeg). Local turbo-elbow evidence, companion discussion identifies red elbow and onward hard pipe. Owner reports oil near angle drive; oil location is not a verified pipe centerline. [Video 1](https://youtube.com/shorts/Ekw2sCpZrDg?feature=share), [video 2](https://youtu.be/L8IEMWwvyLw) are leads only; video frames not verified in this research.
- **R2:** 2007 BMM AWD: front-view port orientation plus successful elbow replacement on 2020-12-19. Earlier replies conflict about diagram labels, so use the owner's direct observation and completed repair, not speculation.
- **R4:** 2014 firsthand BMM 4×4 repair, old/new elbow images linked in thread. Confirms elbow removal from above and subsequent completed replacement; not full rigid-pipe trajectory.
- **R9:** [3C0145840C detached pipe photo](https://exist.ua/uk/vag-brand/patrubok-ynterkullera-3c0-145-840-c-23732908/) ([direct image](https://images2.exist.ua/media/images/products/2021/06/2021-14-06_09-10-59_8882974.jpg)); [second photo/listing](https://allegro.pl/produkt/volkswagen-oe-3c0145840c-przewod-chlodnicy-powietrza-625aaf24-b451-4b0e-9274-fc943e96b46d). Shape reference for molded rigid body, end connections and mounting features. Do not scale from guessed connector size or deduce bracket positions in engine frame.
- **R16:** [2010 Octavia II FL Combi BMM 4×4 dismantler listing](https://www.otomoto.pl/czesci/oferta/rura-powietrza-intercoolera-octavia-ii-1z5-lift-2-0-tdi-skoda-2008-2013-ID6HzRxu.html), seller Auto-Complex, part ID 78023, donor stock AC-2025-2489. Declares 6-speed manual KXV, 2010, RHD; close donor, not identical vehicle configuration. No OE number filled in and listing explicitly permits representative photos. Seek stamped part, additional views and installed shots; do not infer hot/cold identity or our gearbox code from listing.
- **R17:** unrelated/insufficient underside image leads: generic Octavia II skid-plate photographs and [intercooler O-ring thread](https://www.briskoda.net/forums/topic/490568-intercooler-o-ring-seals/). Not accepted as BMM AWD route evidence unless engine, gearbox and full path can be verified.

## 5. Geometry contract for subsequent CAD

Define each pipe as a separate functional segment with oriented circular or actual-section ports. Do not derive XYZ from these text descriptions. Express centerline as a sequence of measured points; use discrete end-axis tangents and calibrated bend profiles. Every numerical field below is intentionally unknown (null) pending measurement; qualitative terms describe topology only.

| Datum | Definition | Position / axis / diameter |
|---|---|---|
| H0 | Turbo compressor outlet sealing-plane center | null / null / null |
| H1 | Elbow to rigid hot pipe joint center | null / null / null |
| H2…Hn | Hot rigid pipe bends, transition sections | null / null / null |
| H3 | Rigid hot pipe to terminal hose joint | null / null / null |
| H4 | Lower hot IC port sealing-plane center | null / null / null |
| C0 | Upper cold IC port sealing-plane center | null / null / null |
| C1…Cn | Cold hose/rigid pipe joints and centerline bends | null / null / null |
| CS | G31/G42 sensor mounting pad, axis and screw(s) | null / null / null |
| C2 | Intake flap V157 sealing-plane center | null / null / null |
| B_h[], B_c[] | Mounting boss/hole centers, normals, bolt axes and stand-off heights | null / null / null |

Use distinct IDs for intermediate bends in the implementation (e.g. H2.1, H2.2); these names reserve slots, not a measured bend count. Required additional fields: port ID/OD, seal engagement length, clip groove, section shape, min wall thickness, bend radius, mounting hole diameter, bracket boss envelope, mounting target (engine/gearbox/body), and flexible hose neutral shape. All unknown. Geometry can be provisional for visualization if visibly tagged estimated, but cannot pass an OEM geometry acceptance criterion.

### Measurement / acceptance plan

1. Confirm actual gearbox stamp, VIN-filtered part numbers, and hot/cold port sides. Compare facelift and pre-facelift production dates, FWD/AWD and LHD/RHD donor variants.
2. Obtain continuous installed views: directly underneath with undertray removed, vehicle-left and right wheel-well views, from front backwards, from firewall forwards, and overhead with intake/battery area visible. Include transmission case, bellhousing seam, oil pan, angle drive, axle/propshaft and the actual pipe in overlapping images. Record vehicle orientation; do not use a mirrored image. Underbody capture should only be performed on properly supported/lifted vehicle by a competent person.
3. Capture detached hot and cold pipes with ruler/scale target in the same plane from at least three orthogonal directions, plus close-ups of each molded OE code, ends and brackets. A calibrated scan or CMM measurement is preferred. For nonplanar parts, one photo/scale is insufficient.
4. Register measured features to the companion bellhousing/crankshaft datum frame and installed vehicle pose, record engine mount state and transform. For every datum store source, measured value, uncertainty and applicability. Fit a centerline and section transitions only after endpoints/axes/mounts are available.
5. Determine which segment, if any, is above, below or alongside the gearbox by comparing pipe envelope with gearbox/angle-drive envelope in a common coordinate system (not just 2D overlap). Verify supports and clearances to starter, shift mechanism, DPF/downpipe, axle joints, propshaft, subframe, pendulum mount, fan/shroud, radiator pack, and undertray. Account for hose flex and engine/gearbox motion relative to body.
6. Qualitative acceptance: correct airflow direction and side assignment (recheck against target), independent flexible elbow, rigid hot and cold legs with correct interfaces, intact sensor and clamps, non-mirrored orientation. Quantitative acceptance: calibrated measured mounting/port positions with stated uncertainties and checked package clearance. Do not mark exact OEM routing as validated until step 5 is resolved.

## 6. Sources

- R1 — [Škoda Octavia Mk2 BMM charge-air workshop manual](https://workshop-manuals.com/skoda/octavia-mk2/drive_unit/engine_2.0/103_kw_tdi_pd_2.0/100_kw_tdi_pd/exhaust_turbocharger_g-charger/charge-air_system_with_exhaust_gas_turbocharger_part_2/removing_and_installing_parts_of_the_charge_air_cooling_for_engine_with_engine_identification_characters_bmm/) ([illustration](https://workshop-manuals.com/skoda/octavia-mk2/images/octavia-mk2-2060.png)).
- R2 — [BRISKODA: 7Zap Parts diagram help](https://www.briskoda.net/forums/topic/487567-7zap-parts-diagram-help/?comment=5474242&do=findComment), posts 2020-11-30 and 2020-12-19. Same owner reports installed route then repair.
- R3 — [BRISKODA: Is it turbo or split hose?](https://www.briskoda.net/forums/topic/494294-is-it-turbo-or-split-hose/), 2021-06-05; 2008 Scout BMM owner and experienced BMM owner replies.
- R4 — [BRISKODA: Replacing / Repairing Split Boost Pipe](https://www.briskoda.net/forums/topic/330747-replacing-repairing-split-boost-pipe/?comment=5474034&do=findComment), 2014-10-10–12; completed BMM AWD repair. Also [rear placement observation](https://www.briskoda.net/forums/topic/498239-european-road-trip-car-advice/) (2021-10-13).
- R5 — [Škoda-Parts: 3C0145828K and application years](https://www.skoda-parts.com/spare-part/3c0145828k-pressure-hose-germany-21511.html).
- R6 — [CBDily: 3C0145840C original Škoda BMM/BMP](https://cbdily.cz/produkt/trubka-tlakova-3c0145840c-skoda-original-11092927).
- R7 — [OEMVWShop: 3C0145840C](https://www.oemvwshop.com/3c0145840c-pressure-pipe-p275529/?cid=3054).
- R8 — [OEMWolf: Jetta 2008 BMM-specific C vs BLS H](https://oemwolf.com/volkswagen/local_market/jetta_syncro/2008_jetta/engine/fuel_and_vacuum_pump_compressor_and_turbocharger_page_5.html); cross-model fitment only. [BMM dismantled C pipe listing](https://dezma-auto.ro/958331-tub-intercooler-skoda-20-tdi-bmm-cod-3c0145840c-id399821.html) (indexed, page unavailable when opened; supporting lead).
- R9 — Detached part photo links in section 4; not calibrated.
- R10 — [OctaviaClub: BMM IC-to-intake air pipe 3C0145770E](https://forum.octaviaclub.cz/topic/37920-vzduchov%C3%A1-trubka-intercooler-s%C3%A1n%C3%AD/); owner's tentative part identification.
- R11 — [Autodíly Vojkov: 3C0145770E BLS/BMM/BMP](https://www.autodilyvojkov.cz/73155-trubka-vzduchova-intercooler-3c0145770e).
- R12 — [PartSouq 2008 Touran catalog with 3C0145770E, 3C0145828K, 1K0145803R](https://partsouq.com/en/catalog/genuine/unit?c=Volkswagen&cid=1&q=WVGZZZ1TZ8W101092&ssd=%24%2AKwHL_-7CpryQuZqCkMyX55OHp6C-z8DNzN7xwoqMv6i8sLa-7Ov7vb2xqqqsrbTu6cymiIyIua-puvr06Mispcauyc_MkJeAh5uWmrmD3YmClJCj2tPckNrFzN3Qx5Ccv4XbjN3HgvSQ1dqW3MPJzcuZnoDIzYKAj52XvduM0NvC3aiu2tPf08OQw9qtuq7a09_DjIjPycrS25Xdx4L6_aza09yKm93Hgp_my6zJzdvU3ZjDjIjburKz29TdicOMiNuzsqfb1N2LycCQw9qoqL6ipaeR-ujBr87OyMjGz4KCkI3axdyvsbGi8_rgsLur3IQAAAAARYBgvA%3D%3D%24&uid=12690215&vid=0); analog only.
- R13 — [LLLParts charge-air cooler catalog, BMM entry 1K0145803R](https://www.lllparts.co.uk/product/3c0145828k/pressure-hose-3c0145828k), indexed result; direct page unavailable when reopened.
- R14 — [Škoda-Parts: 3C0145840H BLS](https://www.skoda-parts.com/spare-part/3c0145840h-pressure-tube-genuine-part-12571.html).
- R15 — [Škoda 02Q AWD gearbox removal, S34-1179](https://workshop-manuals.com/skoda/octavia-mk2/power_transmission/gearbox_02q/gearbox_mechanicsoperation_constructiondiff./removing_and_installing_the_gearbox/removing_gearbox_four-wheel_drive_(octavia_ii_and_superb_ii)/).
- R16 — Facelift donor listing in section 4.
- R17 — Non-validated underside leads in section 4.

All references reviewed or indexed on 2026-12-23. No full installed, calibrated, target-specific photo set, CAD or OEM dimensioned drawing was obtained; the open above/below-gearbox question remains a measurement task, not an established fact.
