"""Octavia II 02Q AWD study, KXU ratio set (also KNP).

Counts from the Škoda 02Q allocation table. VW SSP 205 pp. 9–13 explains
the shared drivers and reversing shaft. All spatial dimensions are estimates
in the BMM frame, in mm. Teeth stop just short of the pitch surfaces so
independent phases remain clear. Profiles illustrate the reduction stages,
not the production helix, contact pattern, or load capacity.
"""
from functools import lru_cache
import math

import cadquery as cq

# (driver, driven). The fourth and sixth gears use the same 45-tooth gear.
PAIRS = {'1': (13, 49), '2': (23, 48), '3': (34, 45),
         '4': (45, 41), '5': (41, 37), '6': (45, 34)}
REVERSE = ((13, 36), (14, 23))
RATIOS = {k: b/a for k, (a, b) in PAIRS.items()}
RATIOS['R'] = -math.prod(b/a for a, b in REVERSE)
CROWN = 62
PINIONS = (16, 20)
FINAL = {k: CROWN / PINIONS[int(k in ('5', '6', 'R'))] for k in RATIOS}
BEVEL = 27/17
PITCH = 110
SHAFT_1 = ('gear_out_1', 'gear_final_1', 'gear_sync_12', 'gear_sync_34')
SHAFT_2 = ('gear_out_2', 'gear_final_2', 'gear_sync_56', 'gear_sync_R')
LABELS = {
    'gear_input': 'Первинний вал 02Q',
    'gear_out_1': 'Вторинний вал I · 1–4',
    'gear_out_2': 'Вторинний вал II · 5, 6, R',
    'gear_reverse': 'Проміжний вал заднього ходу',
    'gear_final_1': 'Ведуча шестерня головної передачі I',
    'gear_final_2': 'Ведуча шестерня головної передачі II',
    'gear_ring': 'Вінець головної передачі · 62 зубці',
    'gear_carrier': 'Корпус переднього диференціала',
    'gear_cross': 'Вісь сателітів переднього диференціала',
    'gear_sat_a': 'Верхній сателіт переднього диференціала',
    'gear_sat_b': 'Нижній сателіт переднього диференціала',
    'gear_right': 'Права півосьова шестерня з прохідним валом',
    'gear_left': 'Ліва півосьова шестерня з валом фланця',
    'gear_bevel_ring': 'Порожнистий вал і конічне колесо відбору потужності',
    'gear_bevel_pinion': 'Вихідна конічна шестерня привода кардана',
    **{'gear_fixed_'+k: 'Ведуча шестерня · '+name for k, name in
       [('1', '1 і задній хід'), ('2', '2'), ('3', '3'), ('4', '4 і 6'), ('5', '5')]},
    **{'gear_free_'+k: 'Вільна шестерня · '+k for k in RATIOS},
    **{'gear_sync_'+k: 'Синхронізатор · '+name for k, name in
       [('12', '1–2'), ('34', '3–4'), ('56', '5–6'), ('R', 'задній хід')]},
}
COLORS = {k: '#c29c60' if 'sync' in k else '#78899a' if 'fixed' in k
          else '#b4bdc7' if 'free' in k else '#95a1a8' for k in LABELS}


def _vertex(radius, base, separation, sign):
    b = math.hypot(*base)
    theta = math.atan2(base[1], base[0]) + sign*math.acos(
        (b*b + radius*radius - separation*separation) / (2*b*radius))
    return radius*math.cos(theta), radius*math.sin(theta)


def _centres(m):
    # Solve from both shared pitch circles. One mm of pitch radius per
    # tooth on the 4/6 plane is the assumed scale, not a measured module.
    d1, d2 = sum(PAIRS['4']), sum(PAIRS['6'])
    first = _vertex(d1, m.Q_AXLE, PITCH*(1+1/FINAL['1']), 1)
    second = _vertex(d2, m.Q_AXLE, PITCH*(1+1/FINAL['5']), -1)
    reverse = _vertex(d1*sum(REVERSE[0])/sum(PAIRS['1']), second, 72, -1)
    return first, second, reverse


