# Cranktrain interference audit (v0.7)

Run from the repository root:

    python -m models.collision_audit --step 30
    python -m models.collision_audit --step 5 --strict

The audit constructs the same 53 solids as the current assembly and uses the same slider-crank pose and crankshaft rotation as the viewer. Each sample checks every fixed-moving and moving-moving pair, with fixed-fixed checked once. AABB rejection is followed by CAD boolean intersection volume in mm³. Intended surface contact without positive volume is not a collision. The default threshold is 0.001 mm³. Reports list maximum observed volume, sampled angle and count per pair; a null angle indicates a fixed-fixed pair.

The cranktrain repeats every 360°, so the second half of the 720° engine cycle is identical until valve timing is introduced. Sampling at 30° is not a continuous swept-volume proof; use smaller steps for diagnosis. Clearance, deformation, tolerances and actual OEM dimensions are not validated.

CI publishes the report even if overlaps are found (diagnostic baseline); --strict returns nonzero on collisions for manual verification. CAD exceptions fail the job rather than being suppressed. Geometry is deliberately unchanged in this iteration: resolve reported overlaps in subsequent commits before adding the head. The JSON link in the viewer is available in the deployed Pages site.
