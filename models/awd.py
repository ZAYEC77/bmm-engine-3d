"""Octavia II 4×4, MY2010. Rear driveline study, dimensions in mm.

The two pipes belong to one balanced service unit. The layout follows
Škoda Octavia II workshop manual (propshaft as of 06/07, rear final drive
0BR) and SSP 414, figs. S414_010, _013, _015 and _040. Distances other
than the owner's manual wheelbase/track, Ø100 output flange and the GSP
replacement shaft data below are estimates. Gear outlines describe running envelopes with tooth relief,
not generated hypoid or bevel flanks. No hydraulic or tyre dynamics.
"""
import math
from functools import lru_cache

import cadquery as cq

WHEELBASE = 2578
FRONT_TRACK = 1541
REAR_TRACK = 1514
WHEEL_OFFSET = 50  # estimated effective offset to mounting plane
CROWN_TEETH, PINION_TEETH = 27, 17
RATIO = CROWN_TEETH / PINION_TEETH
FLANGE_RADIUS = 50
FRICTIONS = 6  # illustrative stack, count varies by application (SSP 414 p.12)
HANGER = -1300  # relative to rear axle
FLEX = -363  # rear coupling, flange plane
# GSP Premium Drive Shafts 2026, p. 215, Estate 4WD BMM 6MT.
# Use nominal replacement lengths between the inner CV face and stub tip.
# Installed plunge and the position of the tip under the cap are estimated.
SHAFT_LENGTH = {'left': 594, 'right': 631}  # 2612840L / 2612930L
TIP_RECESS = 1
SEAL_RADIUS = 59.5 / 2
PIN_LENGTH = 40  # GSP H includes the plain 2 mm lead
SPLINE_LENGTH = PIN_LENGTH - 2
FLANGE_DEPTH = 36

# Motion groups use installed part keys. Input hub and output cage are
# distinct so that a disconnected driveline can have two different speeds.
PROP_KEYS = {
    'awd_front_flex': ('Передня еластична муфта карданного вала', '#39404a'),
    'awd_front_tube': ('Передня труба карданного вала', '#57616a'),
    'awd_centre_cv': ('Нерозбірний центральний шарнір карданного вала', '#969da4'),
    'awd_centre_boot': ('Пильник центрального шарніра', '#32383f'),
    'awd_rear_tube': ('Задня труба карданного вала', '#57616a'),
    'awd_rear_flex': ('Задня еластична муфта карданного вала', '#39404a'),
    'awd_damper': ('Гасник крутильних коливань задньої муфти', '#79828a'),
    'awd_input': ('Вхідний фланець муфти Haldex', '#727e87'),
    'awd_friction': ('Ведуча маточина Haldex з фрикційними дисками', '#b4804c'),
}
PINION_KEYS = {
    'awd_cage': ('Барабан Haldex зі сталевими й упорними дисками', '#a0abb5'),
    'awd_pinion': ('Ведуча шестерня задньої головної передачі', '#889298'),
}
AXLE_KEYS = {
    'awd_crown': ('Ведена шестерня задньої головної передачі', '#a7b1bb'),
    'awd_carrier': ('Корпус заднього диференціала з віссю сателітів', '#727e87'),
    'awd_upper': ('Верхній сателіт заднього диференціала', '#c1a16e'),
    'awd_lower': ('Нижній сателіт заднього диференціала', '#c1a16e'),
}
SIDES = (('left', 1, 'Лів'), ('right', -1, 'Прав'))
for side, _, adjective in SIDES:
    AXLE_KEYS.update({
        'awd_output_' + side: (adjective + 'а півосьова шестерня з вихідним фланцем', '#8e979f'),
        'awd_inner_' + side: (adjective + 'ий задній внутрішній ШРУС', '#7f8990'),
        'awd_boot_in_' + side: (adjective + 'ий задній внутрішній пильник ШРУСа', '#303840'),
        'awd_shaft_' + side: (adjective + 'а задня піввісь', '#49535d'),
        'awd_boot_out_' + side: (adjective + 'ий задній зовнішній пильник ШРУСа', '#303840'),
        'awd_outer_' + side: (adjective + 'ий задній зовнішній ШРУС', '#7f8990'),
        'awd_hub_' + side: (adjective + 'а маточина заднього колеса', '#a2acb5'),
        'awd_hub_bolt_' + side: (adjective + 'ий центральний болт задньої маточини', '#6a737d'),
        **{f'awd_cv_bolt_{side}_{i+1}': (
            f'{adjective}ий задній внутрішній ШРУС, болт {i+1}', '#a7b1b7') for i in range(6)},
    })

