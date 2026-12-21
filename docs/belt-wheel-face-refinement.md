# Belt wheel face refinement — estimated CAD reconstruction

BMM-specific evidence: [Skoda timing drive service overview](https://workshop-manuals.com/skoda/octavia-mk2/drive_unit/engine_2.0/103_kw_tdi_pd_2.0/100_kw_tdi_pd/enginecrankshaft_group_pistons/disassembling_and_assembling_engine/removing_and_installing_toothed_belt_for_engine_with_engine_identification_characters_bmm/) identifies separate cam hub, tensioner eccentric, guide roller, coolant pump and crank vibration damper. [SEAT BMM auxiliary drive overview](https://workshop-manuals.com/seat/leon-mk2/enginecrankshaft_group_pistons/4_cylinder_tdi_diesel_engine_with_pump_injector_unit_2_0_lit/poly_v_belt_mechanism_components_overview/) identifies pulley/damper fasteners. [BMM replacement catalog](https://rozrzad.pl/pl/c/2.0-TDI-BMM/2153/1/desc) lists timing/water pump kits. These establish architecture, not measured face dimensions.

This increment uses subtractive, estimated turned face reliefs with sloping walls, three blind cam mounting impressions, and four blind damper fastener impressions. All current bore, belt-contact, rear mounting, axes, pitch radii, tooth profiles, component identities and rotation ratios are retained. The existing red index is shortened and moved to the retained outer face. No independent hub, fasteners, rolling bearing internals, eccentric adjustment or alternator freewheel mechanism is claimed. Existing oil-chain geometry is unchanged. The CAD details are not OEM measurements. Full CI and visual inspection are required before further changes.

## Stationary inner sleeves
Three independent stationary annular sleeves occupy the previously solid roller core. Timing sleeve wall 1.5 mm; accessory sleeve wall 2.5 mm; radial clearance to rotating outer envelope 0.05 mm. Estimated, not OEM. Existing bore, belt contact and overall envelope are unchanged. Rolling elements, seals and timing roller mounting hardware remain schematic. Assembly adds three components (233 to 236). All are included in the normal collision audit; no exclusions.

## Inner sleeve machining detail
Front inner and outer lead-in chamfers (estimated 0.35 mm) added by revolving a closed annular section. The stationary sleeve stays within its previous envelope; no new components or change to belt alignment. Separate seals and rolling elements remain pending.

## Timing-side mounts

The BMM overview above identifies the eccentric tensioner (9), coolant pump (19) and guide roller (21). These estimated interfaces use the solved belt positions. Both rollers have stationary shoulders fitted between the inner sleeves and casting seats at X = −190 mm. The guide bolt has a recessed socket. The tensioner uses one combined stud, nut and offset adjustment disk with two pin holes and a hex recess. The fixed water-pump flange carries a simplified journal inside the rotating hub. No impeller, seal internals or active eccentric adjustment is modeled.

The oil chain guide now includes a fixed stepped arm and socket on the existing shoe. The rear foot lands at X = −199 mm below the crank opening. Its arm remains behind the chain. All dimensions and attachment details are estimates. The tooth profile, drive ratios, bearing sleeves, chain path and belt path are unchanged.

The accessory tensioner arm includes an estimated fixed shoulder, washer and recessed hex drive clamping the stationary sleeve. Its pivot and spring remain schematic.
