# BMM — engine/gearbox mounting interface: independent research

Research date: 2026-12-23. Scope: VW EA188 2.0 TDI PD BMM, 02Q (MQ350) manual and 02E (DQ250) DSG. This is an evidence register and proposed geometry contract, **not an OEM dimensioned drawing or machining specification**. No coordinates or dimensions are taken from the existing engine CAD; no existing model geometry is validated by this document.

> **Integration note (2026-12-29):** The current [4×4 transmission model](octavia-4x4.md) and [layout verification](layout-verification.md) already implement an estimated BMM/02Q interface, including the two lower M10 × 50 fasteners. This register preserves independent evidence and open measurement tasks; it does not replace those model parameters or establish OEM coordinates. 02E is comparative evidence only, not a second transmission to implement for the target vehicle. The local mating-plane origin below differs from the [canonical model datum](bmm-datums.md): the axes agree, but converting to model coordinates requires adding the model's mating-plane X coordinate (itself estimated), not redefining the project origin.

## 1. Evidence status and vehicle identification

Use four evidence classes:

- **F** — applicable factory service documentation (including bolt types/count and topology, not dimensions absent from the drawing).
- **C** — spare-parts catalog / identified donor; nominal component data and applicability, not a tolerance drawing.
- **A** — analogous engine, aftermarket adapter or qualitative reference, requiring transfer validation on a BMM.
- **U** — unknown/not measured. Keep null, never silently substitute an estimate.

The target vehicle is Škoda Octavia II FL Combi 4×4, built 09/2009, 2.0 TDI PD BMM 103 kW, six-speed manual. The owner's [vehicle card](https://github.com/ZAYEC77/skoda-octavia-history/blob/main/docs/vehicle.md) records PR G0L and the [open items](https://github.com/ZAYEC77/skoda-octavia-history/blob/main/docs/open-items.md) explicitly mark the gearbox code as not confirmed. The [July 2026 maintenance record](https://github.com/ZAYEC77/skoda-octavia-history/blob/main/docs/maintenance/2026-07-13.md) records replacement of the LuK clutch and dual-mass flywheel, but no kit part number. No personal VIN is reproduced in this public-facing research.

| Gearbox | Applicable vehicle/engine | Factory production interval | Evidence |
|---|---|---|---|
| 02Q KDL | 2.0 TDI PD 103 kW, 4WD | 06/2007–12/2007 | F [S1] |
| 02Q KNP | same | 12/2007–05/2009 | F [S1]; BMM donor [S2] |
| 02Q KXU | same | 06/2009–05/2010 | F [S1, S3]; BMM donor [S4] |
| 02E LQV | BMM 103 kW DSG, 2009 Octavia donor | Not inferred here | C [S5] |

**KXU is the most likely factory gearbox for the target car**, not a verified code for the currently installed unit. Read three-letter code and date stamp on gearbox or vehicle data sticker / VIN-specific OEM catalogue [S6]. KNP precedes the target manufacturing month. Do not infer that any arbitrary gearbox with 02Q/02E prefix has the same bellhousing or fitment.

## 2. Factory mounting topology

### 02Q — figure N34-11723

Octavia II / Superb II, front- and four-wheel drive [S7]. Bolt nominal diameter and length in mm (not drill diameter, depth, clearance, thread pitch or coordinate). Group numbers are factory diagram identifiers, not unique per-hole identifiers.

| Figure position | Bolt | Qty | Remark |
|---|---|---:|---|
| 1 | M12 × 55 | 1 | M8 threaded stud extension |
| 2 | M12 × 50 | 1 | |
| 3 | M12 × 165 | 2 | Also secures starter; M8 stud extension |
| 4 | M10 × 105 | 1 | |
| 5 | M10 × 50 | 2 | |
| 6 | M12 × 65 | 1 | Inserted from engine side |
| A | Alignment sleeve | 2 | Locates the mating components |

Total: eight fasteners in the listed group, five M12 and three M10, including two dual-purpose starter fasteners. Do not count sleeves as additional bolt positions; determine whether they coincide with fastener axes. The alternate VW Eos service figure [S8] uses the same illustration number but lists differing fastener lengths. Use vehicle/variant-specific allocation rather than merging all tables.

### 02E — figure S34-1092

Octavia II 1.9 TDI, 2.0 TDI and 2.0 TFSI group [S9]. This table includes two separate starter-to-gearbox fasteners.