FIXED = {
    'awd_bearing': ('Проміжна опора карданного вала з підшипником', '#383f47'),
    'awd_hanger': ('Кронштейн проміжної опори карданного вала', '#727b85'),
    'awd_haldex_case': ('Корпус муфти Haldex IV', '#a7afb6'),
    'awd_piston': ('Кільцевий робочий поршень муфти Haldex', '#a2a9b2'),
    'awd_spring': ('Тарілчаста пружина поршня Haldex', '#575e67'),
    'awd_pump': ('Електронасос муфти Haldex V181', '#818c96'),
    'awd_filter': ('Оливний фільтр муфти Haldex з кришкою', '#4d555c'),
    'awd_accumulator': ('Гідроакумулятор муфти Haldex', '#8d9aa4'),
    'awd_valve': ('Клапан керування муфтою Haldex N373', '#a59277'),
    'awd_control': ('Блок керування повним приводом J492', '#4a545f'),
    'awd_final_case': ('Картер задньої головної передачі 0BR', '#9ea8b1'),
    'awd_mount_front': ('Передня опора заднього редуктора', '#363d44'),
    'awd_mount_left': ('Ліва задня опора редуктора', '#363d44'),
    'awd_mount_right': ('Права задня опора редуктора', '#363d44'),
}
Y_AXIS = set(PROP_KEYS) | set(PINION_KEYS)
_PARTS = {**PROP_KEYS, **PINION_KEYS, **AXLE_KEYS, **FIXED}
LABELS = {k: v[0] for k, v in _PARTS.items()}
COLORS = {k: v[1] for k, v in _PARTS.items()}


def rear_axis(m):
    y, z = m.Q_AXLE
    return y + WHEELBASE, z - m.HUB_DROP


def axes(m):
    return {**{k: (m.Q_PROP_X, 0, m.Q_AXLE[1]) for k in (*PROP_KEYS, *PINION_KEYS)},
            **{k: (0, *rear_axis(m)) for k in AXLE_KEYS}}


def speeds(wheel_turns, prop_turns):
    """Signed turns in straight-line motion, without differential slip."""
    return {**{k: prop_turns for k in PROP_KEYS},
            **{k: RATIO * wheel_turns for k in PINION_KEYS},
            **{k: wheel_turns for k in AXLE_KEYS}}


def _turn(points, axis='y'):
    """Revolve an ordered list of (station, radius) about a local shaft."""
    q = cq.Workplane('XY').polyline(points).close().revolve(360, (0, 0), (1, 0))
    if axis == 'x':
        return q
    return q.rotate((0, 0, 0), (0, 0, 1) if axis == 'y' else (0, -1, 0), 90)


def _y(m, a, b, r, x=0, z=0):
    return m.cyl(r, b-a, (x, (a+b)/2, z), 'y')


def _array(q, n, direction=(0, 1, 0)):
    return [q.rotate((0, 0, 0), direction, i*360/n) for i in range(n)]


def _cut(q, holes):
    return q.cut(cq.Compound.makeCompound([p.val() for p in holes]))


def _spider(m, a, b, pitch, phase):
    arm = m.box(pitch+24, b-a, 25, (pitch/2-3, (a+b)/2, 0)).edges('|Y and >X').fillet(10)
    arms = m.q_join([_y(m, a, b, 19), *_array(arm, 3)])
    holes = _array(_y(m, a-1, b+1, 5.5, pitch), 3)
    return _cut(arms, holes).rotate((0, 0, 0), (0, 1, 0), phase)


