# v0.9 development: valvetrain and PD
Qualitative visual references supplied by the owner:
- https://commons.wikimedia.org/wiki/File:2.0TDI_103kW_BMM_Jetta_V.jpg — overall BMM installation.
- https://commons.wikimedia.org/wiki/File:Inyector-bomba.jpg — generic unit injector body, spring, connector, nozzle.
- https://commons.wikimedia.org/wiki/File:Diesel_engine_valve_train.JPG — generic diesel valvetrain, not identified as BMM (not a dimensional source).
No images redistributed. All new dimensions are estimated. Initial 12 eccentric lobes, eight valves, eight tappets, eight spring envelopes, four injector bodies/plungers and four rocker placeholders. Illustrative timing, not measured BMM cam law; rocker actuation, spring compression and exact cam/follower contact are unfinished. The full 720-degree audit is enabled and may expose interferences; resolve them before declaring v0.9 complete. No pair exclusions.

## v0.9-dev.1 clearance correction
CI run 47749817717 reported 32 colliding pairs (only the first 15 were printed). Closed valve disks now occupy the existing 0–5 mm seat recess (bottom 1 mm, thickness 3 mm), tappets start at the stem tip, spring envelopes are shortened to clear the tappets, and the PD bodies have an actual plunger recess. The rocker placeholder is raised above the cam envelope pending a mechanically coupled rocker reconstruction; this is not a working rocker pivot/contact geometry. All dimensions remain schematic. The viewer offers independent head transparency; the audit prints every reported pair. No threshold change or pair exclusion. A clean sampled audit still does not establish physical cam/follower contact or OEM geometry.
