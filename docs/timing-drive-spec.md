# v0.10 — Timing drive implementation specification

## Baseline and goal
Start from the current validated v0.9 geometry (97 components; release commit 8b6073a1, CI #42, https://github.com/ZAYEC77/bmm-engine-3d/actions/runs/47761826910). Add a functional educational timing drive to the negative-X (crank nose) end. Preserve existing cranktrain and valve/PD timing. No discretionary CI optimization. Direct commits to main with expected_sha; obey AGENTS.md. Do not declare v0.10 complete until the final toothed geometry and animation pass acceptance.

## Components and coordinate convention
X = longitudinal crank axis; Y = lateral; Z = vertical; mm. Add six named physical assemblies/solids: timing_crank_sprocket, timing_cam_sprocket, timing_belt, timing_tensioner, timing_idler, timing_water_pump. Target 103 components (97+6); if shafts, flanges, or pump housing are separate physical parts, explicitly revise count, export checks and documentation. Do not hide intersections by combining unrelated components. The existing crank nose spans approximately X=-222..-190 mm; cam ends at ±198 mm; block rail extends to ±199 mm. Add a coaxial cam extension as part of the existing camshaft, not a floating sprocket. Provide bores and actual mounting interfaces for crank and cam; no intersecting shaft/hub volumes. Pump and roller supports must be documented and geometrically connected to engine or explicitly labeled schematic; add separate supports if necessary.

## Initial parameter set (all values estimated, NOT OEM)
Add timing_drive_model to specs/bmm.json and provenance.estimated. The following values are solver starting points, not claims about BMM parts. The 2:1 tooth ratio is a functional constraint.
| Parameter | Initial value |
|---|---:|
| Crank sprocket teeth | 22 |
| Cam sprocket teeth | 44 |
| Pump sprocket teeth | 22 |
| Tooth pitch p | 9.525 mm |
| Belt width | 25 mm |
| Belt backing thickness | 2.5 mm |
| Tooth depth | 2.5 mm |
| Tooth tangential width at root / tip | 5.0 / 3.5 mm |
| Tooth fillet radius | 0.5 mm |
| Nominal profile clearance | 0.15 mm |
| Sprocket face width | 27 mm |
| Crank / cam / pump pitch radius, N*p/(2*pi) | 33.35 / 66.70 / 33.35 mm |
| Crank bore radius | 20.05 mm (verify against nose) |
| Cam bore radius | 16.05 mm (verify extension) |
| Smooth tensioner / idler contact radius | 28 / 24 mm |
| Belt axial center X | -208 mm (verify face and shaft fit) |
| Crank center (Y,Z) | (0,0) |
| Cam center (Y,Z) | (0,CAM_Z=326.05) |
| Pump center (Y,Z) | (65,130) |
| Tensioner center (Y,Z) | (-72,90) |
| Idler center (Y,Z) | (-78,245) |
| Tensioner adjustment travel | ±15 mm along chosen documented axis |

Compute CAM_Z from model constants; do not hardcode the illustrative number. Actual current formula yields 326.05 mm. Choose belt neutral/pitch line consistently relative to backing and teeth, derive smooth-roller pitch-line contact radius from that offset, and document it. Calculate integer belt tooth count from solved pitch length; adjust tensioner/support coordinates to achieve length N_belt*p rather than stretching teeth or rounding residual away. If initial route or axial placement is infeasible, solve and revise estimates explicitly in spec with reasons. Do not move crank/cam axes, alter firing phase, or change existing dimensions merely to fit a belt. Seek BMM-specific catalogue evidence when available; mark any verified dimensions separately from estimates.

## Geometry and path
1. Implement a pure YZ pitch-line path solver (e.g. models/timing_drive.py). Initial ordered route crank → pump → cam → idler → tensioner → crank. Determine actual wrap direction per wheel (toothed side for crank/cam/pump; smooth backside for tensioner/idler). Coordinates/order are seeds, not a verified physical route. Solve signed common tangents and circular arcs, choose continuous non-self-intersecting branch, ensure wheel separation, positive wraps and realistic engagement. If topology is infeasible, revise order/locations with explicit rationale. Store exact arc lengths and segment boundaries; expose sample_at_s(s) returning point, tangent and normal; modulo L.
2. Generate matching rounded trapezoidal/curvilinear tooth and groove profiles (not square spikes). Include positive material clearance, constant pitch, proper axial width; derive radii from pitch, tooth depth and pitch-line offset. Sprockets must have actual grooves and bores; belt has continuous backing plus inward teeth joined into valid solid, no disconnected tooth bodies. Use the reference photos qualitatively only.
3. Smooth roller faces contact belt back, never the toothed face in the selected route. Pump has a toothed pulley and schematic shaft/body; document which parts rotate. A tensioner is adjustable during setup, then fixed in operation; roller rotates on its own axis.
4. Mount all six assemblies with aligned axes and actual interfaces. Use shared path and parameter calculations for CAD, STEP/GLB and Three.js. Static exports capture crank angle 0 with correct belt phase; viewer exposes timing-drive visibility and animates actual teeth moving along the closed path, not only rotating sprockets. Avoid rebuilding unnecessary static objects every frame.

## Kinematics and tooth phasing
Retain existing rotation sign: crank angle = -theta, cam angle = -theta/2 (degrees, about X). For crank angle theta, signed belt travel is s(theta)=±r_crank*theta*pi/180 modulo L; select sign from path orientation. Tooth j center at (j*p+s+phase0) mod L. Derive sprocket initial phase offsets from belt arc entry and tooth indexing, not visual trial alone. Cam speed magnitude exactly half crank; pump speed magnitude equals crank for 22 teeth; idler/tensioner speed magnitude = belt linear speed / their actual contact radius; signs depend on contacted side. No slip at pitch line in the kinematic model. At 720°, crank rotates twice, cam once, belt advances 44 pitches; the unlabeled periodic tooth geometry returns, but a marked belt tooth need not return until its own full loop. Preserve existing valve/PD event law.

## Implementation stages
- v0.10-dev.1: parameterized route solver, mounting geometry, pulleys/rollers, continuous backing, path and ratio tests, initial audit. Explicitly label tooth geometry/animation pending; not final.
- v0.10-dev.2: matching tooth profiles, phase-correct moving belt, pump and roller animation, actual angle-dependent CAD audit, exchange exports and regression tests.
- v0.10: finalize documentation and viewer label after successful CI and zero reported pairs; release gate below. If a stage has collisions, fix before next stage. Stages may be combined if all criteria are met and validation remains tractable.

## Tests and acceptance
Add tests/test_timing_drive.py and update component/export validation. Verify:
- N_cam=2*N_crank; angle/speed ratio 1:2 and correct signs for 0..720°; preserve firing order and existing tests.
- Closed path point and tangent continuity, no self-intersections, no zero-length segments, no wheel overlaps; arc radii and tangent distances; positive wrap; L=N_belt*p within 0.01 mm; constant tooth spacing and seam continuity.
- Tooth phase alignment at crank, cam and pump over full cycle (analytic pitch index and sampled actual CAD tooth/groove intersections); back-side contacts on smooth rollers; no tooth skip or axial mismatch.
- All new solids valid, expected connected components; static STEP/GLB and HTML smoke checks, consistent viewer pose and geometry.
- Full assembled-engine exact-solid interference audit at 0..705° by 15° (48 samples, 720° cycle), unchanged threshold 0.001 mm³, zero reported pairs, no exclusions. Evaluate actual belt shape/phase at each sample. A deforming/moving toothed belt cannot use stale rigid template cache results: bypass reuse for belt pairs or include actual geometry digest and transform in keys, with regression comparing against uncached intersections. Keep existing spring behavior. Use additional off-grid contact samples if useful; explicitly do not claim continuous clearance from discrete audit.
- Verify consolidated collisions.json, component count, CI and deployed viewer. Publish docs/validation-v0.10.md with SHA, run, exact sample count, actual tooth counts and belt length, assumptions and limitations. Only then advance to v0.11.

## Qualitative visual references and attribution
- Hans Haase, “Cramshaft-Timing-VW-Lupo-3L-1.2TDI-IMG-0648.JPG”, https://commons.wikimedia.org/wiki/File:Cramshaft-Timing-VW-Lupo-3L-1.2TDI-IMG-0648.JPG, CC BY-SA 3.0 Unported, https://creativecommons.org/licenses/by-sa/3.0/. The source describes a CAMSHAFT timing pulley of a VW Lupo 1.2 TDI, not a BMM crank pulley. Use for qualitative rounded tooth/groove form and belt engagement only.
- Cain (L-Cain), “Timing belt.jpg”, https://commons.wikimedia.org/wiki/File:Timing_belt.jpg, CC BY-SA 1.0 Generic, https://creativecommons.org/licenses/by-sa/1.0/. Generic closed toothed belt; use for backing and inner tooth arrangement only.
No original photos redistributed or traced into dimensional CAD; links and attribution only. Neither photo establishes BMM tooth count, pitch, coordinates or belt length. All above estimates are independently proposed reconstruction parameters, not measured from images. Not OEM CAD, not for repair or machining; no belt tension, stress, fatigue or thermal validation.

## dev.1a — functional path solver increment
The initial seed layout produces a nearly full backside tensioner wrap; revise the estimated idler center to (-75,270), tensioner seed to (-60,150), with lateral ±15 mm adjustment. The analytic signed-tangent route uses a provisional backing neutral line at half thickness, 104 teeth and target 990.6 mm. Solve the actual tensioner location rather than stretch the belt. See models/timing_drive.py and tests/test_timing_drive.py. This increment intentionally does not add CAD solids, exports or viewer parts; component count stays 97. Next functional increment: integrate crank/cam sprockets and shaft interfaces, then rollers/pump/backing to reach 103. Preserve the path and ratio tests; validate physical clearance in subsequent CAD audit. All values remain estimated.

## dev.1b — shaft-mounted sprockets
Two actual solids added: crank 22T and cam 44T, 27 mm face, respective 20.05/16.05 mm bore radii, center X=-208 mm. Camshaft gains an integral 16 mm radius extension spanning X=-223..-197; existing crank nose retained. Estimated cosine-flank sampled tooth envelope (12 points/tooth), root radius pitch radius minus 2.5 mm, tip minus 0.8 mm; not a conjugate belt tooth profile. Final profile and phase remain dev.2. Bore fit is schematic clearance, not fastener/key design. Both solids rotate with their shafts, appear in STEP/GLB/viewer and participate in full collision audit. Target 99 components. Next dev.1c: rollers, pump and belt backing, then 103-component validation.

## dev.1c — closed backing and remaining timing bodies
Add four valid-solid candidates: smooth tensioner/idler with axial bores, 22T pump pulley with integral rear hub and bore, and an extruded closed belt backing using exact circular arcs and common tangent lines. Use the solved YZ centers directly in CAD, exported viewer positions and audit poses. Nominal roller radii remain 28/24 mm; modeled faces are 0.05 mm smaller to provide explicit schematic clearance. Lower the estimated sprocket tip from pitch radius minus 0.8 to minus 1.4 mm because the backing inner surface is pitch radius minus 1.25 mm; this is a geometric clearance correction, not an audit threshold change. Pump and roller support shafts/brackets and pump internals are schematic/unmodeled at this stage; no claim of actual mounting to the casting. All new values estimated. Backing is static, pump and roller motion and conjugate tooth profile/phasing are deferred to dev.2. Target 103 components; all six timing bodies included in unchanged full audit. Do not advance to dev.2 until dev.1c CI and collision report pass.

## dev.1c clearance correction
External validation of 907aec8 reported block × timing_belt, maximum 373.05 mm³ at 0°, present at all 48 samples despite green CI. Move the common timing plane from X=-208 to -213 mm (estimated), preserving every YZ center, belt width, pitch length and existing casting. The block axial minimum is -199 mm and the belt maximum is now -200.5 mm, giving 1.5 mm axial separation. Existing crank nose and cam extension retain more than 20 mm axial engagement; existing mount tests remain mandatory. Add actual BREP distance and overlap regression plus axial gap assertion. Preserve 103 components, unchanged threshold and complete pair coverage. Do not advance to dev.2 until the corrected report has zero pairs at 48 positions and Pages deploy is verified.

## dev.2a — phase and kinematics
Baseline d2435e7 externally verified 103 components and zero pairs, CI #49. Retain 104 teeth (990.6 mm / 9.525 mm), not 100, to preserve the validated pitch path. Define signed belt travel -N_crank*p*theta/360; derive initial groove phase independently for each toothed wheel from cumulative arc entry length and radial angle. All five wheels use signed pitch-radius ratios (backside rollers reverse direction). Export initial phases and ratios from Python for viewer playback and CAD poses; static backing remains unchanged. Tests cover phase and periodic tooth centers at 0..720 degrees inclusive (49 samples), while existing full CAD audit retains 48 unique crank positions until the dynamic belt audit is implemented. No physical teeth yet. Next dev.2b: generate moving teeth as part of a single belt solid, match flank clearances, use actual per-angle CAD geometry and invalidate rigid pair reuse for belt. Smooth roller speed uses neutral-line radius, not bare roller radius, because the neutral line is offset by half backing thickness.

## dev.2b.1 — single-solid teeth and dynamic audit
Use 104 raised-cosine teeth on the inward side in material arc length, with estimated depth 0.85 mm above backing and half-width 1.7 mm, eight flank subdivisions. The preliminary narrow clearance-fit teeth retain the dev.1b sprocket profile and dev.2a analytic groove phases; this is not a full conjugate or OEM profile. Exact outer and tooth-free inner arcs/lines are retained; tooth flank chords approximate the continuous function. The inner wire and outer wire form one extruded CAD solid. Rebuild at every angle, including 720; bypass both in-memory and persistent pair reuse for all timing_belt intersections, with unchanged tolerance and pair coverage. STEP/GLB and viewer show the zero-angle toothed belt; tooth animation remains dev.2b.2. Target 103 components and zero collisions; do not label validated until CI and consolidated report pass. The existing mathematical phase tests and physical clearance tests remain in force.

## dev.2b.2 — live belt animation
Baseline 3a3b1b0 externally verified CI #51, 103 components, 49 positions, zero pairs. Export the analytic path segments, profile dimensions and signed material travel from Python. Viewer creates one closed indexed belt mesh with four hard-edged surfaces, 64 longitudinal samples per pitch, and updates its position buffer only as phase changes. The display samples the continuous cosine flank and is a rendering approximation of the CAD chordal profile, not an independent physical model. No additional assembly parts. Unmarked geometry repeats every pitch while material labels travel -44 pitches per 720 degrees. STEP/GLB still represent angle zero; physical audit rebuilds the BREP at each of 49 positions with both rigid caches bypassed. Add actual belt/wheel reference-versus-optimized regression at 0,15,720 degrees plus exported path parity and endpoint tests. Final viewer label CAD MVP 0.10-dev.2b, pending CI and deployment validation. Profiles remain estimated clearance-fit, not fully conjugate or OEM; no continuous clearance guarantee.
