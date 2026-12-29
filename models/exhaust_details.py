"""Estimated BMM hot-side service parts, in engine coordinates (millimetres).

Škoda Octavia II, 2.0 TDI PD, ed. 01/2018, exhaust group 26, BMM p.231
and catalog bmm_turbo_service define the interfaces. The pilot centres,
socket sizes, bracket outline and lead lengths are reconstruction choices.
"""
import cadquery as cq


def _hex(m, flat, height, start):
    # Hex across flats, along local +Z. Turned chamfer on wrench faces.
    return (cq.Workplane('XY', origin=(0, 0, start))
            .polygon(6, flat, circumscribed=True).extrude(height)
            .edges('not |Z').chamfer(.4))


def journal(m):
    bush = m.oil_ring(14, 8.4, 8, (0, 0, 0), 'x')
    groove = m.oil_ring(15, 12, 2, (0, 0, 0), 'x')
    return bush.cut(groove).cut(m.cyl(1, 20))


def stud(m):
    return m.cyl(3, 18.5, (0, 9.25, 0), 'y').edges('%CIRCLE').chamfer(.5)


def nut(m):
    q = _hex(m, 9, 4, 1).union(m.cyl(5.5, 1, (0, 0, .5)))
    return q.cut(m.cyl(3, 8, (0, 0, 3))).rotate((0, 0, 0), (1, 0, 0), -90)


def hollow_union(m):
    # Ring screw around the flared end of the return. The lower collar
    # seats against the machined shoulder without reducing the line ID.
    q = _hex(m, 22, 5, 0).union(m.cyl(10.5, 2, (0, 0, 5)))
    return q.cut(m.cyl(9, 9, (0, 0, 3))).rotate((0, 0, 0), (1, 0, 0), -90)


def v_band(m):
    # Rolled margins and captive tangent fastener on the inlet neck.
    band = m.oil_ring(60, 56, 7, (-3.5, 0, 0), 'x')
    band = band.union(m.oil_ring(60, 49, 2, (-7, 0, 0), 'x'))
    for x in (-6, -1):
        band = band.union(m.oil_ring(62, 58, 2, (x, 0, 0), 'x'))
    for y in (-7, 7):
        ear = m.box(8, 5, 9, (-4, y, 32.5)).edges('|Y').fillet(1.5)
        band = band.union(ear)
    return (band.union(m.cyl(2, 27, (-4, 0, 33), 'y'))
            .union(m.cyl(3, 4, (-4, 11, 33), 'y')))


def intake_brace(m):
    # Upper folded rail shares the two sockets of the intake casting.
    _, y, z = m.intake_plenum_center()
    y = -y + m.TM['intake_plenum_outer'][1]/2 + 7.5
    q = m.box(63, 3, 17, (79.5, y+1.5, z)).edges('|Y').fillet(4)
    q = q.cut(m.box(24, 5, 8, (79, y+1.5, z)).edges('|Y').fillet(3.5))
    for x in (57, 102):
        q = q.union(m.cyl(2.7, 8, (x, y-1, z), 'y'))
        q = q.union(m.cyl(5, 4, (x, y+5, z), 'y'))
    q = q.union(m.box(4, 23, 17, (109, y+11.5, z)).edges('|X').fillet(2))
    return q.union(m.box(14, 3, 17, (114, y+21.5, z)).edges('|Y').fillet(2))


def suction_saddle(m):
    _, y, z = m.turbine_center()
    # Narrow land immediately after the moulded intake bead.
    r = m.AM['airbox_duct_od']/2
    q = m.oil_ring(2*r+5, 2*r, 5, (176.5, y, z), 'x')
    # Offset the return leg towards the manifold to clear the oil feed.
    leg_y = y-13.5
    leg = m.box(5, 8, 50, (176.5, leg_y, z+49))
    q = q.union(leg).cut(m.cyl(r, 7, (176.5, y, z), 'x'))
    rz = m.intake_plenum_center()[2]
    profile = [(110, rz-7), (125, rz-7), (174, z+65),
               (174, z+63), (179, z+63), (179, z+77),
               (128, rz+6), (110, rz+6)]
    q = q.union(cq.Workplane('XZ', origin=(0, leg_y+2, 0)).polyline(profile)
                .close().extrude(4).edges('|Y').fillet(.8))
    return q.union(m.cyl(4, 3, (116, leg_y+3.5, rz), 'y'))


def gas_sensor(m, reach):
    # Thermocouple, seating shoulder, ferrule and short strain relief.
    q = m.cyl(2.5, reach+1, (0, 0, (1-reach)/2))
    q = q.union(m.cyl(6, 2, (0, 0, 1))).union(_hex(m, 12, 7, 2))
    q = q.union(m.cyl(4, 15, (0, 0, 15)))
    for z in (16, 20):
        q = q.union(m.cyl(4.5, 1.5, (0, 0, z)))
    return q.union(m.cyl(2.8, 10, (0, 0, 27)))