def axes(m):
    """Points on the X axes, except for the longitudinal pinion (+Y)."""
    first, second, reverse = _centres(m)
    centres = {key: (0, *m.Q_AXLE) for key in LABELS}
    for key in centres:
        if key == 'gear_input' or key.startswith('gear_fixed_'):
            centres[key] = (0, 0, 0)
        elif key in SHAFT_1:
            centres[key] = (0, *first)
        elif key in SHAFT_2:
            centres[key] = (0, *second)
        elif key.startswith('gear_free_'):
            centres[key] = (0, *(first if key[-1] in '1234' else second))
    centres['gear_reverse'] = (0, *reverse)
    centres['gear_bevel_pinion'] = (m.Q_PROP_X, 0, m.Q_AXLE[1])
    return centres


def speeds(input_turns, diff_turns):
    """Rigid straight-line case. Free wheels follow the input even in neutral."""
    turns = dict.fromkeys(LABELS, diff_turns)
    for key in turns:
        if key == 'gear_input' or key.startswith('gear_fixed_'):
            turns[key] = input_turns
        elif key.startswith('gear_free_'):
            turns[key] = -input_turns/RATIOS[key[-1]]
        elif key in SHAFT_1:
            turns[key] = -diff_turns*FINAL['1']
        elif key in SHAFT_2:
            turns[key] = -diff_turns*FINAL['5']
    turns['gear_reverse'] = -input_turns*REVERSE[0][0]/REVERSE[0][1]
    turns['gear_bevel_pinion'] = diff_turns*BEVEL
    return turns


def hollow_bell(m, q):
    """Continue the existing through bore to the carrier's bearing shoulder."""
    x = m.Q_JOINT
    return q.cut(m.q_axial(m.END_FACE+42, x+1, 22, *m.Q_AXLE)).cut(
        m.q_axial(x-17, x+1, 44, *m.Q_AXLE))


def hollow_angle(m, q):
    """The transverse sleeve must clear the continuous right half shaft."""
    x, (y, z) = m.Q_PROP_X, m.Q_AXLE
    return q.cut(m.q_axial(x-42, x+40, 58, y, z)).cut(
        m.cyl(36, 43, (x, y+52, z), 'y')).cut(m.cyl(18, 58, (x, y+88, z), 'y'))


def hollow_case(m, q):
    """Replace solid packaging volumes by an enclosed three-lobe gear chamber.

    Keep the starter scallop, selector, cover and mount. The original
    exterior proxy lacked room for the crown wheel and both shaft stacks.
    """
    x, end, diff = m.Q_JOINT, m.Q_END, m.Q_AXLE
    first, second, reverse = _centres(m)
    casting = m.q_join([
        q, m.q_axial(x, x+24, PITCH+7, *diff),
        m.q_taper(x+23, x+34, PITCH+7, 68, *diff),
        m.q_axial(x+2, x+68, 75, *first),
        m.q_taper(x+67, x+76, 75, 56, *first),
        m.q_axial(x+74, end, 56, *first),
        m.q_axial(x+7, end, 53, *second),
        m.q_axial(x+16, x+80, 57, *reverse),
    ])
    cavities = [
        m.q_axial(x-1, end+1, 13.4),
        m.q_axial(x+6, end-2, 48),
        m.q_axial(x+6, x+68, 70, *first),
        m.q_axial(x+66, end-2, 51, *first),
        m.q_axial(x+6, end-2, 47, *second),
        m.q_axial(x+20, x+77, 52, *reverse),
        m.q_axial(x-1, x+51, 44, *diff),
        m.q_axial(x+6, x+23, PITCH+2, *diff),
        m.q_axial(x+50, x+74, 15, *diff),
    ]
    return casting.cut(m.q_join(cavities))


# Sleeve stations, width and travel, measured from the joint towards +X.
# A selected sleeve meets the corresponding wheel by its end face.
SHIFTS = {'1': ('gear_sync_12', 3), '2': ('gear_sync_12', -3),
          '3': ('gear_sync_34', 4), '4': ('gear_sync_34', -4),
          '5': ('gear_sync_56', 7), '6': ('gear_sync_56', -7),
          'R': ('gear_sync_R', 3)}
SLEEVES = {'12': (40, 51), '34': (85, 99), '56': (88, 110), 'R': (24, 37)}
PLANES = {'1': (54, 66), '2': (24, 37), '3': (103, 115),
          '4': (69, 81), '5': (117, 127), '6': (69, 81), 'R': (40, 52)}


