"""Octavia II road wheels in the installed BMM frame, dimensions in mm.

Škoda Crateris 1Z0 601 025 T 7ZS, 6.5J×16 ET50 for 205/55 R16.
The spoke outline follows the Škoda accessory photo. Section thicknesses,
sidewall, tread design, cap construction and valve angle are illustrative.
The local X origin is the wheel mounting face, with +X pointing outboard.
"""
from functools import lru_cache
import math

import cadquery as cq

if __package__:
    from . import awd, front_drive
else:
    import awd, front_drive


BEAD_RADIUS = 16 * 25.4 / 2
HALF_RIM = 6.5 * 25.4 / 2
WIDTH = 205
RADIUS = BEAD_RADIUS + WIDTH * .55
PITCH = 112 / 2
CORNERS = {
    'fl': (1, 'Переднє ліве'), 'fr': (-1, 'Переднє праве'),
    'rl': (1, 'Заднє ліве'), 'rr': (-1, 'Заднє праве'),
}
_PARTS = {
    'rim': ('литий диск Crateris 6,5J×16 ET50', '#bec6cc'),
    'tyre': ('шина 205/55 R16 91V', '#30353c'),
    'cap': ('центральний ковпачок диска', '#414951'),
    'valve': ('вентиль безкамерної шини', '#272d35'),
    **{f'bolt_{i}': (f'болт колеса №{i}', '#787f84') for i in range(1, 6)},
}
LABELS = {}
COLORS = {}
for _corner, (_, _name) in CORNERS.items():
    for _part, (_label, _color) in _PARTS.items():
        _key = f'wheel_{_corner}_{_part}'
        LABELS[_key] = f'{_name} колесо · {_label}'
        COLORS[_key] = _color
REAR_KEYS = {key for key in COLORS if key.startswith('wheel_r')}


def centre(m, corner):
    """Return the centre of the hub mounting plane, not the tyre midplane."""
    sign = CORNERS[corner][0]
    if corner[0] == 'f':
        y, z = m.Q_AXLE
        return front_drive.hub_face(m, sign), y, z - m.HUB_DROP
    face = m.FRAME_X + sign * (awd.REAR_TRACK / 2 + awd.WHEEL_OFFSET)
    return face, *awd.rear_axis(m)


def axes(m):
    return {f'wheel_{c}_{p}': (0, *centre(m, c)[1:]) for c in CORNERS for p in _PARTS}


def _pattern(q, count, phase=0):
    return [q.rotate((0, 0, 0), (1, 0, 0), phase + i*360/count) for i in range(count)]


def _cut(q, tools):
    return q.cut(cq.Compound.makeCompound([tool.val() for tool in tools]))


def _tyre():
    # Hollow carcass, both beads seated between the rim flanges. Model
    # four longitudinal water channels and staggered shoulder blocks.
    a, b, w, r = HALF_RIM, BEAD_RADIUS, WIDTH/2, RADIUS

    # The two wall arcs meet at the full design width with a vertical
    # tangent. Define one intermediate point on each circle.
    def wall_x(x, height, dy):
        radius = ((w-x)**2 + height**2) / (2*(w-x))
        return w - radius + math.sqrt(radius**2 - dy**2)

    low, high = wall_x(93, 34, 13), wall_x(98.6, 24, 10)
    section = (cq.Workplane('XY').moveTo(-a, b).lineTo(-a, 220)
               .threePointArc((-88, 225), (-94.5, 231))
               .lineTo(-95, 233).lineTo(-93, 233)
               .threePointArc((-low, 254), (-w, 267))
               .threePointArc((-high, 277), (-98.6, 291))
               .lineTo(-100, 291).lineTo(-99.3, 293).lineTo(-97.7, 293)
               .lineTo(-94, 302)
               .lineTo(-87, 310).lineTo(-75, 314).lineTo(-64, r))
    for x in (-55, -18, 18, 55):
        section = (section.lineTo(x-4.5, r).lineTo(x-3, r-7.5)
                   .lineTo(x+3, r-7.5).lineTo(x+4.5, r))
    section = (section.lineTo(64, r).lineTo(75, 314).lineTo(87, 310)
               .lineTo(94, 302)
               .lineTo(97.7, 293).lineTo(99.3, 293).lineTo(100, 291).lineTo(98.6, 291)
               .threePointArc((high, 277), (w, 267))
               .threePointArc((low, 254), (93, 233))
               .lineTo(95, 233).lineTo(94.5, 231)
               .threePointArc((88, 225), (a, 220))
               .lineTo(a, b).lineTo(a-14, b).lineTo(a-14, 215)
               .threePointArc((94, 267), (76, 297))
               .lineTo(56, 299).lineTo(-56, 299).lineTo(-76, 297)
               .threePointArc((-94, 267), (14-a, 215)).lineTo(14-a, b))
    shell = section.close().revolve(360, (0, 0), (1, 0))
    notch = (cq.Workplane('XY', origin=(0, 0, 307))
             .polyline([(65, -8), (96, 3), (96, 10), (65, -3)]).close().extrude(15))
    repeat = 36
    tread = _pattern(notch, repeat) + _pattern(notch.mirror('YZ'), repeat, 180/repeat)
    return _cut(shell, tread).translate((-awd.WHEEL_OFFSET, 0, 0))