def _flex(m, a, b, pitch):
    # Alternating three-arm spiders on each side. Match existing 02Q
    # take-off (front PCD 64); rear PCD and bush diameters estimated.
    disc = _y(m, a+1, b-1, pitch+13).edges('%Circle').fillet(3)
    blank = m.q_join([disc, *_array(_y(m, a, b, 10, pitch), 6)])
    return _cut(blank, [_y(m, a-1, b+1, 16), *_array(_y(m, a-1, b+1, 5.5, pitch), 6)])


def _prop(m):
    start = m.Q_PROP_FACE - rear_axis(m)[0]
    p, c, r = start+24, HANGER-120, FLEX-31
    front = _turn([(p+11, 0), (p+11, 18), (p+28, 19), (p+53, 32), (p+55, 33),
                   (p+59, 33), (p+61, 32), (c, 32), (c, 29), (p+57, 29),
                   (p+32, 16), (p+32, 0)])
    # Pressed central joint. Boot and narrow journal precede the bearing.
    cv = _turn([(c, 0), (c, 32), (c+13, 43), (c+17, 43), (c+18, 42),
                (c+54, 42), (c+55, 43), (c+60, 43), (c+60, 36), (c+64, 36),
                (c+64, 0)])
    boot = _turn([(c+64, 16), (c+64, 36), (c+67, 37), (c+71, 37),
                  (c+74, 27), (c+79, 33), (c+82, 33), (c+91, 20), (c+99, 20),
                  (c+99, 16)])
    rear = _turn([(c+64, 0), (c+64, 16), (HANGER+16, 16), (HANGER+30, 30),
                  (HANGER+35, 33), (HANGER+39, 33), (HANGER+40, 32),
                  (r-42, 32), (r-40, 33), (r-36, 33), (r-34, 32),
                  (r-18, 21), (r-10, 21), (r-10, 0)])
    rear = rear.cut(_y(m, HANGER+37, r-41, 29))
    bearing = _turn([(-11, 16), (-11, 28), (-7, 30), (-7, 35), (-12, 38),
                     (-12, 47), (12, 47), (12, 38), (7, 35), (7, 30), (11, 28),
                     (11, 16)]).translate((0, HANGER, 0))
    # The longer mounting land points to the vehicle's left (+X).
    hanger = [_y(m, HANGER-11, HANGER+11, 51)]
    holes = [_y(m, HANGER-13, HANGER+13, 47)]
    for sign, reach in ((1, 118), (-1, 97)):
        hanger.append(m.box(44, 40, 5, (sign*reach, HANGER, 32)).edges('|Z').fillet(10))
        for dy in (-10, 10):
            hanger.append(m.box(reach-38, 4, 25, (sign*(reach+38)/2, HANGER+dy, 19)))
            holes.append(m.cyl(5.4, 10, (sign*(reach+4), HANGER+dy, 32)))
    return {
        'awd_front_flex': _flex(m, start, p, 32),
        'awd_front_tube': _spider(m, p, p+11, 32, 60).union(front),
        'awd_centre_cv': cv, 'awd_centre_boot': boot,
        'awd_rear_tube': rear.union(_spider(m, r-11, r, 40, 60)),
        'awd_rear_flex': _flex(m, r, FLEX, 40),
        'awd_damper': _turn([(r-2, 54), (r, 53), (FLEX-2, 53), (FLEX, 54),
                              (FLEX, 60), (FLEX-5, 60), (FLEX-5, 58), (r, 58)]),
        'awd_input': _spider(m, FLEX, FLEX+13, 40, 0).union(
            _turn([(FLEX+13, 0), (FLEX+13, 18), (FLEX+18, 23),
                   (FLEX+21, 23), (FLEX+24, 17), (-295, 17), (-295, 0)])),
        'awd_bearing': bearing,
        'awd_hanger': _cut(m.q_join(hanger), holes),
    }


