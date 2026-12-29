"""Dry single-plate 02Q clutch, clamped pose, in the installed BMM frame.

The 240 mm diameter and 23-spline 21.8 x 24.2 family are application data.
The teeth are straight-flank approximations. Stack heights, spring geometry,
hydraulic passage and other dimensions are estimates, all lengths in mm.
"""
from functools import lru_cache
import math

import cadquery as cq


LINING_RADIUS = 120
SPLINE_COUNT = 23
BOLT_COUNT = 6
BOLT_RADIUS = 126  # matches the secondary mass and its three centring pins
FINGERS = 18
BOLTS = tuple(f'clutch_bolt_{i+1}' for i in range(BOLT_COUNT))
INPUT_KEYS = ('clutch_disc', 'clutch_hub', 'clutch_lining_front',
              'clutch_lining_rear', 'clutch_input')
CRANK_KEYS = ('clutch_cover', 'clutch_pressure', 'clutch_diaphragm',
              'clutch_adjuster', 'clutch_bearing', *BOLTS)
# Two demonstrator end stops. They do not predict hydraulic stroke or wear.
RELEASE_SHIFT = {
    'clutch_pressure': .8, 'clutch_bearing': -2.4, 'clutch_disc': .4,
    'clutch_hub': .4, 'clutch_lining_front': .4, 'clutch_lining_rear': .4,
}
DIAPHRAGM_RADII = (28, 78, 84, 96)
LABELS = {
    'clutch_disc': 'Ведений диск зчеплення з заклепками',
    'clutch_hub': 'Шліцьова маточина веденого диска',
    'clutch_lining_front': 'Фрикційна накладка з боку маховика',
    'clutch_lining_rear': 'Фрикційна накладка з боку КПП',
    'clutch_input': 'Шліцьовий кінець первинного вала 02Q',
    'clutch_cover': 'Кожух зчеплення з пружними пластинами',
    'clutch_pressure': 'Натискний диск зчеплення',
    'clutch_diaphragm': 'Діафрагмова пружина зчеплення',
    'clutch_adjuster': 'Регулювальне кільце кошика зчеплення',
    'clutch_bearing': 'Витискний підшипник зчеплення',
    'clutch_slave': 'Центральний робочий циліндр зчеплення з трубкою',
    **{name: f'Болт кожуха зчеплення №{i}' for i, name in enumerate(BOLTS, 1)},
}
COLORS = {
    'clutch_disc': '#999da3', 'clutch_hub': '#b69a69',
    'clutch_lining_front': '#504338', 'clutch_lining_rear': '#504338',
    'clutch_input': '#8999a7', 'clutch_cover': '#a6b1b8',
    'clutch_pressure': '#807e7e', 'clutch_diaphragm': '#4e5c6d',
    'clutch_adjuster': '#c09a5c', 'clutch_bearing': '#bec7cc',
    'clutch_slave': '#353b40', **dict.fromkeys(BOLTS, '#5a6470'),
}


def _turn(profile):
    """Local X=0 at the secondary mass friction face, +X towards gearbox."""
    return cq.Workplane('XY').polyline(profile).close().revolve(360, (0, 0), (1, 0))


def _pattern(q, count, phase=0):
    return [q.rotate((0, 0, 0), (1, 0, 0), phase + i*360/count)
            for i in range(count)]


def _cut(q, tools):
    return q.cut(cq.Compound.makeCompound([tool.val() for tool in tools]))


def _spline(start, finish, female):
    # A small root and flank allowance prevents coincident mating faces.
    if female:
        stations = ((-.35, 10.9), (-.21, 12.1), (.21, 12.1), (.35, 10.9))
    else:
        stations = ((-.32, 10.76), (-.18, 11.96), (.18, 11.96), (.32, 10.76))
    points = []
    for tooth in range(SPLINE_COUNT):
        for phase, radius in stations:
            a = (tooth+phase)*math.tau/SPLINE_COUNT
            points.append((radius*math.cos(a), radius*math.sin(a)))
    return cq.Workplane('YZ', origin=(start, 0, 0)).polyline(points).close().extrude(finish-start)


