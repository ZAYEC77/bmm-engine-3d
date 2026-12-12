# Piston pin joint · v0.13.2-dev.1

Each piston now carries two split retaining rings in annular grooves. Each connecting rod carries a separate bush centered 144 mm from the crankpin. The split rings move with the piston and the bush follows the rod angle. The same solids feed STEP, GLB, the Viewer and collision checks. Four previous solid pins now have through bores.

The catalog entry block.015 references the MAHLE kit for the presence of clips only. Two per piston is an assembly assumption. Entry block.016 identifies a small-end bush but lacks verified BMM fitment data. The clip section and gap, boss extension, groove, 15 mm pin bore, bush wall and clearance are estimates in `specs/bmm.json`. No press fit, lubrication path, thermal expansion or clip elasticity is simulated.

The wire sits partly inside the pin bore envelope and partly inside the groove. Local tests check both axial retention directions, bush clearance and independent STEP round trips. The 49-position assembly audit remains mandatory.