def _clutch(m):
    # SSP 414 p.12. Show the two splined packs as comb sections, so each
    # set has a separate rigid motion. Adjacent disc faces touch axially.
    start, end = -279, -243
    pitch = (end-start)/(2*FRICTIONS-1)
    hub = [(-295, 0), (-295, 17), (-288, 17), (-288, 27)]
    cage = [(-284, 30), (start, 30), (start, 54)]
    for i in range(2*FRICTIONS-1):
        a, b = start+i*pitch, start+(i+1)*pitch
        if i % 2:
            cage.extend([(a, 54), (a, 30), (b, 30), (b, 54)])
        else:
            hub.extend([(a, 27), (a, 52), (b, 52), (b, 27)])
    hub.extend([(-239, 27), (-239, 0)])
    cage.extend([(end, 54), (end, 30), (-236, 30), (-236, 0), (-221, 0),
                 (-221, 24), (-228, 24), (-233, 59), (-284, 59)])
    # The piston and its preload washer stay fixed in the casing. Bearing
    # detail is represented by a stepped thrust land on the piston.
    piston = _turn([(-312, 24), (-312, 53), (-309, 53), (-309, 57),
                    (-293, 57), (-293, 49), (-284, 49), (-284, 35),
                    (-290, 35), (-290, 20), (-308, 20)])
    spring = _turn([(-321, 45), (-321, 53), (-319, 53), (-312, 32),
                    (-312, 27), (-314, 27)])
    # Schematic cage windows expose the two interleaved stacks.
    opening = m.box(14, 38, 22, (57, -261, 0)).edges('|X').fillet(3)
    drum = _cut(_turn(cage), _array(opening, 6))
    return {'awd_friction': _turn(hub), 'awd_cage': drum,
            'awd_piston': piston, 'awd_spring': spring}


def _hydraulics(m):
    # Side service plugs reach separate blind bores. J492 and N373 are
    # opposite the filter and accumulator, with V181 mounted low.
    x, z = -66, -77
    shell = [_y(m, -328, -202, 74), _y(m, -332, -319, 39),
             _y(m, -213, -202, 80), _y(m, -325, -234, 27, x, z),
             m.box(106, 108, 54, (-16, -256, -70)).edges('|Y').fillet(10),
             m.box(33, 93, 73, (75.5, -264, 0)).edges('|X').fillet(10)]
    # Reinforcing ribs and the joint flange's four bolt bosses.
    shell.extend(_array(m.box(10, 115, 5, (73, -262, 0)), 8))
    holes = [_turn([(-333, 0), (-333, 17), (-321, 17), (-321, 63),
                    (-211, 63), (-211, 20), (-201, 20), (-201, 0)]),
             _y(m, -329, -275, 16, x, z),
             m.q_axial(67, 95, 13, -264, 0)]
    for a in (40, 130, 230, 320):
        dx, dz = 79*math.cos(math.radians(a)), 79*math.sin(math.radians(a))
        shell.append(_y(m, -225, -202, 10, dx, dz))
        holes.append(_y(m, -226, -201, 4.5, dx, dz))
    parts = {}
    for key, level, length in (('awd_accumulator', 34, 43), ('awd_filter', -16, 21)):
        shell.append(m.q_axial(-105, -49, 24, -262, level))
        holes.append(m.q_axial(-107, -68, 17, -262, level))
        plug = _turn([(-105-length, 0), (-105-length, 17), (-102-length, 20),
                      (-110, 20), (-110, 22), (-105, 22), (-105, 16.9),
                      (-71, 16.9), (-71, 0)], 'x')
        parts[key] = plug.translate((0, -262, level))
    parts['awd_haldex_case'] = _cut(m.q_join(shell), holes)
    pump = _turn([(-408, 0), (-408, 9), (-403, 9), (-401, 19), (-396, 21),
                  (-333, 21), (-332, 24), (-325, 24), (-325, 15.9),
                  (-280, 15.9), (-280, 0)])
    parts['awd_pump'] = pump.union(m.box(17, 25, 13, (0, -381, 24))
                                    .edges('|Y').fillet(3)).translate((x, 0, z))
    valve = _turn([(67, 0), (67, 8), (76, 8), (76, 11), (83, 11),
                   (83, 12.9), (102, 12.9), (102, 0)], 'x')
    parts['awd_valve'] = valve.translate((0, -264, 0))
    ecu = [m.box(31, 105, 88, (107.5, -264, 0)).edges('|X').fillet(11),
           m.box(7, 108, 91, (116, -264, 0)).edges('|X').fillet(11)]
    for h in (-21, 6):
        ecu.append(m.box(21, 32, 19, (102.5, -322, h)).edges('|Y').fillet(4))
    for h in range(-30, 31, 10):
        ecu.append(m.box(6, 74, 4, (124, -264, h)))
    parts['awd_control'] = m.q_join(ecu).cut(m.q_axial(91, 102, 13, -264, 0))
    return parts