def _driven(m, joint):
    # The input nose stops inside the open DMF centre. The stepped journal
    # meets the gearbox input at its parting plane.
    shaft = m.q_join([m.q_axial(-23, -16, 9.5).edges('<X').chamfer(1),
                      _spline(-17, 23, False), m.q_axial(22, joint, 13)])
    hub = _turn([(-13, 10), (-13, 17), (-11, 19.8), (-2, 19.8), (-1, 22),
                 (-1, 34), (0, 35), (3, 35), (3, 19.8), (18, 19.8),
                 (19, 18.8), (19, 10)]).cut(_spline(-15, 21, True))
    web = _turn([(3, 20), (3, 118), (5, 118), (5, 20)])
    window = m.box(6, 27, 24, (4, 55, 0)).edges('|X').fillet(7)
    web = _cut(web, _pattern(window, 8))
    # Different hole rows on the two facings expose the recessed heads.
    web = m.q_join([web, *_pattern(m.q_axial(4, 7, 4, 28), 8, 22.5),
                    *_pattern(m.q_axial(1.7, 4, 3.1, 90), 12, 15),
                    *_pattern(m.q_axial(4, 6.3, 3.1, 108), 12, 15)])

    def lining(front):
        x = 0 if front else 5
        radius = 90 if front else 108
        ring = _turn([(x, 77), (x, LINING_RADIUS), (x+3, LINING_RADIUS), (x+3, 77)])
        # Oblique grooves are shallow so the friction ring is one solid.
        groove = m.box(2, 52, 2.3, (0 if front else 8, 99, 0))
        groove = groove.rotate((0, 99, 0), (1, 99, 0), 17 if front else -17)
        return _cut(ring, _pattern(groove, 12) +
                    _pattern(m.q_axial(x-1, x+4, 3.5, radius), 12, 15))

    return dict(clutch_disc=web, clutch_hub=hub, clutch_input=shaft,
                clutch_lining_front=lining(True), clutch_lining_rear=lining(False))


def _cover(m):
    # Turned approximation to a pressing. The finger opening, side windows,
    # mounting flange and tangential drive tabs belong to the same cover.
    cover = _turn([(-1, 122), (-1, 136), (1, 138), (16, 138), (21, 134),
                   (29, 117), (29, 78), (26, 78), (26, 116), (18, 132),
                   (15, 134), (3, 134), (3, 122)])
    access = m.box(29, 32, 20, (17.5, 132, 0)).edges('|X').fillet(4)
    vent = m.box(12, 17, 25, (27, 103, 0)).edges('|X').fillet(5)
    cover = _cut(cover, _pattern(access, BOLT_COUNT))
    cover = _cut(cover, _pattern(vent, 12, 15))
    cover = _cut(cover, _pattern(m.q_axial(-3, 5, 3.75, BOLT_RADIUS), BOLT_COUNT)
                 + _pattern(m.q_axial(-3, 5, 3.25, BOLT_RADIUS), 3, 30))
    # Adjustment windows expose the index tabs. A rolled bead and the
    # heads of the diaphragm supports break up the flat pressing.
    sight = m.box(6, 8, 22, (29, 85, 0)).edges('|X').fillet(2)
    bead = _turn([(29.4, 113), (28.2, 114), (28.2, 115), (29.4, 116)])
    cover = _cut(cover.cut(bead), _pattern(sight, 3, 30))
    rivet = _turn([(28, 0), (28, 4.8), (29.4, 4.8), (30.6, 3.6),
                   (30.6, 2), (29.5, 1.4), (29.5, 0)]).translate((0, 86, 0))
    rib = m.box(4, 18, 6, (28.5, 101, 0)).edges('|X').fillet(2.8).edges('>X').fillet(1.5)
    cover = m.q_join([cover, *_pattern(rivet, 6), *_pattern(rib, 6, 30)])
    # Three strips terminate against the cylindrical pressure plate land.
    strap = m.box(3, 18, 23, (12.5, 127, 0)).cut(m.q_axial(10, 15, 120))
    cover = m.q_join([cover, *_pattern(strap, 3, 30)])

    bolt = m.q_axial(-13, 3, 3.35).edges('<X').chamfer(.5)
    bolt = bolt.union(m.q_axial(3, 4, 6)).union(m.q_axial(4, 8, 5.6).edges('>X').chamfer(.6))
    driver = cq.Workplane('YZ', origin=(5, 0, 0)).polygon(6, 6).extrude(4)
    bolt = bolt.cut(driver).translate((0, BOLT_RADIUS, 0))
    return {'clutch_cover': cover, **dict(zip(BOLTS, _pattern(bolt, BOLT_COUNT)))}