def _turn(profile, yz=(0, 0)):
    return (cq.Workplane('XY').polyline(profile).close().revolve(360, (0, 0), (1, 0))
            .translate((0, *yz)))


def _wheel(m, yz, a, b, count, pitch, bore, envelope):
    """Visible tooth count at pitch-limited radius and a relieved web."""
    outer = pitch - .18
    if envelope:
        return m.oil_ring(2*outer, 2*bore, b-a, ((a+b)/2, *yz), 'x')
    root = outer - 1.8*pitch/count
    points = []
    for i in range(count):
        for step, radius in ((-.32, root), (-.18, outer), (.18, outer), (.32, root)):
            angle = 2 * math.pi * (i+step) / count
            points.append((radius*math.cos(angle), radius*math.sin(angle)))
    sketch = (cq.Workplane('YZ', origin=(a, *yz)).polyline(points).close()
              .moveTo(0, 0).circle(bore))
    if root-bore > 20:
        radius = (root+bore)/2
        for i in range(8):
            angle = math.pi*i/4
            sketch = sketch.moveTo(radius*math.cos(angle), radius*math.sin(angle)).circle(
                min(.22*(root-bore), radius*.17))
    return sketch.extrude(b-a)


def _sleeve(m, yz, start, end, group, envelope):
    if envelope:
        travel = [0, *(SHIFTS[k][1] for k in group)]
        low, high = start+min(travel), end+max(travel)
        return m.oil_ring(56, 24, high-low, ((low+high)/2, *yz), 'x')
    mid = (start+end)/2
    return _turn([(start, 12), (start, 24), (start+1, 28), (mid-2, 28),
                  (mid-2, 24.5), (mid+2, 24.5), (mid+2, 28), (end-1, 28),
                  (end, 24), (end, 12)], yz)


def _cluster(m, envelope):
    """Two output shafts remain coupled through the common final wheel."""
    x, end = m.Q_JOINT, m.Q_END
    first, second, reverse = _centres(m)
    parts = {'gear_input': m.q_axial(x, end, 13)}
    for i, yz in enumerate((first, second), 1):
        parts[f'gear_out_{i}'] = _turn([
            (x+6, 0), (x+6, 17), (x+8, 17), (x+8, 12), (end-2, 12), (end-2, 0)], yz)
        parts[f'gear_final_{i}'] = _wheel(
            m, yz, x+8, x+21, PINIONS[i-1], PITCH*PINIONS[i-1]/CROWN, 12, envelope)
    for k, (driver, driven) in PAIRS.items():
        yz = first if k in '1234' else second
        unit = math.hypot(*yz)/(driver+driven)
        a, b = (x+s for s in PLANES[k])
        if k != '6':
            parts['gear_fixed_'+k] = _wheel(
                m, (0, 0), a, b, driver, unit*driver, 13, envelope)
        parts['gear_free_'+k] = _wheel(
            m, yz, a, b, driven, unit*driven, 12.2, envelope)
    for group, (start, stop) in SLEEVES.items():
        parts['gear_sync_'+group] = _sleeve(
            m, first if group in ('12', '34') else second, x+start, x+stop,
            group, envelope)
    # The first-speed driver also powers the large wheel of the reversing
    # cluster. Its smaller pinion drives the free reverse wheel on shaft II.
    (_, big), (small, driven) = REVERSE
    unit = math.dist(reverse, second)/(small+driven)
    a, b = (x+s for s in PLANES['R'])
    c, d = (x+s for s in PLANES['1'])
    parts['gear_free_R'] = _wheel(m, second, a, b, driven, unit*driven, 12.2, envelope)
    parts['gear_reverse'] = m.q_join([
        m.q_axial(x+20, x+77, 10, *reverse),
        _wheel(m, reverse, a, b, small, small*unit, 10, envelope),
        _wheel(m, reverse, c, d, big, big*math.hypot(*reverse)/sum(REVERSE[0]), 10, envelope),
    ])
    parts['gear_ring'] = _wheel(m, m.Q_AXLE, x+8, x+21, CROWN, PITCH, 42, envelope)
    return parts


