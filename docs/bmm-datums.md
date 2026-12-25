# BMM local frame and photographic registration

Target: transverse Octavia II 1Z5 4×4, BMM 103 kW, manual. All distances in mm.
Run `python -m scripts.bmm_datums` from the repository root. The CAD stack
uses `models/datums.py`. Camera observations are separate inputs to the audit,
never inputs to the solid generator. No original photos are distributed.

## Frame

O is the point on the crank axis halfway between cylinder planes 2 and 3.
+X follows the crank from timing to gearbox. +Z is the normal to the block
deck pointing into the head. +Y = Z cross X, towards the manifolds.
This is a right-handed engine frame. Gravity, vehicle mounting angle and
camera roll are not datums. Do not infer crank origin from the sump or
gearbox casting centroid.

| Camera on | Screen right | Screen up | Check |
|---|---|---|---|
| −Y radiator | +X | +Z | timing left |
| +Y manifolds | −X | +Z | cylinder 4 left |
| −X timing | −Y | +Z | radiator right |
| +X gearbox | +Y | +Z | radiator left |
| +Z cover | +X | +Y | radiator below |

## Strength of evidence

* [Škoda engine characteristics, BMM column](https://workshop-manuals.com/skoda/octavia-mk2/drive_unit/engine_2.0/103_kw_tdi_pd_2.0/100_kw_tdi_pd/technical_data/technical_data/engine_characteristics/):
  bore 81, stroke 95.5. Throw 47.75 follows directly.
* Working cylinder spacing 88 remains an estimate. X = (i − 2.5) × pitch
  for i = 1…4, yielding −132, −44, +44, +132. The cylinder axes use Y = 0
  by model assumption. Neither the spacing nor an offset is measurable from
  these external pictures alone.
* Current estimated stack: deck Z = 47.75 + 144 + 45.8 + 0 = 237.55,
  head bottom Z = 239.05, cam Z = 326.05 with Y = 0. No independently
  measured piston protrusion or compressed gasket here. The gearbox face
  at X = +199 still depends on half the assumed sump rail length.
  Do not use it as a surveyed attachment plane.
* [Four-sheet TDI drawing](https://www.haywood-sullivan.com/vanagon/TDI/tdi_engine_cad_drawing_small.pdf)
  (028100051F.tif metadata): separate injection pump and external injector
  lines, unlike BMM unit injection. Exact donor code unresolved. No coordinates,
  mount angles, hole patterns or dimensions imported from this document.

## Photo audit

Manual picks in `specs/bmm-photo-landmarks.json` use the supplied 1600 px
wide images, origin upper left. The crank to cam vector points left in the
timing image and right in the gearbox image. After accounting for view
direction the apparent deviations from image vertical are 13.2° and 14.2°.
The engines are suspended. Neither number establishes installed tilt or cam Y.

The timing view span is 583 px. Two local scale hypotheses disagree:

| Scale check | Input | Apparent span |
|---|---|---|
| [44 teeth](https://www.sparepartstore24.co.uk/skoda-spares/octavia-combi-1z5/20002/15053/gear-camshaft) × [9.525 pitch](https://www.auto-doc.ie/car-parts/timing-belt-10504/skoda/octavia/octavia-1z3/20001-2-0-tdi) / π | pitch diameter 133.4 approximated by tooth envelope 209 px | 372 |
| [Damper candidate](https://www.auto-doc.ie/car-parts/crankshaft-pulley-12071/skoda/octavia/octavia-combi-1z5/19821-2-0-tdi-4x4) | Ø143 scenario across 250 px | 334 |

Changing the picked cam width by ±5 px gives 364–381, a sensitivity
experiment only. The pitch circle is hidden, the pulleys lie in different
planes, the damper variant is uncertain and perspective is uncalibrated.
Do not average these or move the cam based on either scale.

Rear view: rotate the image basis onto the visible head joint and use the
mean projected pitch of the four port-pair midpoints (125 px) as a local
normalizer. In cylinder order 1…4 the upper opening is displaced from the
lower by (+0.43, +0.30), (+0.45, +0.33), (−0.49, +0.32), (−0.48, +0.32)
in (X,Z) pitch units. This supports inward staggering of the upper row,
not an absolute drill pattern. Front glow plug spacing averages 116 px
on another plane and image. Do not reuse one global pixel scale.

For absolute registration obtain a square-on view with a known length in
the same plane, or measured crank-to-deck and crank-to-cam distances.
Register the gearbox separately using the crank axis and two locating
sleeves before changing the bell, mount or pipe positions.

## Estimated manifold face of the BMM head

The paired centres from the rear N14 photograph in
`specs/bmm-photo-landmarks.json` give about 38–43 mm in X and 26–29 mm
in Z at the project's estimated 88 mm pitch. Use a symmetric nominal
40 × 28 mm stagger. All openings face +Y at Y=66 mm. X follows the
crank and heights below are relative to the head joint (HEAD_Z).

| Row | X for cylinders 1, 2, 3, 4 (mm) | Height (mm) | Opening W × H (mm) |
|---|---|---:|---|
| Upper intake | −112, −24, +24, +112 | 55 | 29 × 33, R10 corners |
| Lower exhaust | −152, −64, +64, +152 | 27 | 26 × 30, oval |

Heights, widths and corner radii are visual estimates fitted within the
existing head envelope. The view supports the relative stagger more
strongly than the absolute size. The shallow cast recess and blind stud
pilots are illustrative. Do not use this pattern for machining.

The head, both gaskets and runner inlets share one outline per row.
Inside the casting, ruled transitions from Y=64 to Y=43 meet the
existing narrow seat passages. Those depths, the internal sections and
the runner transitions are packaging assumptions. The photo cannot
establish gas flow area or swirl. Collector and cam datums stay fixed.

## Which pipe crosses the transmission?

The [BMM plate](https://workshop-manuals.com/skoda/octavia-mk2/images/octavia-mk2-2060.png)
distinguishes the compressor connection (14) from the G31/G42 side
(6, 10–12) ending at V157. The [02Q AWD service figure S34-0867](https://workshop-manuals.com/skoda/superb-ii/assets/6bfbd16a919f21c477fbafb4f800183dc00f742789f32eadc285d994cc5161e7.png)
illustrates the sender pipe for gearbox removal across variants. It does
not locate the compressor pipe on this BMM.

The hot leg now crosses **above** the bell and drops ahead of the starter
pocket. The cold leg stays on the timing end. The [source notes](layout-verification.md#evidence-for-future-reconstructions)
distinguish the mounted view from the exploded plate. They do not give
vehicle-specific heights or the coordinates of the threaded seats.

## Head exterior registration

The N14 radiator view shows four inclined glow plugs and a circular
closure near the gearbox end. Use the plug axes already registered to
the cylinders. The eight small drilled bosses in the previous model
have no clear counterpart in that view. The new tapered recesses and
shallow closure rim are estimated exterior features.

On the +X view the cam drive, the broad pump seat and the lower coolant
outlet constrain the casting. Keep the mixing tube, existing outlet seal
and flange pilots aligned to their parts. The model retains the circular
coolant bore for the existing seal. The apparent oval outline in the
photograph has no calibrated cross-section.

The belt and backing plate conceal much of the −X face in the timing
view. Register the seal carrier on the cam and the roller ear on its
existing seat. Rib paths and depths under the plate are inferred.
The 7 mm end walls and 3 mm reliefs are CAD estimates. The cover joint,
cam axis, head joint and eight manifold openings retain their datums.

## Cover, oil filler and crankcase ventilation

The N14 oblique top view places the oil cap at the belt end followed
by a large round separator and a smaller regulator with a rear tab.
The front image shows the sloping external buttresses. The retained
380 mm joint and the four cylinder stations anchor the estimate.
Perspective and the strap across the left shoulder limit registration.

| Visible feature | Centre X, Y (mm) | Estimated OD (mm) |
|---|---|---|
| Filler cap | −132, 1 | 68 |
| Separator | −36, −6 | 96 |
| Regulator | 76, −10 | 76 |
| Breather hose at cover | 76, 45 | 24 |

The cap seats on a flared neck with a 40 mm clear bore. The vent
modules have hollow skirts and open into the cover. A short lateral
passage links the regulator to the vertical socket. The upper hose
bend follows that socket while the duct end stays fixed. The internal
route, identification flat, pictogram and rib profiles are illustrative.
No spring calibration, aerosol separation or pressure behaviour is implied.

## External lines on the transverse BMM

The positions below are a packaging reconstruction in the local frame. The
service illustrations establish connections and sides. Their perspective
and the suspended long-block photos do not establish vehicle coordinates.

* [BMM charge circuit](https://workshop-manuals.com/skoda/octavia-mk2/images/octavia-mk2-2060.png)
  and [BMM 4×4 owner's description](https://www.briskoda.net/forums/topic/487567-7zap-parts-diagram-help/).
  Looking from the bumper, the compressor feeds the lower right (+X)
  connection. The upper left (−X) connection returns to V157 past the
  timing end. The core uses the 615 × 406 × 32 envelope of
  [NRF 30199](https://webshop.nrf.eu/30199.html) as a reference for the
  [1K0 145 803 R family](https://www.skoda-parts.com/spare-part/1k0145803r-intercooler-2-0tdi-nissens-39557.html).
  VIN fitment, header depth, ±135 port heights relative to the core centre,
  bend radii and bracket positions remain estimates. Keep the short 3C0 145
  828 K elbow separate. The upper crossing by 02Q uses the BMM service view.
  The exact heights on the AWD installation remain provisional.
* [Engine compartment](https://workshop-manuals.com/skoda/octavia-mk2/images/octavia-mk2-2095.png)
  and [head service view](https://workshop-manuals.com/skoda/octavia-mk2/images/octavia-mk2-1864.png).
  Filter ahead of the expansion tank on the timing side. The two flexible
  lines pass alongside the charge pipe and across the radiator face of the
  head to the tandem pump. The tank bleed passes above the fuel pair.
  Filter ports to the fuel tank remain open at the vehicle boundary.
  The viewer uses samples of each swept path, reversing the supply track.
* [Coolant diagram](https://workshop-manuals.com/skoda/octavia-mk2/images/octavia-mk2-1969.png).
  The lower reservoir port joins the low radiator hose before the thermostat.
  The EGR water pipes meet the two existing jacket seats. Bypass, bleed
  and tee positions are estimated. No cabin heater or vehicle plumbing
  beyond the represented components is implied.
* [Turbo installation](https://workshop-manuals.com/skoda/octavia-mk2/images/octavia-mk2-2057.png).
  The pressure line passes above the bell and outside the starter pocket.
  The return enters a drilled crankcase pad at estimated (37.5,107,39).
  Flow beyond the union into the pan is schematic. The hollow fitting and
  the existing structural support are simplified independently.
* [Vacuum diagram](https://workshop-manuals.com/skoda/octavia-mk2/images/octavia-mk2-2044.png).
  Preserve the pump tee, two check valves, shared supply and clean-air
  reference. Separate formed branches reach VNT and cooler bypass. The
  servo line ends towards the bulkhead, without a modelled brake booster.
  The airbox and clean air duct use estimated packaging above the gearbox.
  The breather connects to the clean side downstream of the air meter.
  EGR gas pipes retain their existing port sizes. Their reduced return
  section is schematic and unsuitable for pressure-drop calculations.

Check against a scaled underside view with the AWD transfer assembly,
installed hose clips and turbo outlet visible before using these routes
to locate further vehicle components.

## 02Q bevel drive and 3C0 145 840 C

The [02Q installation sequence](https://workshop-manuals.com/skoda/octavia-mk2/power_transmission/gearbox_02q/gearbox_mechanicsoperation_constructiondiff./removing_and_installing_angle_gearbox/install_angle_gearbox/)
shows the differential connection, right axle output and rear propshaft
flange. The [AWD gearbox procedure](https://workshop-manuals.com/skoda/octavia-mk2/power_transmission/gearbox_02q/gearbox_mechanicsoperation_constructiondiff./removing_and_installing_the_gearbox/installing_gearbox_front-wheel_drive_and_four-wheel_drive_%28octavia_ii_and_superb_ii%29/)
also identifies the engine support for the DPF configuration. The owner's
photos show the four exposed differential lugs with the angle unit removed.

The [loose pressure pipe](https://www.myparto.com/de/i29983/vw-ladeluftschlaeuche-3c0145840c)
and [BMM application](https://cbdily.cz/produkt/trubka-tlakova-3c0145840c-skoda-original-11092927)
identify the part. A [BMM 4×4 owner](https://www.briskoda.net/forums/topic/487567-7zap-parts-diagram-help/)
describes a descending hot run to the lower intercooler connection and
clip access from below. That observation does not establish the exact
crossing. No identified in-situ view shows both this pipe and the 02Q bevel
drive. The following stations and all casting dimensions are estimates.

| Feature | Local coordinates in mm |
| --- | --- |
| Through axis, right CV face | Y 200, Z −32, face X −133.5 |
| Rear output | X 64, Z −32, face Y 356 |
| Support on the rear skirt | X 74, Y 106.5, Z −11 and −78 |
| Compressor cuff to rigid pipe | X 188.78, Y 197.98, Z 90.76 |
| Upper run, bend intersections | X 274, Y 95 to −165, Z 205 |
| Front drop, bend intersections | X 327, Y −225, Z 136 to −74 |
| Joint with 3C0 145 832 D | X 388, Y −225, Z −74 |

These are forming stations. Each bend uses a 35 mm centreline radius.
The compressor face, intercooler ports and cold branch stay fixed.
The air-filter duct passes outboard of the upper leg. The turbo oil
feed passes inboard at X 210, Z 210 before returning to X 225.
The lower cooler connection does not require travel beneath the gearbox.

## BMM 4×4 static packaging and 3C0145840C attachment study

The [genuine duct](https://www.ebay.com/itm/325578678819) and
[opposite view](https://exist.ua/uk/vag-brand/patrubok-ynterkullera-3c0-145-840-c-23732908/)
show the small perforated tab separately from the reinforced eyes.
The two small holes are left open. No evidence identifies the mating
part or proves they carry pipe loads. The selectable seats and screw
envelopes below are hypotheses for visualization only. No measured
02Q bosses, threads, torque, bolt size or drilling pattern are implied.

| Feature | Eye centre X, Y, Z (mm) | Screw direction | Proposed seating face |
| --- | --- | --- | --- |
| Rear upper | 274, 71, 246 | −X | X 264 |
| Centre upper | 234, 12, 205 | −Z | Z 195 |
| Front lower | 327, −190, −39 | −X | X 317 |
| Wiring tab (probable) | 238, −66 and −38, 205 | Two open holes | No structural fastener |

The two upper screws and one lower screw reflect the BMM removal sequence.
The exact correspondence of the eyes to individual callouts is inferred.
The tab is consistent with a wiring clip. No specific loom is identified.

[BMM AWD exhaust photos](https://www.abgastechnik-autoteile.de/dieselpartikelfilter-skoda-octavia-combi-2-0-tdi-4x4-1z5-sku-dpf-g3404.html)
inform the end caps, offset inlet and downstream flex. The can placement,
pressure taps, bends and front truncation at Y 635 are estimates. The
[1Z5 casting](https://www.partsbit.com/cars_parts/front-subframe-skoda-octavia-ii-combi-1z5-7402092.html)
is a visual reference for the centre section only, without variant confirmation.
The [BMM 4×4 driveshaft listing](https://www.auto-doc.ie/car-parts/drive-shaft-10162/skoda/octavia/octavia-combi-1z5/19821-2-0-tdi-4x4)
provides a candidate 601 mm length and Ø108 flange (GSP 203266).
The [4×4 drive study](octavia-4x4.md) uses the vehicle track and four GSP
lengths to estimate the flange planes, with Ø107 mm front outputs per
the 02Q workshop table. Offset, working plunge and joint profiles are estimated.

Static CAD distances from the rigid duct in mm, excluding intended seat
contacts, are 9.27 to the bell, 26.96 to the case, 12.11 to the angle
drive, 11.39 to the clutch bleeder and 58.05 to the selector.
The rigid part bottoms at Z −98, 90 mm above the carrier and 96 mm above
the sump. At an assumed loaded radius of 300 mm and 45 mm hub drop,
the rigid part alone is 300 + 45 + 32 − 98 = 279 mm above the datum road.
This is not vehicle ground clearance. Installed tilt, engine movement,
undertray, cable travel, thermal and suspension allowances are unknown.

## Three-piece front subframe and anti-roll bar

Primary reference is the owner's photograph of the separated aluminium
carrier, side consoles and dark stabilizer laid out on paving. The broad
ribbed edge and inspection slot identify the underside. In that view the
offset mount sits to the right of centre, opposite the slot. The loose bar
is oriented in the model with its link eyes toward the front wheels.

The outline, lower pockets, rows of ribs, console webs, bolt lands, centre
insert and bar offset follow the visible features. The photo has no scale
or assembled side elevation. The following stations are CAD assumptions
in mm, relative to the existing powertrain frame. They are not body
measurements or part-number compatibility data.

| Feature | Model geometry |
| --- | --- |
| Carrier centreline | X 85 |
| Pendulum socket | X 158, Y 401, bore Ø102 |
| Console laps per side | absolute X offset / Y of 340 / 370, 289 / 526, 226 / 563 |
| Bar and journal centres | Ø23, X 85 ± 304, Y 444, Z −96 |
| Dropped centre run | Y 465, Z −125 |
| Drop link eye centres | X 85 ± 486, Y 251, Z −73 |

Separate bushings sit under the straps. The two sides share casting
profiles by reflection. The bar centre jog clears the flex section in
the assumed pose. Static bar gaps are 8.5 to the exhaust flex, 11.6 to
the side consoles and 19.2 to the right shaft. No dynamic or thermal
margin is implied. The bolts, links, steering rack, suspension and body
are outside this study.

The owner's video shows the upper
elbow but does not trace the full rigid section to the intercooler.
Clearance to this subframe cannot decide the upper versus lower route.

### Casting references · BMM short engine

Compare the owner's N14 bare engine from both long sides with the following photographs.
Keep +Y toward the manifolds. On that view the gearbox is on the left.
Use the crank axis, deck and sump joint to align images before comparing silhouettes.

* [Autokoma, bare BMM block](https://www.autokoma.sk/blok-motora-audi-skoda-seat-vw-2-0-tdi-bmm/) shows the coolant neck, projecting mounting lands and wide lower crankcase. N14 supplies the side views of the reinforcing web pattern.
* [Pièces Okaz, BMM/BMP head](https://pieces-okaz.com/fr/culasse-arbre-a-cames-soupape-admission-echappement-poussoir-poulie-axe-moyeu-basculeur-coussinet-linguet/6476-culasse-2l-tdi-type-bmm-bmp-ref-038103373r-03g103351c-038103267x-038103265qx.html) shows the scalloped land around staggered port mouths. Use the BMM front view for the four plug stations.
* [Autodoc BMM pan, inside](https://www.auto-doc.ie/car-parts/oil-pan-10589/vw/golf/golf-v-1k1/19961-2-0-tdi), [Octavia II used pan](https://lsgauto.bg/skoda-octavia-ii-1z-948269805) and [03G 103 603 underside](https://allegro.pl/oferta/audi-vw-oe-03g-103-603-miska-olejowa-12559649143) show open tool channels around the perimeter and a broad longitudinal step beside the sender. The latter two illustrate the casting family only. Confirm the suffix against the vehicle parts list before transferring dimensions.

Photo-derived depths, draft, fillets and local contours are estimates. The service interfaces stay at the model datums. Confirm sender position, drain orientation and full pan depth on a BMM 4×4 before using these surfaces for packaging.