def _differential(m):
    # Front (+X) wall of the crown is tangential to the pinion sweep.
    # The pitch ratio is the 0BR 27:17 pair. Slots are visual tooth gaps.
    z = -m.HUB_DROP
    pinion = _turn([(-221, 0), (-221, 18), (-199, 18), (-199, 16),
                    (-116, 16), (-116, 23), (-91, 23), (-79, 42.5),
                    (-62, 42.5), (-52, 34), (-52, 0)])
    slot = m.box(9, 26, 6, (43, -69, 0)).rotate((43, -69, 0), (44, -69, 0), 17)
    pinion = _cut(pinion, _array(slot, PINION_TEETH)).rotate(
        (0, 0, 0), (0, 1, 0), 180/PINION_TEETH)
    crown = _turn([(42.5, 21), (42.5, 78), (45, 80), (58, 80), (61, 77),
                   (61, 57), (53, 51), (53, 21)], 'x')
    slot = m.box(26, 10, 7, (51, 80, 0)).rotate((51, 80, 0), (51, 81, 0), 18)
    crown = _cut(crown, _array(slot, CROWN_TEETH, (1, 0, 0)))
    # Open differential. Straight travel locks the satellite spin relative
    # to the cross pin. Two windows expose both side bevels and satellites.
    carrier = _turn([(-47, 12.2), (-47, 21), (-36, 21), (-36, 37),
                     (-30, 42), (32, 42), (37, 46), (42.5, 46), (42.5, 12.2),
                     (31, 12.2), (31, 37.5), (-31, 37.5), (-31, 12.2)], 'x')
    carrier = carrier.cut(m.box(44, 99, 36).edges('|Y').fillet(10)).union(m.cyl(4.5, 80))
    planet = _turn([(11, 4.5), (11, 10.5), (24, 23.5), (28, 23.5),
                    (31, 15), (31, 4.5)], 'z')
    slot = m.box(7, 4, 10, (23, 0, 25))
    planet = _cut(planet, _array(slot, 10, (0, 0, 1)))
    return {
        'awd_pinion': pinion,
        'awd_crown': crown.translate((0, 0, z)),
        'awd_carrier': carrier.translate((0, 0, z)),
        'awd_upper': planet.translate((0, 0, z)),
        'awd_lower': planet.mirror('XY').translate((0, 0, z)),
    }


def _stations(m, side, sign):
    """Outward distances to 0BR flange and wheel face from the prop axis."""
    wheel = REAR_TRACK/2 + WHEEL_OFFSET + sign*(m.FRAME_X-m.Q_PROP_X)
    return wheel - TIP_RECESS - SHAFT_LENGTH[side], wheel