def _window(x, radius, inner, half_width):
    """One radiused triangular opening, broadening towards the face."""
    y = math.sqrt(radius*radius - half_width*half_width)
    return (cq.Workplane('YZ', origin=(x, 0, 0))
            .moveTo(inner+7, -14).threePointArc((inner, 0), (inner+7, 14))
            .lineTo(y-6, half_width-2).threePointArc((y, half_width), (y+4, half_width-4))
            .threePointArc((radius, 0), (y+4, 4-half_width))
            .threePointArc((y, -half_width), (y-6, 2-half_width)).close().val())


def _rim():
    # Turn the barrel, bead ledges, rim flanges and dished face together.
    # The two window drafts form the ridge on each side of the five spokes.
    mid, b = -awd.WHEEL_OFFSET, BEAD_RADIUS
    i, o = mid-HALF_RIM, mid+HALF_RIM
    blank = front_drive.turn([
        (0, 28.65), (0, 68), (1, 70), (4, 103), (11, 165),
        (10, 176), (5, 184), (-48, 184), (-72, 195),
        (i, 195), (i-7, 200), (i-10, 217), (i-8, 220),
        (i-3, 220), (i, 216), (i, b), (-71, b), (-47, 193),
        (1, 193), (14, b), (o, b), (o, 216), (o+3, 220),
        (o+8, 220), (44, 217), (44, 199), (40, 152),
        (31, 102), (24, 76), (24, 36), (26, 34),
        (26, 32), (21, 32), (21, 28.65),
    ])
    opening = cq.Workplane(obj=cq.Solid.makeLoft([
        _window(-1, 181, 92, 52), _window(47, 204, 71, 73)], ruled=True))
    rim = _cut(blank, _pattern(opening, 5, 36))
    # Cut a shallow, rising shoulder along both edges of each spoke.
    slope = front_drive.turn([(20, 45), (20, 72), (29, 102),
                               (38, 152), (42, 199), (42, 218),
                               (50, 218), (50, 45)])
    bevel = cq.Workplane(obj=cq.Solid.makeLoft([
        _window(19, 210, 50, 91), _window(51, 218, 53, 91)], ruled=True))
    rim = _cut(rim, _pattern(bevel.intersect(slope), 5, 36))
    socket = front_drive.turn([(-1, 0), (-1, 7.8), (15, 7.8), (18, 12),
                               (18, 15), (23, 16), (26, 18), (30, 18), (30, 0)])
    return _cut(rim, _pattern(socket.translate((0, PITCH, 0)), 5))


def _bolt():
    # M14×1.5×27, thread relief for both simplified hub bores. The actual
    # spherical seat is represented by its two contact radii.
    stem = front_drive.turn([(-12, 0), (-12, 6), (-11, 6.7), (15, 6.7),
                             (15, 7.8), (18, 12), (20, 12), (21, 11), (21, 0)])
    head = (cq.Workplane('YZ', origin=(21, 0, 0)).polygon(6, 17, circumscribed=True)
            .extrude(12).edges('>X').chamfer(1))
    return stem.union(head)


def _cap():
    return front_drive.turn([(18, 25.5), (18, 28.4), (21, 28.4), (21, 31.8),
                             (26, 31.8), (28, 30), (28, 28), (27, 27), (27, 0),
                             (24, 0), (24, 25.5)])


@lru_cache(maxsize=1)
def shapes(m):
    rim = _rim()
    # Rubber valve through the well opposite spoke 1. The stem leans
    # towards the curb, clear of the brake envelope on the inside.
    def angled(q):
        return q.rotate((0, 0, 0), (0, 0, 1), 51).translate((10, -192, 0))

    bore = angled(m.q_axial(-25, 25, 5.7))
    rim = rim.cut(bore)
    valve = angled(front_drive.turn([
        (-15, 0), (-15, 7), (-14, 8), (-9, 8), (-8, 7.5), (-8, 5.7),
        (10, 5.7), (10, 6.5), (13, 6.5), (15, 5.5), (17, 4.7),
        (23, 4), (24, 4.7), (32, 4.7), (33, 4), (33, 0),
    ]))
    local = dict(tyre=_tyre(), rim=rim, valve=valve, cap=_cap())
    for n, bolt in enumerate(_pattern(_bolt().translate((0, PITCH, 0)), 5), 1):
        local[f'bolt_{n}'] = bolt
    mirrored = {k: q.mirror('YZ') for k, q in local.items()}
    result = {}
    for corner, (sign, _) in CORNERS.items():
        for key, part in (local if sign > 0 else mirrored).items():
            result[f'wheel_{corner}_{key}'] = part.translate(centre(m, corner))
    return result
