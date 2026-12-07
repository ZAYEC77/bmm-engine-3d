# v0.9 development: valvetrain and PD
Qualitative visual references supplied by the owner:
- https://commons.wikimedia.org/wiki/File:2.0TDI_103kW_BMM_Jetta_V.jpg — overall BMM installation.
- https://commons.wikimedia.org/wiki/File:Inyector-bomba.jpg — generic unit injector body, spring, connector, nozzle.
- https://commons.wikimedia.org/wiki/File:Diesel_engine_valve_train.JPG — generic diesel valvetrain, not identified as BMM (not a dimensional source).
No images redistributed. All new dimensions are estimated. Initial 12 eccentric lobes, eight valves, eight tappets, eight spring envelopes, four injector bodies/plungers and four rocker placeholders. Illustrative timing, not measured BMM cam law; rocker actuation, spring compression and exact cam/follower contact are unfinished. The full 720-degree audit is enabled and may expose interferences; resolve them before declaring v0.9 complete. No pair exclusions.

## v0.9-dev.1 clearance correction
CI run 47749817717 reported 32 colliding pairs (only the first 15 were printed). Closed valve disks now occupy the existing 0–5 mm seat recess (bottom 1 mm, thickness 3 mm), tappets start at the stem tip, spring envelopes are shortened to clear the tappets, and the PD bodies have an actual plunger recess. The rocker placeholder is raised above the cam envelope pending a mechanically coupled rocker reconstruction; this is not a working rocker pivot/contact geometry. All dimensions remain schematic. The viewer offers independent head transparency; the audit prints every reported pair. No threshold change or pair exclusion. A clean sampled audit still does not establish physical cam/follower contact or OEM geometry.

## v0.9-dev.2 — valve cam / follower geometry
The valve lobes now derive from the flat-follower support function h = base radius + lift. The conjugate contour is sampled at 360 points; a regression checks its support distance at each crank degree within 0.02 mm. Follower height closes the nominal base-circle stack. The illustrative event half-width is increased to 145 crank degrees to keep the support curve convex; this is not measured BMM timing. PD lobes, rocker linkage and spring compression are still unfinished. The full 720-degree audit remains unchanged and may expose new interference. No threshold or pair exclusions.

## v0.9-dev.2 clearance regression
The reported eight camshaft/tappet overlaps coincide with an axial envelope error: a 17 mm follower radius plus half of the 10 mm adjacent PD lobe width exceeds the 19 mm center spacing by 3 mm. Restore the 12 mm follower radius (2 mm axial clearance). Keep the conjugate profile and vertical stack unchanged. Check finite follower contact footprint at every crank degree and exact full-shaft/follower intersections at every 15-degree sample, all eight followers. The polygonal approximation may leave a small contact gap, bounded by the existing 0.02 mm support test. No change to the audit threshold or pair enumeration. Await CI confirmation.