def _axle(m, side, sign):
    a, b = _stations(m, side, sign)
    seat = a-FLANGE_DEPTH
    output = _turn([(11, 0), (11, 10.5), (24, 23.5), (28, 23.5), (31, 18),
                    (31, 12), (seat, 12), (seat, 23), (a-22, 23), (a-11, 44),
                    (a-11, FLANGE_RADIUS), (a, FLANGE_RADIUS), (a, 0)], 'x')
    slots = _array(m.box(10, 7, 4, (25, 23, 0)), 12, (1, 0, 0))
    holes = _array(m.q_axial(a-17, a+43, 4.3, 42, 0), 6, (1, 0, 0))
    output = _cut(output, slots + holes)
    inner = _turn([(a, 0), (a, 50), (a+6, 50), (a+9, 49), (a+34, 49),
                   (a+38, 45), (a+38, 34), (a+45, 34), (a+45, 0)], 'x')
    tip = b-TIP_RECESS
    shoulder = tip-PIN_LENGTH
    boot_face = shoulder-61
    outer = _turn([(boot_face, 0), (boot_face, 40), (shoulder-54, 40),
                   (shoulder-50, 44), (shoulder-26, 44), (shoulder-12, 37),
                   (shoulder-6, SEAL_RADIUS), (shoulder, SEAL_RADIUS), (shoulder, 17),
                   (tip-1, 17), (tip, 16), (tip, 8), (b-28, 8), (b-28, 0)], 'x')
    # Approximate trapezoidal gaps, with a plain lead at the shoulder.
    notch = (cq.Workplane('YZ', origin=(tip-SPLINE_LENGTH, 0, 0))
             .polyline([(15.5, -.45), (15.5, .45), (18, 1.2), (18, -1.2)])
             .close().extrude(SPLINE_LENGTH+1))
    outer = _cut(outer, _array(notch, m.CV_TEETH, (1, 0, 0)))
    # Five concertina folds on each gaiter with formed clamping collars.
    profile = [(0, 33), (0, 40), (5, 40), (6, 42), (10, 42)]
    for i in range(5):
        profile.extend([(15+12*i, 31-4*i), (20+12*i, 41-4*i), (22+12*i, 41-4*i)])
    boot = _turn(profile+[(76, 17), (82, 17), (82, 18), (86, 18),
                          (86, 17), (89, 17), (89, 13), (87, 13.2), (61, 13.2), (29, 21),
                          (11, 28), (5, 33)], 'x')
    hub = _turn([(shoulder, 17.1), (shoulder, 30), (shoulder+5, 35),
                 (b-24, 35), (b-17, 54), (b-14, 68),
                 (b-2, 68), (b, 66), (b, 28.55), (b+12, 28.55), (b+13, 27.55),
                 (b+13, 23), (b, 23), (b, 17.1)], 'x')
    lugs = _array(m.q_axial(b-25, b+1, 6.8, 56, 0), 5, (1, 0, 0))
    # Use the same simplified central and CV fasteners as the front
    # driveline. The six heads bear on the Ø90 face before the boot.
    screw = m.front_drive.bolt(m, False).translate((a+38-m.front_drive.CV_LENGTH, 42, 0))
    parts = {
        'output': output,
        'inner': m.front_drive.joint(_cut(inner, holes), a+45, 13),
        'boot_in': boot.cut(m.oil_ring(90, 68, 6, (2, 0, 0), 'x')).translate((a+45, 0, 0)),
        # Retain cross-sections at the boot exits. In the viewer the
        # covered journals stay coaxial with their own CV joints.
        'shaft': (m.q_axial(a+45-m.front_drive.SEAT,a+134,13)
                  .union(m.q_axial(a+134,boot_face-89,13),clean=False)
                  .union(m.q_axial(boot_face-89,boot_face+m.front_drive.SEAT,13),clean=False)),
        'boot_out': boot.mirror('YZ').translate((boot_face, 0, 0)),
        'outer': m.front_drive.joint(outer, boot_face, 13, True),
        'hub': _cut(hub, lugs),
        'hub_bolt': m.front_drive.bolt(m, True).translate((b, 0, 0)),
    }
    local = {f'awd_{key}_{side}': q for key, q in parts.items()}
    for i, fixing in enumerate(_array(screw, 6, (1, 0, 0)), 1):
        local[f'awd_cv_bolt_{side}_{i}'] = fixing
    return {key: (q if sign > 0 else q.mirror('YZ')).translate((0, 0, -m.HUB_DROP))
            for key, q in local.items()}