def lambda_probe(m):
    # Heater insert has its own bore and is visible in cutaway.
    q = m.cyl(7.8, 17, (0, 0, -7))
    q = q.union(m.cyl(11, 2, (0, 0, 1))).union(_hex(m, 19, 10, 2))
    q = q.union(m.cyl(8, 24, (0, 0, 23))).union(m.cyl(5, 15, (0, 0, 40)))
    for z in (17, 23, 28):
        q = q.union(m.cyl(8.6, 2, (0, 0, z)).edges('%CIRCLE').fillet(.5))
    return q.cut(m.cyl(3, 39, (0, 0, 4)))


# Local socket coordinates on the firewall side. Independent legs keep the
# pre-filter and post-filter pressure taps separated through both nipples.
TAPS = ((127, -182), (38, -200))
SENSOR_Y = 342
SENSOR_BASE = 255


def pressure_cell(m):
    x, y, z = -186, SENSOR_Y, 286
    q = m.box(43, 20, 31, (x, y, z)).edges('|Y').fillet(6)
    q = q.union(m.box(45, 22, 3, (x, y, z+7)).edges('|Z').fillet(3))
    q = q.union(m.box(21, 15, 14, (x-28, y, z)).edges('|X').fillet(3))
    q = q.cut(m.box(14, 11, 10, (x-34, y, z)).edges('|X').fillet(2))
    for offset in (-3, 0, 3):
        q = q.union(m.box(9, .8, 1.4, (x-31, y+offset, z)))
    q = q.union(m.cyl(9, 7, (x+24, y+6, z), 'y'))
    q = q.cut(m.cyl(3.3, 9, (x+24, y+6, z), 'y'))
    for _, px in TAPS:
        q = q.union(m.cyl(4, 17, (px, y, SENSOR_BASE+8.5)))
        q = q.union(m.cyl(5, 2, (px, y, SENSOR_BASE+5)))
        q = q.cut(m.cyl(2, 20, (px, y, SENSOR_BASE+9)))
    return q


def pressure_line(m, z, x):
    path = [(-174, SENSOR_Y, z), (x, SENSOR_Y, z), (x, SENSOR_Y, SENSOR_BASE)]
    q = m.service_sweep(path, 3.5, 6)
    # Flared tube end seats on the 8 mm tapping at the filter shell.
    q = q.union(m.q_axial(-175.5, -174, 5.5, SENSOR_Y, z))
    q = q.union(m.cyl(5, 63, (x, SENSOR_Y, SENSOR_BASE-31.5)))
    for h in (SENSOR_BASE-57, SENSOR_BASE-4):
        q = q.union(m.cyl(6, 4, (x, SENSOR_Y, h)))
    return q.cut(m.service_sweep(path, 2, 6))


def wall_flow_core(m):
    """Section study. Alternate blind cells, exaggerated pitch for the viewer."""
    lo, hi = m.DPF_CORE_Z
    core = m.cyl(m.DPF_CORE_RADIUS, hi-lo, (-94, SENSOR_Y, (hi+lo)/2))
    # A coarse grid distinguishes wall flow from a through-flow catalyst.
    # No actual channel density, coating or flow resistance is inferred.
    cells = []
    for i in range(-5, 6):
        for j in range(-5, 6):
            if i*i + j*j <= 30:
                z = (hi+lo)/2 + (2 if (i+j)%2 else -2)
                cells.append(m.box(8, 8, hi-lo-2, (-94+10*i, SENSOR_Y+10*j, z)).val())
    return core.cut(cq.Compound.makeCompound(cells))


def pressure_stay(m):
    """S26-0297 items 2–4. Folded common clip and captive radial screw."""
    y, z = SENSOR_Y, 101
    # The low tube crosses this level, the hot side starts higher up.
    pad = m.box(5, 21, 18, (-172.5, y+1, z)).edges('|X').fillet(3)
    leg = m.box(5, 4, 60, (-172.5, y+11, 128))
    bridge = m.box(32, 7, 12, (-186, y+8, 152)).edges('|Y').fillet(1)
    q = pad.union(leg).union(bridge)
    for _, x in TAPS:
        clip = m.oil_ring(11, 7, 12, (x, y, 152))
        q = q.union(clip).cut(m.box(1.4, 6, 14, (x, y-5, 152)))
    bolt = _hex(m, 9, 4, 0).rotate((0,0,0), (0,1,0), -90)
    q = q.union(m.q_axial(-176, -175, 6, y, z)).union(bolt.translate((-176, y, z)))
    return q.union(m.q_axial(-170, -162, 3, y, z))


def sleeve_clamp(m):
    """Front double clamp at the join to the omitted centre exhaust."""
    x, y, z = m.DPF_EXIT[-1]
    q = m.oil_ring(56, 52, 72, (x, y, z), 'y')
    for dy in (-21, 21):
        q = q.union(m.oil_ring(61, 56, 18, (x, y+dy, z), 'y'))
        for side in (-1, 1):
            lug = m.box(16, 16, 6, (x+34, y+dy, z+side*7)).edges('|Z').fillet(3)
            q = q.union(lug)
        q = q.union(m.cyl(4, 33, (x+36, y+dy, z)))
        q = q.union(m.cyl(6, 4, (x+36, y+dy, z-12)))
        q = q.union(_hex(m, 12, 6, 10).translate((x+36, y+dy, z)))
    return q