| Figure position | Bolt | Qty | Remark |
|---|---|---:|---|
| 1, 2 | M12 × 55 | 2 | |
| 3 | M10 × 45 | 1 | Starter to gearbox |
| 4 | M12 × 55 | 1 | Accessible after starter removal |
| 5 | M10 × 40 | 1 | Starter to gearbox |
| 6 | M12 × 65 | 1 | |
| 7, 8, 9 | M10 × 50 | 3 | |
| 10 | M12 × 65 (M12 × 70 AWD) | 1 | Inserted from engine side |
| A | Alignment sleeves | — | Locating feature |

Eight engine/gearbox fasteners plus two dedicated starter fasteners; exact mapping of corresponding axes between 02Q and 02E is **U**. Their ability to be mounted to BMM variants is evidence of a shared block interface, not proof of identical casting outlines, all hole positions, starters or axial stack-ups.

### Other interface features

Factory 2.0/103 kW TDI PD engine repair document [S10] identifies the rear sealing flange, G28 sensor/rotor, dual-mass flywheel and intermediate plate. The plate locates at the sealing flange and alignment sleeves (figure S13-0541). It is a useful independent 2D reference for the portion that it covers, not necessarily a full flange template. Model its geometry separately; do not assume it represents every bolt or all contact pads. Distinguish the main gearbox flange from the AWD angle-drive support: on DPF-equipped Octavia II, the carrier uses three M10×21, two M10×45 and one M10×62 bolts in the service table [S11]. Exact carrier hole positions and its contact surfaces remain U.

## 3. Externally supported dimensions and reference parts

| Feature | Value | Class / limit |
|---|---|---|
| 02Q engine/gearbox fasteners | M12 and M10 as listed above | F [S7] |
| 02Q alignment sleeves | 2 | F [S7] |
| Candidate engine-block sleeve | 028 103 039 A, nominal catalog designation 14.15 × 21 mm, qty 2 | C [S12, S13]; catalog related BMM applications; verify target car and actual OD/ID/length and fit. Do not treat 14.15 as a measured bore. |
| 02Q KXU-compatible clutch housing | 02Q 301 107 AA (catalog replacement candidate) | C [S14]; supplier lists KXU with many other gearbox codes and both G0K/G0L. Not necessarily original casting suffix; verify casting and date. |
| BMM crankcase candidate | 03G 103 011 E (earlier application), 03G 103 011 T (related BMM Jetta listing) | C [S12]; exact applicability to target BMM uncertain. |
| Candidate cover plate | 038 103 648 G (BMM listed in Golf Variant), other variants exist | C [S15]; may be only a small cover, not full intermediate plate. Verify the actual part and opening topology. |
| 02Q clutch friction diameter | 240 mm (BMM-compatible 02Q replacement listing) | C [S16]; not flywheel outside/ring gear diameter or bellhousing ID. |
| 02Q drive flange | 107 mm, KXU | F [S3]; axle datum only, not a flywheel or bellhousing diameter. |
| Upper block bolt pitch | M12×1.75 and lower M10×1.5 in related TDI adapter instructions | A [S17]; verify actual BMM threads and individual fastener orientation. |
| Absolute coordinates of every bolt and dowel relative to crank axis | Unknown | U |
| Bolt bore ID/counterbore/seat, sleeve protrusion and depth, starter axis, mating stack-up, contact-pad profile, block length | Unknown | U |

No numerical hole center or center-to-center distance was independently measured or transcribed from a legible BMM dimensioned source. The tables do not establish tolerances. A supplier's product/package envelope is not a casing dimension drawing. Do not confuse engine-block alignment sleeves with internal gearbox housing-to-housing locating sleeves.

## 4. CAD/DXF and dimensioned drawing leads

### Highest-priority dimensional reference: VW industrial TDI drawing