def release_deflection(radius):
    """Axial motion about the stationary annular fulcrum, in mm."""
    a, b, c, d = DIAPHRAGM_RADII
    inner = min(1, max(0, (b-radius)/(b-a)))
    outer = min(1, max(0, (radius-c)/(d-c)))
    return inner*RELEASE_SHIFT['clutch_bearing'] + outer*RELEASE_SHIFT['clutch_pressure']


def _diaphragm(m, released=False):
    a, b, c, d = DIAPHRAGM_RADII
    inner = [(27, 19), (27, a), (21.5, b), (21.5, c), (20, d), (20, 103)]
    if released:
        inner = [(x + release_deflection(r), r) for x, r in inner]
    diaphragm = _turn(inner + [(x+3, r) for x, r in reversed(inner)])
    # Radial kerfs terminate in round stress reliefs before the fulcrum.
    slot = m.box(14, 60, 2, (25, 42, 0)).union(m.q_axial(18, 32, 3.4, 72))
    return _cut(diaphragm, _pattern(slot, FINGERS))


def _spring(m):
    pressure = _turn([(8, 76), (8, 119), (9, 120), (14, 120), (16, 118),
                      (16, 106), (20, 104), (20, 96), (17, 94),
                      (17, 81), (15, 77), (9, 75)])
    adjuster = _turn([(24.5, 79), (24.5, 84), (25, 91), (26, 91), (26, 79)])
    adjuster = _cut(adjuster, _pattern(m.box(4, 7, 6, (25, 90, 0)), 6, 30))
    tab = m.box(3.5, 4, 6, (27.25, 85, 6.5)).edges('>X').chamfer(.6)
    adjuster = m.q_join([adjuster, *_pattern(tab, 3, 30)])
    return dict(clutch_pressure=pressure, clutch_diaphragm=_diaphragm(m),
                clutch_adjuster=adjuster)


def _release(m, seat):
    bearing = _turn([(30, 18), (30, 27), (31, 28), (31, 31),
                     (32, 32), (33.2, 32), (33.2, 21), (39, 21), (39, 18)])
    # The bearing sleeve slides along the guide as the annular piston extends.
    slave = _turn([(30, 14.5), (30, 18), (39, 18), (39, 21.5),
                   (33.2, 21.5), (33.2, 27), (34.5, 28), (36, 28),
                   (36, 26), (39, 26), (39, 29), (seat, 29), (seat, 14.5)])
    ear = m.box(6, 10, 13, (seat-3, 29, 0)).union(m.q_axial(seat-6, seat, 6.5, 34))
    slave = m.q_join([slave, *_pattern(ear, 3)])
    slave = _cut(slave, _pattern(m.q_axial(seat-7, seat+1, 3.3, 34), 3))
    # End the inlet on the bell's inner wall. Cast passage to bleeder not
    # reconstructed. The rotating face is separate from the fixed guide.
    tube = m.cyl(2.6, 124, (36.1, 86, 0), 'y').union(m.cyl(3.95, 8, (36.1, 37.5, 0), 'y'))
    tube = tube.intersect(m.q_axial(31, 41, 146))
    slave = slave.union(tube.rotate((0, 0, 0), (1, 0, 0), 148))
    return dict(clutch_bearing=bearing, clutch_slave=slave)


@lru_cache(maxsize=1)
def shapes(m):
    """One installed solid per ID. All rotating keys share the crank axis."""
    face = m.FLYWHEEL_FACE + 52
    local = {**_driven(m, m.Q_JOINT-face), **_cover(m), **_spring(m),
             **_release(m, m.END_FACE+102-face)}
    return {key: part.translate((face, 0, 0)) for key, part in local.items()}


@lru_cache(maxsize=1)
def released_shapes(m):
    """Move the clamped solids to the second end stop and flex the spring."""
    parts = shapes(m).copy()
    for key, shift in RELEASE_SHIFT.items():
        parts[key] = parts[key].translate((shift, 0, 0))
    parts['clutch_diaphragm'] = _diaphragm(m, True).translate((m.FLYWHEEL_FACE+52, 0, 0))
    return parts
