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

In this CAD revision only the hot leg crosses under the bell, at X=278,
Z=−211. The cold leg goes around the timing end. The loose assembly with
a red elbow and several tabs is consistent with the hot leg. Its bowed
outline does not establish gravity or prove the mounting locations.
A straight Ø44 test cylinder along Y=−165…165 at the same X and Z=200
touches or intersects the filter-to-turbo duct. At Z=235 it also meets
G62. These two trials do not exclude all upper routes. Retain the lower
route as provisional pending a mounted BMM view with the sump, gearbox
and pipe eyes identifiable. Neither the axle envelope nor a successful
collision run verifies ground clearance.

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
  828 K elbow separate. The low 3C0 145 840 C crossing by 02Q is provisional.
  Neither the schematic nor an unidentified underside photo resolves its
  height relative to the AWD angle drive.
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
| Through axis, right CV face | Y 200, Z −32, face X −34 |
| Rear output | X 64, Z −32, face Y 356 |
| Support on the rear skirt | X 74, Y 106.5, Z −11 and −78 |
| Straight hot drop ahead of the input neck | X 151.5, Y 131.2 |
| Turn under the joint | Z −168 to −161 before the descent to −211 |

The short compressor elbow and both cooler ports stay fixed. Extending
the initial sloping run by 13 mm moves the drop about 6.7 mm towards
the block. The flange ribs end clear of the cuff and band. The 5 mm
static regression margin is a model check only. The housing, flange
profiles and carrier omit internal gearing, spline fit and fasteners.

## BMM 4×4 static packaging and 3C0145840C attachment study

The [genuine duct](https://www.ebay.com/itm/325578678819) and
[opposite view](https://exist.ua/uk/vag-brand/patrubok-ynterkullera-3c0-145-840-c-23732908/)
show the small perforated tab separately from the reinforced eyes.
The two small holes are left open. No evidence identifies the mating
part or proves they carry pipe loads. The selectable seats and screw
envelopes below are hypotheses for visualization only. No measured
02Q bosses, threads, torque, bolt size or drilling pattern are implied.

| Location in owner's underside capture | Axis in model | Seating face on proposed 02Q support |
| --- | --- | --- |
| Top, differential end | +X | X 288, Y 232, Z −127 |
| Left, flat tab | Two small Z holes | Unknown, leave free |
| Bottom, radiator end | −X | X 299, Y −175, Z −110 |
| Opposite side of belly, partly obscured | +Z | X 237, Y −35, Z −188.5 |

[BMM AWD exhaust photos](https://www.abgastechnik-autoteile.de/dieselpartikelfilter-skoda-octavia-combi-2-0-tdi-4x4-1z5-sku-dpf-g3404.html)
inform the end caps, offset inlet and downstream flex. The can placement,
pressure taps, bends and front truncation at Y 635 are estimates. The
[1Z5 casting](https://www.partsbit.com/cars_parts/front-subframe-skoda-octavia-ii-combi-1z5-7402092.html)
is a visual reference for the centre section only, without variant confirmation.
The [BMM 4×4 driveshaft listing](https://www.auto-doc.ie/car-parts/drive-shaft-10162/skoda/octavia/octavia-combi-1z5/19821-2-0-tdi-4x4)
provides a candidate 601 mm length and Ø108 flange (GSP 203266).
Wheel position, joint profiles, rib patterns and all body coordinates are assumed.

Rigid duct surface distances in mm, excluding intended mounting contacts,
are 5.99 to the angle unit, 6.72 to the bell, 97.63 to the revised centre casting,
157.34 to the right shaft, 202.36 to DPF and 249.22 to the front pipe.
The lowest point is Z −234.03 versus carrier −188 and sump −173.
Keep the lower route provisional until verified against the undertray.

With a level CAD frame, static height = loaded tyre radius + hub drop below
output + 32 − 234.03. The [owner's 205/55 R16](https://github.com/ZAYEC77/skoda-octavia-history/blob/main/docs/vehicle.md)
has nominal free radius 315.95 mm. At assumed loaded radius 300 mm,
drops 0 / 30 / 45 / 60 give 98 / 128 / 143 / 158 mm respectively.
Only the 45 mm case is drawn. A measured height from road to the right
inner flange axis would replace both assumptions. Installed pitch and
roll, guards, propshaft, tunnel, suspension travel, steering, engine motion,
thermal clearance and ground impacts are outside this static check.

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

The hot duct has not been rerouted. The owner's video shows the upper
elbow but does not trace the full rigid section to the intercooler.
Clearance to this subframe cannot decide the upper versus lower route.
