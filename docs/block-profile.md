# Cast block profile (v0.4)

The previous rectangular envelope is replaced by overlapping cylinder barrel envelopes, a deck, external ribs, longitudinal skirt walls, sump rails and bearing-web bridges. Head-bolt holes are schematic. The reference screenshots depict a related BMP engine, so only qualitative casting features are used. All new dimensions are explicitly estimated in cast_block_model. The oil passages and local coolant openings are estimates. The full water jacket and OEM surface geometry remain unknown.

The viewer starts with a solid block. Use the block opacity control to inspect the cranktrain and the sealing interfaces.

## Timing supports and skirt

Estimated longitudinal walls join the barrel envelopes at |Y| = 42–50 mm. Horizontal rails, diagonal webs and drilled bosses follow the supplied bare-block photographs. The accessory, turbo and oil filter seating planes are retained. The timing-end web carries the tensioner and water pump seats. A projecting ear on the head carries the guide roller bolt. See [timing-side mounts](belt-wheel-face-refinement.md#timing-side-mounts). The exterior defaults to solid in the current viewer, with independent cutaway controls.

## Crankcase interfaces

Use the crank centreline and the deck as datums. Positive X points towards the gearbox. The reference [PD workshop overview](https://workshop-manuals.com/skoda/octavia-mk2/drive_unit/engine_2.0/103_kw_tdi_pd_2.0/100_kw_tdi_pd/enginecrankshaft_group_pistons/removing_and_installing_sealing_flange_and_flywheel/) shows both covers and seals, the G28 rotor and the pickup. The rear flange, seal and rotor form one service unit. Their separate meshes make the relative motion visible. The pickup stays on the cover and the rotor follows the crank 1:1. Its track is schematic and has no assigned signal pattern or calibration.

All dimensions here are estimates fitted to the current assembly. Recessed covers register at |X| = 193 mm and finish at 199 mm, leaving 0.5 mm before the timing sprocket. The sealing lips use the modeled 40 and 90 mm shaft diameters with 0.12 mm radial visualization clearance. A real flexible seal bears on its running surface. The bolt pattern, integrated heads, locating shanks and pickup connector are illustrative. Front flange dowel sleeves and the gearbox intermediate plate remain unresolved.

The skirt has rounded shoulders and inclined webs rising into the cylinder jacket. Four estimated pressed cups sit in counterbores opening into local coolant passages at Y = 50 mm. Two estimated hollow locating sleeves share bolt centres at X = ±88 mm, Y = −49 mm. They enter both block and head through the gasket. The number and positions of these cups and dowels are provisional. No coolant circulation is implied.

## Manual gearbox installation and remaining block fittings

The eight remaining inventory rows add 26 solids to the assembly. This completes the block group at the inventory level. All new casting dimensions, drill paths, tooth profiles and installation depths are estimated. The supplied photos guide the rib layout, deck windows, sensor clearances and mounting ears. Some deck openings are blind. Local pockets at the cups and drain meet selected deck windows. The lettering and casting numbers were left off because the photos do not establish a single casting revision.

* **block.017** Four grooved halves back onto the faces of the third saddle and cap. Their 1.85 mm thickness leaves 0.15 mm to each crank cheek in the current stack.
* **block.025–026** The [PD service diagram](https://workshop-manuals.com/skoda/octavia-mk2/drive_unit/engine_2.0/103_kw_tdi_pd_2.0/100_kw_tdi_pd/enginecrankshaft_group_pistons/removing_and_installing_sealing_flange_and_flywheel/) identifies the two-mass flywheel and offset holes. The [LuK application note](https://www.techtips.ie/LuK/clutch-and-dual-mass-flywheel-identification.pdf) includes BMM. Both masses, the estimated 132-tooth starter ring and six bolts rotate rigidly together in the unloaded demonstration. A shared pattern indexes the crank and flywheel. The turbo feed clears the wheel above the gear and returns to the original adapter port. See the [02Q clutch](octavia-4x4.md) for the pressure plate and hydraulic release. Flywheel springs and the automatic drive plate are outside the study.
* **block.028 and .030** Two service plugs terminate the gallery extensions. Hollow gearbox locating sleeves fit the two new cast ears. These are separate from the deck sleeves.
* **block.031–032** Each jet uses a bent hollow tube, annular eye and cross-drilled retaining valve. The pressure overlay follows the additional drillings to the tip. The return is illustrative. There is no pressure or atomization solver.
* **block.033** One external hex plug fits a drilled boss on the radiator side. Its location and count are provisional.

The viewer has independent flywheel and oil jet controls. The thrust washers follow the bearing controls. The block control includes the gallery plugs and gearbox dowels.

## Block detail pass

All 34 block rows now have named geometry. The four spring and ball pairs and the magnetic band bring the complete assembly to 329 bodies. The viewer distinguishes machined deck and filter lands from the dark casting. The asymmetric hose necks, bolt bosses, rib layout and port contours follow the supplied photographs by eye. Hole locations, depths and the local water cores are estimates.

* **block.006 and .034** use separate 70 mm pistons with the MAHLE replacement dimensions recorded in the catalog. The [workshop installation drawing, V13-1204](https://workshop-manuals.com/volkswagen/golf-estate-mk5/4_cylinder_diesel_engine_2_0_l_engine_2/pistons_and_conrods/piston_rings_cylinder_bore_and_piston_installation_position/) places the larger inlet pocket towards the flywheel on 1–2 and towards the pulley on 3–4. Pocket size, skirt clearance notch, annular gallery and two drillings are estimated. The [head and cam](cylinder-head.md) now follow the same order.
* **block.024 and .025** add a stamped rotor with a separate smooth magnetic band, a stepped flywheel drum, access recesses and three clutch locating pins. Both rotor parts follow the shaft. The magnetic signal and damper dynamics remain outside this model.
* **block.027–029 and .033** include the formed cup bases, split head sleeves and plug shoulders, tool drives and thread runouts. Threads are represented by envelopes.
* **block.032** shows the ball off its seat above the spring, allowing the illustrative oil path to pass around it. The spring and ball remain fixed during animation.

## BMM bare casting • crankcase revision

Use the [local crank frame](bmm-datums.md). This pass replaces the repeated
skirt lattice with separate paths traced qualitatively from the owner's
bare BMM images. The manifold view reads from +X to −X. Its long diagonal
rises from the gearbox end of the lower rail to the central upper junction.
Shorter diagonals branch back towards the timing side. Five rounded bays
are recessed 3 mm into the nominal 8 mm wall, retaining 5 mm at the floor.
On the radiator face, the rib fan connects the accessory-side feet to the
lower filter region. The −Y wall retains its full thickness around the oil
drillings. The existing service bosses are drilled after the webs are cast.

Six drafted panels rise from the skirt towards the barrels between the
main webs. The two radiator-side bays nearest the gearbox retain the
filter landing and oil return instead. The pan joint, deck, core plugs,
dowel and bore coordinates are unchanged. Neither the depth of a bay nor
the location of a blind hole can be measured from these oblique images.
These are visual estimates, not tooling dimensions. The original BMP
reference still informs the underlying barrel and skirt envelopes.

## BMM upper jacket and transmission end

The bare N14 views guide the returns below the head joint, upright
reinforcements, raised cup surrounds and the flared roots of the side
bosses. The gearbox-side photograph shows an asymmetric edge, a recessed
area above the seal and triangular webs. Perspective and the remaining
hardware obscure the depth of the casting. Profiles, radii and thicknesses
are estimates. The existing local coolant cores, deck windows and bore
centres are retained. The exterior does not establish the full internal
water volume or the flow between cylinders.

The [interface research in PR #30](https://github.com/ZAYEC77/bmm-engine-3d/pull/30)
at 2620bf50 separates fastener types from hole geometry. The 02Q group
in N34-11723 lists five M12 and three M10 fasteners and two locating
sleeves. The group alone does not identify measured hole centres, the
threaded side, sleeve fit or the position of each casting lug. Do not add
two bolt axes for the sleeves or infer a drill size from the nominal thread.

For this visual fit, the local origin is the intersection of the crank
axis with the estimated engine contact plane. In model coordinates
`end_point(depth, y, z) = (END_FACE - depth, y, z)`. Depth is positive
into the block. The local +X axis still points towards the gearbox.
The block and bell share the same Y,Z signs. Viewed from the gearbox,
+Y points right. The current END_FACE of +199 mm is derived from the
sump rail, not an independent BMM measurement.

Three upper bosses use the first three existing 02Q shell centres as
visual constraints. The 6 mm pilot radius and 17 mm recess depth are
placeholders. The two lower wing returns tie into the existing locating
ears. The seal pocket is machined after the crown joins the block.
The 02Q closure is described below. The full fastening stack, lower
starter thread support and 02E interface remain outside this reconstruction.

## Installed 02Q flywheel enclosure

The [PD workshop drawing S13-0540](https://workshop-manuals.com/skoda/octavia-mk2/images/octavia-mk2-1786.png)
locates the stationary intermediate plate (6) between the rear seal carrier
and the flywheel. [S13-0541](https://workshop-manuals.com/skoda/octavia-mk2/images/octavia-mk2-1787.png)
shows its location on the sleeves. The 4x4 removal procedure illustrates the
small shield at the differential with a [front-drive view](https://workshop-manuals.com/skoda/octavia-mk2/images/octavia-mk2-4689.png).
The [Octavia 1Z catalog](https://oemwolf.com/skoda/czech_republic/octavia/2010_for_vins_from_1z_a_000_001/engine/cylinder_block_and_head_page_4.html)
lists 03L 103 647 F and 038 103 648 H for G0L from 29 May 2009.
Check the VIN before using either reference for procurement.

* `accessory.149` spans X = 199–199.5 mm. The clutch housing land
  accommodates the sheet while retaining the differential register and
  coaxial shafts. It closes the −Y starter pocket on the engine side
  and the exposed sector above the sump. The starter still enters from +X.
* `accessory.150` covers the separate +Y opening on the engine side.
  Its 0.7 mm sheet includes a formed bead and a simplified screw.

Both contours, thicknesses, hole centres and fastener reaches are fitted
estimates. [N34-11723](https://workshop-manuals.com/skoda/octavia-mk2/images/octavia-mk2-4696.png)
identifies two shared starter fasteners. The model follows their common axes
with unthreaded shanks. The lower shank stops just beyond the plate.

Run `python -m pytest tests/test_flywheel_plates.py tests/test_gearbox.py tests/test_oil_installation.py`
to check the flange stack, exposed sectors, sleeve clearances, through holes,
starter pilot, flywheel sweep envelope, small guard and lower pan bolts.

## Long faces and pan rail of the BMM block

Catalog `block.001` remains one casting. In the owner's [N14 photos](../specs/bmm-photo-landmarks.json) the manifold side reads from +X to −X. The long upper ledge, diagonal rib from the gearbox end and four jacket fields are visible on that side. The radiator view shows the thermostat foot, rising fan of ribs, filter support and an arch in the lower return. Compare the [BMM bare block, Autokoma, stock 9287275](https://www.autokoma.sk/blok-motora-audi-skoda-seat-vw-2-0-tdi-bmm/) for the depth of the upper cast lands and the [EkoDíly front](https://www.ekodiely.sk/galeria/produkty/max/2022/11/22/90340712826-1669128558.jpg) and [oblique](https://www.ekodiely.sk/galeria/produkty/max/2022/11/22/86524600041-1669128586.jpg) views for the rib roots and lower arch. The [latter listing](https://www.ekodily.cz/e-shop/1532852-motor-regenerovano-20-tdi--bmp-bmm-brt-vw-seat/) covers BMP, BMM and BRT together and is only a visual cross-check.

This revision supersedes the individual pocket outlines above. The areas between the webs now share recessed floors. From the nominal 8 mm wall the rear floor retains 5 mm, the lower radiator-side floor 5.5 mm. Its upper edge stays below the oil galleries. Drafted webs narrow towards their crests at |Y| = 101–102.5 mm. The front lower return rises to Z ≈ −71 mm around X ≈ 96 mm. The opposite return leaves a seat at Y = 95 mm for the turbo stay. The bevel-drive pads register at Y = 106.5 mm. The jacket feet rise from the shoulders to separate groups of posts. The sump joint remains at Z = −102 mm, with the same crank, deck, bore and core-plug datums. The junction near X = 4, Z = −42 carries the dipstick guide instead of a spare blind boss. All profile coordinates, drafts, radii and thicknesses are fitted estimates. These photographs cannot establish the foundry tooling, exact wall sections, casting revision or interior of the water jacket.

## Oil pan and common joint

This revision follows the owner's 1Z engine photographs, with +X towards
the 02Q gearbox, −Y towards the radiator and +Y towards the manifolds.
The [vehicle record](https://github.com/ZAYEC77/skoda-octavia-history/blob/main/docs/vehicle.md)
identifies the 2009 BMM and QG1. The [Škoda parts listing](https://www.skoda-dily.cz/nahradni-dil/03g103603ad-olejova-vana-tdi-skoda-10055.html)
includes BMM PD 4×4 from November 2008 to May 2010. We used 03G 103 603 AD
as a service part shape reference. The [1Z catalog](https://oemwolf.com/skoda/czech_republic/octavia/2009_for_vins_from_1z_9_000_001/engine/cylinder_block_and_head_page_4.html)
includes a QG2 restriction. That entry alone cannot establish the original
suffix or a blanking plate on this car. The model retains G266.

| View | Features transferred to the model |
| --- | --- |
| [Radiator side](https://assets.globalparts.co.uk/assets/jpg/2024/12/03g103603ad-1/oil-sump-pan-volkswagen-audi-seat-skoda-2-0-tdi-engine-sku-03g103603ad-photo-1.webp) | Short fins between shallow flutes, rounded heel and a higher section of floor |
| [Underside with sensor](https://a.allegroimg.com/original/119dc8/57a81d2249ebbbf486778a946aa9/Audi-VW-OE-03G-103-603-miska-olejowa) and [manifold side](https://lsgauto.bg/image/cache/catalog/fu/2024/10/2/karter-skoda-octavia-ii-1z-0-804479567-800x800.JPG) | Two long tool channels, side drain, sensor in a horseshoe recess with the socket pointing towards +Y |
| [End faces](https://www.europaparts.com/engine-oil-pan-03g103603ad.html) and [casting core](https://cdn.autoparts24.eu/images/F/0001/281582/647d4e8620bc2/preview.jpg) | Return at the pump end, shoulder below the gearbox, separate pillars for the three sender screws |

**Estimated geometry in mm.** Use the crank centreline and the joint
at Z −102 to compare views. The applied bead occupies 1 mm and the
398 × 190 flange extends from Z −103 to −109. The 20 vertical fasteners
share drilling centres across the flange, seal path and block. Seven run
along each long face, two across the timing end and four across the 02Q
end. The existing pair of 02Q horizontal lower bolts is retained. The
additional corner web is undrilled pending evidence for this installation.

The radiator shelf is at Z −182, the deep floor at −194. The rolled
transition also appears on the inside. The strainer starts at Z −180,
10 mm above the inner floor. The additional 24 mm of pickup tube is
vertical. The pump port and bend stay fixed. The oil overlay takes both
endpoints from the same dimensions. The baffle clears both drain returns.
The dipstick enters through the front of the block, as described in the
[installation notes](layout-verification.md#посадка-напрямної-щупа-в-блоці-bmm).

The M14 × 1.5 × 22 drain plug seats at (−12, 109, −182) with the
shank extending towards −Y. G266 seats at (100, 13, −174).
The [service ring](https://www.harryseuro.co.nz/products/oil-level-sensor-o-ring-038103196)
has a 41 mm bore and 4 mm free section. The installed height of 3 mm
is estimated. The [three M6 × 28 screws](https://www.ecstuning.com/b-genuine-volkswagen-audi-parts/bolt-priced-each/n91065201/)
enter blind posts. Screw drives and threads are schematic. The two
loom clips sit on estimated raised pads. Wiring is outside this change.

Check the sections, complete seal footprint, Ø15 vertical tool paths,
blind holes, 02Q contact and pickup clearance in the casting and oil tests.
Repeat the STEP round trip with a relative volume tolerance of 1e−6.
The photo fits do not establish exact casting thickness, oil capacity,
oil level marks, access with all vehicle equipment installed or road clearance.