# A10-10030 lists the three connectors. Paths and the spacing of the five
# sockets on the common rail are estimates. The other two slots stay free.
def probe_paths(m):
    z = m.turbine_center()[2]
    return {
        'lead_g39': [(-94,251,z+77.5), (-94,251,317), (-132,308,338),
                     (-190,332,349), (-190,367,349), (-190,367,374),
                     (-190,375.5,374)],
        'lead_g448': [(-155,279,z), (-187,279,z), (-214,306,310),
                      (-214,332,344), (-214,367,344), (-214,367,374),
                      (-214,375.5,374)],
        'lead_g495': [(-31,404,-69), (-17,404,-69), (-17,433,7),
                      (-158,433,19), (-241,435,88), (-272,435,163),
                      (-286,381,213),
                      (-286,339,303), (-286,339,374), (-286,375.5,374)],
    }


def probe_lead(m, path):
    q = m.service_sweep(path, 2.25, 6)
    x,y,z = path[-1]
    return q.union(m.cyl(4.8, 6, (x,y-3,z), 'y').edges('%Circle').fillet(.7))


def shapes(m):
    return {
        'dpf_core': wall_flow_core(m),
        'pressure_stay': pressure_stay(m),
        'front_double_clamp': sleeve_clamp(m),
        **{key: probe_lead(m, path) for key, path in probe_paths(m).items()},
        'turbo_journal': journal(m),
        'turbo_end_seal': m.oil_ring(14, 8.4, 2, (0, 0, 0), 'x'),
        'turbo_feed_washer': m.oil_ring(11, 8, 1, (0, 0, 0)),
        'turbo_drain_seal': m.oil_ring(22, 18, 1.5, (0, 0, 0), 'y').edges('%CIRCLE').fillet(.6),
        'turbo_drain_union': hollow_union(m),
        'exhaust_stud': stud(m),
        'exhaust_nut': nut(m),
        'turbo_outlet_seal': m.oil_ring(52, 42, 1, (0, 0, 0), 'x'),
        'turbo_outlet_clamp': v_band(m),
        'intake_brace': intake_brace(m),
        'intake_flap_ring': m.oil_ring(49, 43, 1.5, (0, 0, 0), 'x').edges('%CIRCLE').fillet(.6),
        'intake_saddle': suction_saddle(m),
        'egt_g235': gas_sensor(m, 18).rotate((0, 0, 0), (1, 0, 0), -90),
        'egt_g448': gas_sensor(m, 15).rotate((0, 0, 0), (0, 1, 0), -90),
        'egt_g495': gas_sensor(m, 15).rotate((0, 0, 0), (0, 1, 0), 90),
        'lambda_g39': lambda_probe(m),
        'probe_heater_z19': m.cyl(3, 35, (0, 0, 0)),
        'dp_sender_g450': pressure_cell(m),
        'dpf_high_line': pressure_line(m, *TAPS[0]),
        'dpf_low_line': pressure_line(m, *TAPS[1]),
    }


def poses(m, deg):
    _, y, z = m.turbine_center()
    for i, sign in enumerate((-1, 1), 1):
        x = m.TM['turbo_center_x']
        yield 'turbo_journal', f'turbo_journal_{i}', (x+sign*10, y, z)
        yield 'turbo_end_seal', f'turbo_end_seal_{i}', (x+sign*15, y, z)
    for i, x in enumerate(m.exhaust_stud_xs(), 1):
        yield 'exhaust_stud', f'exhaust_stud_{i}', (x, 59, m.HEAD_Z+13)
        yield 'exhaust_nut', f'exhaust_nut_{i}', (x, 71, m.HEAD_Z+13)
    x, uy, uz = m.turbo_oil_points(False)[-1]
    fx, fy, fz = m.turbo_oil_points(True)[0]
    _, py, pz = m.intake_plenum_center()
    offsets = {
        'turbo_feed_washer': (fx, fy, fz+.5),
        'turbo_drain_seal': (x, uy+.75, uz),
        'turbo_drain_union': (x, uy+6, uz),
        'turbo_outlet_seal': (-25.5, y, z),
        'turbo_outlet_clamp': (-25, y, z),
        'intake_flap_ring': (-155.75, -py, pz),
        'egt_g235': (-55, -m.TM['collector_y']+29.5, m.collector_z()+6),
        'egt_g448': (-123, 279, z),
        'egt_g495': (-63, 404, -69),
        'lambda_g39': (-94, 251, z+30),
        'probe_heater_z19': (-94, 251, z+34),
    }
    for name in ('intake_brace', 'intake_saddle', 'dp_sender_g450',
                 'dpf_high_line', 'dpf_low_line', 'dpf_core', 'pressure_stay',
                 'front_double_clamp', *probe_paths(m)):
        offsets[name] = (0, 0, 0)
    for key, point in offsets.items():
        yield key, key, point