def _final_case(m):
    z = -m.HUB_DROP
    left = _stations(m, 'left', 1)[0] - FLANGE_DEPTH
    right = -_stations(m, 'right', -1)[0] + FLANGE_DEPTH
    body = [_turn([(-202, 0), (-202, 80), (-191, 80), (-190, 70),
                   (-114, 61), (-107, 64), (-92, 64), (-89, 58),
                   (-41, 58), (-41, 0)]),
            _turn([(right, 0), (right, 33), (right+7, 33), (right+8, 31),
                   (-65, 63), (-61, 93), (63, 93), (63, 98), (73, 98),
                   (73, 72), (left-20, 34), (left-12, 34), (left-12, 38),
                   (left, 38), (left, 0)], 'x').translate((0, 0, z)),
            m.box(109, 151, 65, (0, -126.5, -69)).edges('|Y').fillet(12)]
    for u in (-42, 0, 42):
        body.append(m.box(6, 123, 34, (u, -136, -89)))
    for level in (-33, 0, 33):
        body.append(m.box(7, 123, 33, (level, -130, 47)))
    for angle in range(0, 360, 45):
        dy, dz = 92*math.cos(math.radians(angle)), 92*math.sin(math.radians(angle))
        bolt = cq.Workplane('YZ', origin=(79, dy, z+dz)).polygon(6, 13).extrude(6)
        body.extend([m.q_axial(43, 80, 9, dy, z+dz), bolt])
    # Three rubber mounts on integral ribs. Most of each side is hollow.
    seats = {'front': (-111, -155), 'left': (142, 100), 'right': (-119, 100)}
    holes = []
    parts = {}
    for name, (x, y) in seats.items():
        x0 = 35 if x > 0 else -35
        y0 = y if name == 'front' else 55
        dx, dy = x-x0, y-y0
        for width, height, level in ((42, 9, -1), (6, 37, 20)):
            length = math.hypot(dx, dy)
            beam = m.box(length, width, height, (x0+length/2, y0, level))
            body.append(beam.rotate((x0, y0, 0), (x0, y0, 1), math.degrees(math.atan2(dy, dx))))
        body.append(m.cyl(32, 58, (x, y, 11)))
        holes.append(m.cyl(25, 65, (x, y, 11)))
        bush = _turn([(-22, 7), (-22, 28), (-18, 28), (-18, 25), (40, 25),
                      (40, 29), (45, 29), (45, 13), (48, 13), (48, 7)], 'z')
        parts['awd_mount_'+name] = bush.translate((x, y, 0))
    for a in (40, 130, 230, 320):
        dx, dz = 79*math.cos(math.radians(a)), 79*math.sin(math.radians(a))
        body.append(_y(m, -202, -175, 10, dx, dz))
        holes.append(_y(m, -203, -177, 4.5, dx, dz))
    shell = _cut(m.q_join(body), holes)
    axle_bore = _turn([(right-1, 0), (right-1, 12.4), (-55, 12.4),
                       (-55, 86), (66, 86), (66, 12.4),
                       (left+1, 12.4), (left+1, 0)], 'x')
    pinion_bore = _turn([(-203, 0), (-203, 18), (-118, 18), (-118, 25),
                         (-94, 25), (-94, 46), (-49, 46), (-49, 0)])
    parts['awd_final_case'] = shell.cut(axle_bore.translate((0, 0, z))).cut(pinion_bore)
    return parts


@lru_cache(maxsize=1)
def shapes(m):
    """Install in the powertrain frame using the existing angle-drive axis."""
    parts = {**_prop(m), **_clutch(m), **_hydraulics(m), **_differential(m), **_final_case(m)}
    for side, sign, _ in SIDES:
        parts.update(_axle(m, side, sign))
    origin = (m.Q_PROP_X, rear_axis(m)[0], m.Q_AXLE[1])
    return {k: q.translate(origin) for k, q in parts.items()}
