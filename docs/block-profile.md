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
This does not implement the full fastening stack, lower starter mounts,
intermediate plate or an 02E interface. Neither the gearbox variant code
nor the fit of the charge pipes follows from this geometry.