def _grooves(m, wheel, count, station, radius, length, slope=0):
    # One shallow gash along each cone generator. The depth leaves the
    # relieved wheel within its smooth, rotation-invariant envelope.
    slot = m.box(length, 4.4, 4).rotate((0, 0, 0), (0, 0, 1), math.degrees(math.atan(slope)))
    slot = slot.translate((station, radius, 0))
    tools = [slot.rotate((0, 0, 0), (1, 0, 0), 360*i/count).val() for i in range(count)]
    return wheel.cut(cq.Compound.makeCompound(tools))


def _differential(m, envelope):
    """Cutaway cage, transverse pin and four truncated pitch cones.

    Side gears and their stubs are shown together. The straight-line model
    carries both satellites with the cage without spin on the cross pin.
    """
    x, (y, z) = m.Q_JOINT+17, m.Q_AXLE
    barrel = _turn([(x-34, 14), (x-34, 35), (x-28, 42), (x+28, 42),
                    (x+34, 35), (x+34, 14), (x+28, 14), (x+28, 33),
                    (x-28, 33), (x-28, 14)], m.Q_AXLE)
    if not envelope:
        barrel = barrel.cut(m.cyl(17, 100, (x, y, z), 'y')).cut(
            m.cyl(4.2, 100, (x, y, z)))
    parts = {'gear_carrier': barrel}
    if not envelope:
        parts['gear_cross'] = m.cyl(4, 83, (x, y, z))
        sat = _turn([(12.5, 4.2), (12.5, 12), (21, 20.5), (24, 20.5),
                     (24, 16), (26, 14), (26, 4.2)])
        # Twelve gaps illustrate equal side/satellite pitch cones.
        # The actual planet tooth count is unknown.
        sat = _grooves(m, sat, 12, 22, 20, 9)
        for key, rotation in (('a', -90), ('b', 90)):
            parts['gear_sat_'+key] = sat.rotate((0, 0, 0), (0, 1, 0), rotation).translate((x, y, z))
    for side, sign, tip in [('right', -1, 6), ('left', 1, m.Q_FLANGE_SEAT)]:
        length = abs(tip-x)
        profile = [(12.5, 0), (12.5, 12), (21, 20.5), (24, 20.5), (24, 15),
                   (26, 13), (length, 13), (length, 10.8), (length+15, 10.8),
                   (length+15, 0)]
        sidegear = _turn(profile)
        if not envelope:
            sidegear = _grooves(m, sidegear, 12, 22, 20, 9)
        if sign < 0:
            sidegear = sidegear.mirror('YZ')
        parts['gear_'+side] = sidegear.translate((x, y, z))
    return parts


def _bevel(m, envelope):
    """The angular drive takes power from the cage, not the right stub."""
    x, (y, z) = m.Q_PROP_X, m.Q_AXLE
    # Matched pitch cones. At the wide end a 54 mm radius drives a 34 mm
    # radius. Trim the approach to leave running clearance.
    ring = _turn([(x-39, 14), (x-39, 48), (x-37, 54), (x-34.3, 54),
                  (x-26.3, 26*BEVEL), (x-26.3, 36), (x-29, 34), (x-29, 28),
                  (x-22, 21), (m.Q_JOINT-17, 21), (m.Q_JOINT-17, 14)])
    pinion = _turn([(26*BEVEL, 0), (26*BEVEL, 25.7), (54, 33.7), (58, 33.7),
                    (59, 31), (59, 22), (66, 17), (84, 17), (85, 16), (115, 16),
                    (115, 0)])
    if not envelope:
        ring = _grooves(m, ring, 27, x-30.3, 30*BEVEL, 19, -BEVEL)
        pinion = _grooves(m, pinion, 17, 30*BEVEL, 29.7, 19, 1/BEVEL)
    return {'gear_bevel_ring': ring.translate((0, y, z)),
            'gear_bevel_pinion': pinion.rotate((0, 0, 0), (0, 0, 1), 90).translate((x, y, z))}


@lru_cache(maxsize=1)
def shapes(m):
    return {**_cluster(m, False), **_differential(m, False), **_bevel(m, False)}


def swept(m):
    """Circular bounds over independent gear phases and all sleeve throws.

    The rigid spider and cross-pin are wholly inside the carrier OD. They
    share its phase, so their internal checks use the actual assembly.
    """
    return {**_cluster(m, True), **_differential(m, True), **_bevel(m, True)}