- [S18] [Four-page scanned drawing PDF (tdi_engine_cad_drawing_small.pdf)](https://www.haywood-sullivan.com/vanagon/TDI/tdi_engine_cad_drawing_small.pdf), PDF title identifies 028100051F.tif. It is a related older 1.9 TDI industrial drawing, not identified as BMM/EA188. The PDF is indexed and its existence verified, but this research run could not reliably read the raster dimension callouts (text extraction was empty and browser PDF export timed out). **No values are transcribed from it.**
- [S19] Historical adapter builders use this drawing as an engine-side bolt-pattern reference. [S20] A more recent comparison with a scan reports small discrepancies. Therefore it is a valuable candidate for determining approximate coordinates on common axes, not evidence that the exact BMM pattern matches.
- Obtain the original high-resolution PDF. Locate the flywheel-end view, choose the dimensioned crank axis, identify datum and units and transcribe dimension chains. Independently recompute and check sign/orientation and closed chains. Record sheet/page and drawing revision for each value. Any industrial-only dimensions remain A until independently checked against BMM. Do not scale an engineering illustration as if it were a certified drawing.

### Aftermarket adapter evidence

- [S17] TD Conversions installation guide, figure 4: engine-side mounting of 1.9/2.0 TDI adapter, identifies two factory dowels (including one threaded-hole / one through-hole location in the adapter representation) and explicitly warns that sump bolt layouts vary between TDI versions. This is a useful correspondence guide for the upper block vs lower sump pattern, not a BMM coordinate table.
- [S21] Commercial adapter for 1.9/2.0 TDI advertises CMM-derived hole positions. Manufacturer does not disclose the coordinate data in the reviewed listing.
- [S22] G96.31 Porsche-to-TDI AHU open-source-project thread states its author developed interface CAD based on the industrial drawing and is willing to share drawings. No downloadable, validated BMM-specific DXF/STEP was recovered.
- Specific searches for 02Q/02E bellhousing STEP, GrabCAD CAD, DXF/DWG plates and BMM bolt coordinate tables did not produce an inspectable validated BMM file in this run. Do not create a DXF containing assumed centers or label an adapter CAD as OEM.

### Alternative physical reference

A damaged KXU-compatible empty clutch housing or a bare BMM block may be measured independently of the complete car. A verified BMM intermediate plate can be flatbed scanned with a known ruler/grid as a lower-cost intermediate step; its openings may be incomplete, asymmetric or oversized. A KXU donor casting and a DSG BMM donor should be used to cross-check shared locating and screw axes, not assumed to have identical overall exterior.

## 5. Proposed independent coordinate system

Define an engine-local right-handed frame (proposal, not claim about existing project coordinates):
- Datum A: machined engine-block contact plane on transmission end (X=0). Where the plate actually separates mating parts, capture plate thickness and gearbox contact plane separately; do not force them to coincide.
- Datum B: crankshaft axis. O=(0,0,0) is its intersection with A; +X points out of engine toward transmission.
- +Z is toward cylinder head along cylinder axes projected onto A (not vehicle gravity if engine tilted).
- +Y = +Z × +X. Looking from gearbox toward engine, +Y appears right and +Z up.
- Register both dowel axes to B and A, and use independent signed feature/top-side anchors to resolve clocking and eliminate accidental reflection. Rigid proper rotations only (det R = +1). When comparing opposing faces, express both in the same frame, not in uncorrected camera view.
- Establish the crank axis from machined crank/shaft bearing reference, not from starter ring silhouette, clutch disc edge, or envelope centroid.

Model interface sets independently:
1. BMM block attachment features and dowels
2. lower sump attachment features
3. 02Q-specific bellhousing and starter
4. 02E-specific bellhousing and starter
5. intermediate plate and sealing flange / G28
6. flywheel/clutch/input-shaft axial envelope
7. 4WD angle-drive support and nearby clearance envelope

Use OEM diagram IDs to label each hole separately (e.g. 02Q-3a, 02Q-3b; 02Q-5a, 02Q-5b). Do not assign which one is front/rear until the actual figure orientation is registered.

### Machine-readable contract proposal (illustrative schema, not implemented)

```yaml
interface: BMM-engine-gearbox
units: mm
axes:
  x: toward_gearbox
  z: toward_cylinder_head
  y: z_cross_x
datum:
  engine_mating_plane_x: 0  # chosen local origin, not OEM engine length
  crank_axis_direction: [1, 0, 0]
  gearbox_mating_plane_x: null
  intermediate_plate_thickness: null
engine_dowels:
  - id: A1
    center_yz_mm: [null, null]
    nominal_part: "028103039A"
    nominal_catalog_size_mm: [14.15, 21]
    bore_diameter_mm: null
    sleeve_protrusion_mm: null
    evidence: catalog_candidate
  - id: A2
    center_yz_mm: [null, null]
    nominal_part: "028103039A"
    nominal_catalog_size_mm: [14.15, 21]
    bore_diameter_mm: null
    sleeve_protrusion_mm: null
    evidence: catalog_candidate
gearbox_02q:
  candidate_code: KXU
  code_verified_for_target: false
  fasteners:
    - {id: "1",  nominal: M12x55,  center_yz_mm: [null, null]}
    - {id: "2",  nominal: M12x50,  center_yz_mm: [null, null]}
    - {id: "3a", nominal: M12x165, center_yz_mm: [null, null]}
    - {id: "3b", nominal: M12x165, center_yz_mm: [null, null]}
    - {id: "4",  nominal: M10x105, center_yz_mm: [null, null]}
    - {id: "5a", nominal: M10x50,  center_yz_mm: [null, null]}
    - {id: "5b", nominal: M10x50,  center_yz_mm: [null, null]}
    - {id: "6",  nominal: M12x65,  center_yz_mm: [null, null]}
  starter_axis_yz_mm: [null, null]
gearbox_02e:
  reference_donor_code: LQV
  common_block_feature_mapping: null
  fasteners:
    - {id: "1", nominal: M12x55, center_yz_mm: [null, null]}
    - {id: "2", nominal: M12x55, center_yz_mm: [null, null]}
    - {id: "3", nominal: M10x45, center_yz_mm: [null, null], scope: starter}
    - {id: "4", nominal: M12x55, center_yz_mm: [null, null]}
    - {id: "5", nominal: M10x40, center_yz_mm: [null, null], scope: starter}
    - {id: "6", nominal: M12x65, center_yz_mm: [null, null]}
    - {id: "7", nominal: M10x50, center_yz_mm: [null, null]}
    - {id: "8", nominal: M10x50, center_yz_mm: [null, null]}
    - {id: "9", nominal: M10x50, center_yz_mm: [null, null]}
    - {id: "10", nominal: M12x65, awd_nominal: M12x70, center_yz_mm: [null, null]}
  starter_axis_yz_mm: [null, null]
axial_stack:
  crank_flange_x: null
  flywheel_ring_gear_outer_diameter: null
  flywheel_ring_gear_x_range: null
  input_spline_x_range: null
```

For each measured feature extend the record with source URL, part/casting identity, view direction, original dimension, measurement method, uncertainty, timestamp, axis and whether threaded, thru, dowel or shared. Preserve source raw coordinates and transformed coordinates. Never turn missing values into zeros.

## 6. Validation and next modeling steps

1. Confirm target transmission marking and OEM casing/plate part numbers. Prefer direct BMM and KXU measurements over a generic TDI pattern.
2. Recover and digitize S18; compare with the S7/S9 and S17 qualitative diagrams. Classify common vs variant-specific holes. Verify any inferred centers with at least two independent physical or dimensioned anchors.
3. Capture rear of block with sump, intermediate plate and flywheel distinguishable; use a normal-to-plane image with a scale in the same plane and a second independent dimension, or a calibrated scan. Measure both dowel centers, their spacing, bore diameters, crank center, top-side orientation and all screw axes. Use machined surfaces only for fitting. Report residuals and measurement uncertainty; do not pretend a perspective image yields exact positions.
4. Map corresponding features using a proper rigid transform; check residuals per axis individually. Different sump outlines and starter-specific features must not be forced into the common pattern.
5. Measure axial stack (block surface, plate thickness, crank flange, flywheel, ring gear and starter pinion, input shaft and clutch). Measure case cavity and external boundaries separately; contact faces do not determine full gearbox depth.
6. Only then create a verified interface sketch and DXF/STEP with one unit convention; preserve evidence and variant IDs. Educational reconstruction can label derived/estimated coordinates and uncertainty; a manufacturing interface needs OEM tolerances or independently validated metrology and is outside this research.
7. When integrating into CAD, regression-test defined datum, no mirrored pattern, documented fastener counts, common feature coincidence for shared axes, separate variant-specific starter/sump features, valid solids, clearances and export consistency. Do not change motion/physics or other parts solely to match an unverified reference. All existing CAD, collision and CI gates remain unchanged.

## Sources

- S1. Škoda 02Q factory service manual, [Octavia II gearbox identification and allocation](https://workshop-manuals.com/skoda/octavia-mk2/power_transmission/gearbox_02q/technical_data/identification_of_the_gearbox/identification_characters_aggregate_assignment_ratios_filling_capacities_%28octavia_ii%29/).
- S2. [BMM KNP 11/2008 donor](https://www.ateam-automotive.com/en/part/skoda/octavia/gearbox/15092649).
- S3. Škoda 02Q/0FB, edition 06/2014, [Czech factory manual PDF](https://epowering.cz/data/vozidla/skoda-octavia-3/P%C5%99evodovky/P%C5%99evodovka_02Q_a_0FB.pdf), KXU/KXV allocation; [indexed English copy](https://www.scribd.com/document/814369653/Gearbox-02Q-anf-0FB).
- S4. [KXU BMM donor listing](https://motorycaja.es/piezas-vehiculos/4492-caja_cambios_kxu_skoda_octavia_combi_1z5_bmm.html); [KXU 4×4 related part listing](https://www.vwaudi.cz/prevodovka-mechanicka-6-stup-pro-pohon-vsech-kol-kxu-4x4-4motion).
- S5. [BMM LQV 02E 300 052 donor](https://www.varaosahaku.fi/en-se/pb/Search/Car-parts/s1/Skoda/SKODA-OCTAVIA-1Z/2005_2013/Gear-box-%26-Drive-axle-%26-Middle-axle/Automatic-gear/_/ID-70345036/02E-300-052).
- S6. [02Q gearbox identification stamp location](https://workshop-manuals.com/skoda/octavia-mk2/power_transmission/gearbox_02q/technical_data/identification_of_the_gearbox/location_on_the_gearbox/).
- S7. [02Q bellhousing fastener group, factory figure N34-11723](https://workshop-manuals.com/skoda/octavia-mk2/power_transmission/gearbox_02q/gearbox_mechanicsoperation_constructiondiff./removing_and_installing_the_gearbox/installing_gearbox_front-wheel_drive_and_four-wheel_drive_%28octavia_ii_and_superb_ii%29/tightening_torques/).
- S8. VW Eos [Quick Reference Specification Book, October 2012, p. 49](https://static.nhtsa.gov/odi/tsbs/2012/MC-10073697-2280.pdf#page=57), alternate application.
- S9. [02E bellhousing fastener group, figure S34-1092](https://workshop-manuals.com/skoda/octavia-mk2/power_transmission/gearbox_02e-dsg/gearbox_mechanicsoperation_constructiondiff./removing_and_installing_the_gearbox/install_gearbox_%28octavia_ii%29/tightening_torques/).
- S10. [2.0 TDI PD sealing flange, flywheel and intermediate plate, figure S13-0541](https://workshop-manuals.com/skoda/octavia-mk2/drive_unit/engine_2.0/103_kw_tdi_pd_2.0/100_kw_tdi_pd/enginecrankshaft_group_pistons/removing_and_installing_sealing_flange_and_flywheel/).
- S11. [02Q AWD angle gearbox support, DPF branch](https://workshop-manuals.com/skoda/octavia-mk2/power_transmission/gearbox_02q/gearbox_mechanicsoperation_constructiondiff./removing_and_installing_angle_gearbox/install_angle_gearbox/tightening_torques/).
- S12. [Related Jetta BMM block catalog, locating sleeve qty 2](https://oemwolf.com/volkswagen/local_market/jetta_syncro/2008_jetta/engine/cylinder_block_and_head_page_4.html).
- S13. [Locating sleeve nominal size 028103039A](https://www.oemvwshop.com/028103039a-dowel-sleeve-size-14-15x21-p223651/).
- S14. [02Q301107AA clutch housing applicability](https://www.oemvwshop.com/02q301107aa-clutch-housing-p226578/?cid=65055).
- S15. [BMM cover plate catalog](https://oemwolf.com/volkswagen/local_market/golf_variant_4motion/2008_golf_variant/engine/cylinder_block_and_head_page_4.html).
- S16. [BMM-compatible 02Q replacement flywheel / 240 mm clutch](https://www.dli-teknik.se/index.php?action=addprod&cat=32&lang=en&s1cat=284&section=products&showprod=6677&subsection=7).
- S17. [TD Conversions 1.9/2.0 TDI adapter installation document](https://manuals.plus/m/41542337e6377abd0f8d3f0c2485a3fb9ba9259cf1fbaf8c5688cb42bec4e1af), figure 4 (related engine family; not factory BMM).
- S18. [Industrial TDI scanned drawing, 4 pages](https://www.haywood-sullivan.com/vanagon/TDI/tdi_engine_cad_drawing_small.pdf).
- S19. [Historical adapter discussion referencing industrial drawing](https://www.peachparts.com/shopforum/diesel-discussion/152263-vw-tdi-engine-into-w123-wagon-update-2.html).
- S20. [Recent scan comparison and industrial drawing attachment](https://forum.ih8mud.com/threads/1993-hilux-surf-1-9tdi-swap.1375983/).
- S21. [Aftermarket 1.9/2.0 TDI adapter supplier and CMM claim](https://tdconversions.com/en-ca/products/vw-1-9-2-0-tdi-to-ford-small-block-v8-adapter-kit).
- S22. [Porsche G96.31 / TDI AHU adapter CAD project](https://www.thesamba.com/vw/forum/viewtopic.php?t=797765).
