"""Octavia II 4x4 suspension, wheel bearings and brake envelopes (mm).

One half axle is built about the vehicle centre plane, +X outboard,
+Y rearwards, Z=0 at the wheel centre. Mirror installed shapes, never
the rotation convention. Reference choices and estimates in docs/chassis.md.
"""
from functools import lru_cache
import math

import cadquery as cq

if __package__:
    from . import awd, front_drive, road_wheel
else:
    import awd, front_drive, road_wheel

# Local anchors for the nominal pose. The rear spring sits on the lower
# arm, independently of the damper. Strut lengths are along the local axis.
FRONT_BASE = (626, 18, 42)
FRONT_AXIS = (-80, 90, 420)
REAR_BASE = (610, 66, 3)
REAR_AXIS = (-48, 12, 380)
FRONT_LENGTH = 417
REAR_LENGTH = 360
SPRING_START = 186
REAR_SPRING = (507, 114, -52)
REAR_TOP = 186
TRAVEL = 25
COMMON = {
    'carrier': ('Корпус маточини', '#838e96'),
    'bearing': ('Зовнішнє кільце підшипника', '#646e78'),
    'damper': ('Амортизатор', '#384350'),
    'rod': ('Шток амортизатора', '#d4dce0'),
    'mount': ('Верхня опора амортизатора', '#505960'),
    'spring': ('Гвинтова пружина', '#485464'),
    'lower': ('Нижній поперечний важіль', '#65717a'),
    'disc': ('Гальмівний диск', '#b0b6bc'),
    'caliper': ('Гальмівний супорт зі скобою', '#7e898e'),
}
FRONT = {'ball': ('Кульова опора', '#737b80'),
         'link': ('Стійка стабілізатора', '#9aa5ac')}
REAR = {'upper': ('Верхній поперечний важіль', '#4b555d'),
        'toe': ('Тяга сходження', '#626b73'),
        'trailing': ('Поздовжній важіль', '#4d5962'),
        'seat': ('Верхня опора пружини', '#383f48')}
LABELS = {'susp_rear_frame': 'Задній підрамник 4×4'}
COLORS = {'susp_rear_frame': '#444f5c'}
for _corner, (_, _label) in road_wheel.CORNERS.items():
    for _suffix, (_part, _color) in {**COMMON, **(FRONT if _corner[0]=='f' else REAR)}.items():
        _key = f'susp_{_corner}_{_suffix}'
        LABELS[_key] = f'{_part} · {_label.lower()} колесо'
        COLORS[_key] = _color
REAR_KEYS = {f'susp_r{side}_disc' for side in 'lr'}


def axes(m):
    return {f'susp_{corner}_disc': (0, *road_wheel.centre(m, corner)[1:])
            for corner in road_wheel.CORNERS}


def _bar(a, b, radius):
    u, v = cq.Vector(a), cq.Vector(b)
    return cq.Workplane(obj=cq.Solid.makeCylinder(radius, (v-u).Length, u, v-u))


def _pad(m, p, dims, fillet=5, axis='Z'):
    return m.box(*dims, p).edges('|'+axis).fillet(fillet)


def _bush(m, p, radius, length, axis='y', bore=7):
    return m.cyl(radius, length, p, axis).cut(m.cyl(bore, length+2, p, axis))


def _coil(length, radius, wire):
    # A circular section normal to the helix avoids the creases of a
    # segmented polyline. The wire ends bear against the two spring seats.
    pitch = (length - 2*wire)/6
    path = cq.Wire.makeHelix(pitch, 6*pitch, radius, center=(0, 0, wire))
    plane = cq.Plane((radius, 0, wire), (1, 0, 0), (0, 2*math.pi*radius, pitch))
    return cq.Workplane(plane).circle(wire).sweep(path, isFrenet=True)


def _incline(q, front):
    normal = cq.Vector(FRONT_AXIS if front else REAR_AXIS)
    axis = cq.Vector(0, 0, 1)
    return q.rotate((0, 0, 0), axis.cross(normal).toTuple(),
                    math.degrees(axis.getAngle(normal))).translate(FRONT_BASE if front else REAR_BASE)


def _shock(m, front):
    height = FRONT_LENGTH if front else REAR_LENGTH
    radius = 27.5 if front else 23
    shoulder = 239 if front else 205
    # Local section of body, wiper, piston rod, upper pad and top nut.
    body = front_drive.turn([(0, 0), (0, radius-3), (3, radius), (shoulder-10, radius),
                             (shoulder-9, radius+2), (shoulder-2, radius+2),
                             (shoulder, radius), (shoulder, 0)]).rotate((0,0,0),(0,-1,0),90)
    rod = m.cyl(11, height-shoulder, (0,0,(height+shoulder)/2))
    upper = m.cyl(39, 24, (0,0,12)).edges('%Circle').fillet(3)
    if front:
        # Pressed spring pan, reinforcing annulus and stabiliser link ear.
        pan = front_drive.turn([(SPRING_START-24,25), (SPRING_START-24,30),
                                (SPRING_START-10,55), (SPRING_START-9,64),
                                (SPRING_START,64), (SPRING_START,25)])
        body = m.q_join([body,pan.rotate((0,0,0),(0,-1,0),90),
                         _pad(m,(-36,0,130),(45,14,31),6,'Y')])
        spring = _incline(_coil(height-SPRING_START,53,6.7).translate((0,0,SPRING_START)),True)
        upper = m.q_join([upper,m.cyl(63,8,(0,0,4)),m.cyl(55,8,(0,0,22))])
        for i in range(3):
            r = math.radians(120*i)
            upper = upper.union(m.cyl(5,19,(47*math.cos(r),47*math.sin(r),35)))
    else:
        x,y,z = REAR_SPRING
        spring = _coil(REAR_TOP-z,54,6.5).translate((x,y,z))
        upper = upper.union(_pad(m,(0,0,12),(49,120,14),12))
        for sign in (-1,1):
            upper = upper.cut(m.cyl(6,35,(0,sign*48,12)))
    nut = cq.Workplane('XY',origin=(0,0,23)).polygon(6,24).extrude(14)
    upper = upper.union(nut)
    return dict(damper=_incline(body,front), rod=_incline(rod,front),
                mount=_incline(upper.translate((0,0,height)),front), spring=spring)


def _brake(m, front, x):
    # The original wheel seat already includes the central disc clamping
    # thickness. Model the hat outwards from the OD of this combined flange.
    r,t,h = (144,25,50) if front else (128,12,48)
    out = -h+t
    profile = [(-11,68), (-11,73), (-h+4,79), (-h,87), (-h,r-1), (-h+1,r)]
    if front:
        profile += [(-h+8,r), (-h+8,91), (out-8,91), (out-8,r)]
    profile += [(out-1,r),(out,r-1),(out,89),(out+3,85),(-3,79),(0,74),(0,68)]
    rotor = front_drive.turn(profile).translate((x,0,0))
    # C-section floating caliper. The pad clearances remain open through
    # one full revolution. The stationary bridge connects to the upright.
    pad = [(x-74,92),(x-h-2,92),(x-h-2,r+3),(x+out+2,r+3),
           (x+out+2,98),(x-10,98),(x-10,r+11),
           (x-18,r+18),(x-60,r+18),(x-74,r+10)]
    shell = (cq.Workplane('XY').polyline(pad).close().revolve(50,(0,0),(1,0))
             .rotate((0,0,0),(1,0,0),-25))
    shell = m.q_join([shell, m.cyl(27 if front else 21,24,(x-71,r-26,0),'x'),
                      _pad(m,(x-70,81,0),(18,40,40),7,'X'),
                      *[m.cyl(10,28,(x-69,r-28,d*44),'x') for d in (-1,1)]])
    return dict(disc=rotor,caliper=shell)


def _knuckle(m, x):
    bearing = _bush(m,(x-32,0,0),50,14,'x',35)
    # Shared outer race. The steering knuckle wraps the CV shoulder.
    carrier = _bush(m,(x-51,0,0),66,52,'x',50)
    carrier = carrier.union(_pad(m,(x-67,49,0),(24,24,36),5,'X'))
    # Caliper seat is tangent to the flat at y=61, outside the bearing.
    carrier = carrier.cut(m.box(38,20,48,(x-68,71,0)))
    return dict(bearing=bearing, carrier=carrier)


def _front(m, x):
    parts = {**_knuckle(m,x), **_brake(m,True,x), **_shock(m,True)}
    seat = _incline(_bush(m,(0,0,34),38,68,'z',27.5),True)
    bridge = _bar((628,19,76),(x-59,0,44),19)
    lug = _pad(m,(715,0,-84),(48,49,48),10)
    lever = _bar((718,0,-78),(x-52,0,-46),20)
    carrier = m.q_join([parts['carrier'],seat,bridge,lug,lever])
    # Machine two bores after casting the arms.
    parts['carrier'] = (carrier.cut(_incline(m.cyl(27.5,104,(0,0,34)),True))
                        .cut(m.cyl(50,200,(x-70,0,0),'x')))
    # The outboard ball stud meets the bottom of the upright. The arm
    # bears on the side casting at the two existing mounting pads.
    parts['ball'] = m.q_join([m.cyl(20,17,(715,0,-116.5)),
                              m.cyl(27,7,(715,0,-128.5)),m.cyl(17,17,(715,0,-140.5))])
    # Stamped wishbone with a relieved centre and two cylindrical pivots.
    outline = [(477,-27),(539,-23),(700,-26),(738,-19),(738,18),
               (683,45),(496,220),(462,223),(462,184),(532,60),(537,18),(477,15)]
    opening = [(556,14),(663,4),(551,114)]
    def sheet(points,z,h,r):
        return cq.Workplane('XY',origin=(0,0,z)).polyline(points).close().extrude(h).edges('|Z').fillet(r)
    arm = sheet(outline,-149,17,9).cut(sheet(opening,-155,40,12))
    arm = arm.cut(m.cyl(17,28,(715,0,-140)))
    # Front eye registers under the existing console. The rear eye is
    # tangent to its outboard wall at the bend in the casting.
    rear=(466,208,-74)
    arm=m.q_join([arm, m.cyl(23,32,(477,-7,-134),'y'),
                  _bar((476,201,-137),rear,17),m.cyl(23,32,rear)])
    arm=arm.cut(m.cyl(7,52,(477,-7,-134),'y')).cut(m.cyl(8,65,rear))
    parts['lower']=arm.cut(m.frame_console(1).translate((-m.FRAME_X,-m.Q_AXLE[0],
                                                      m.HUB_DROP-m.Q_AXLE[1])))
    # Link between the existing anti-roll bar eye and the strut tab.
    origin=(493.5,51,4)
    tip=_incline_point((-58.5,0,130))
    a=(origin[0]+10,*origin[1:])
    b=(tip[0]-10,*tip[1:])
    parts['link']=m.q_join([m.cyl(12,20,a,'x'),_bar(a,b,6),m.cyl(10,20,b,'x')]).cut(parts['damper'])
    return parts


# Socket centres in the rear subframe and machined faces on the upright.
REAR_ARMS = {
    'upper': ((348,-32,85),(695,-22,90),15),
    'toe': ((350,-116,-18),(679,-96,-21),12),
    'lower': ((346,112,-76),(678,62,-78),21),
}
TRAILING_EYE = (610,-414,-65)


def _control(m, a, b, size):
    # Rounded ribbed channel with a mounting eye at either end.
    length = math.dist(a,b)
    width = min(size*2.2, 31)
    local = _pad(m,(length/2,0,0),(length,width,size*1.4),4,'X')
    pocket = _pad(m,(length/2,0,size*.45),(length-64,width-10,size),5)
    local = local.cut(pocket)
    direction = cq.Vector(b)-cq.Vector(a)
    start = cq.Vector(1,0,0)
    beam = local.rotate((0,0,0),start.cross(direction).toTuple(),
                        math.degrees(start.getAngle(direction))).translate(a)
    return m.q_join([beam, *[m.cyl(size+4,36,p,'y') for p in (a,b)]]).cut(
        m.q_join([m.cyl(7,80,p,'y') for p in (a,b)]))


def _rear(m, x):
    parts = {**_knuckle(m,x), **_brake(m,False,x), **_shock(m,False)}
    for name, (a,b,size) in REAR_ARMS.items():
        parts[name] = _control(m,a,b,size)
    sx,sy,sz = REAR_SPRING
    saddle = m.cyl(69,17,(sx,sy,sz-8.5)).edges('<Z').fillet(8)
    parts['lower'] = parts['lower'].union(saddle)
    parts['seat'] = m.cyl(65,14,(sx,sy,REAR_TOP+7)).edges('>Z').fillet(5)
    # Trailing arm is a vertical blade, forward bush across the vehicle.
    blade = (cq.Workplane('YZ',origin=(599,0,0))
             .polyline([(-414,-84),(-329,-101),(-165,-100),(-72,-75),
                        (-66,-34),(-196,-52),(-325,-63),(-414,-46)])
             .close().extrude(22).edges('|X').fillet(9))
    rib = _bar((610,-399,-79),(610,-160,-95),9)
    foot = _bar((606,-84,-55),(710,-57,-56),18)
    parts['trailing'] = m.q_join([blade,rib,foot,m.cyl(32,66,TRAILING_EYE,'x')]).cut(
        m.cyl(8,72,TRAILING_EYE,'x'))
    # Separate rear damper clevis and tapered arms to the four outer eyes.
    links = [_bar((x-56,-12,46),(696,-22,90),19),
             _bar((x-53,-40,-17),(678,-96,-21),17),
             _bar((x-57,8,-45),(676,62,-78),19),
             _bar((x-57,-24,-46),(690,-62,-54),22),
             _bar((700,50,-74),(616,66,-37),16),
             m.cyl(24,56,(610,66,-18))]
    carrier = m.q_join([parts['carrier'],*links]).cut(m.cyl(50,180,(x-76,0,0),'x'))
    for key in ('damper','upper','lower','toe','trailing'):
        carrier = carrier.cut(parts[key])
    parts['carrier'] = carrier
    return parts


def _frame(m):
    """Crossmembers bridge above 0BR and pick up its three rubber mounts."""
    beams = [_pad(m,(0,y,155),(704,57,51),11,'X') for y in (-165,141)]
    holes = []
    for sign in (-1,1):
        beams.append(_pad(m,(sign*334,0,150),(58,384,52),10,'Y'))
        for y in (-178,159):
            p = (sign*350,y,158)
            beams.append(m.cyl(36,76,p))
            holes.append(m.cyl(19,85,p))
        for (px,py,pz),_,size in REAR_ARMS.values():
            # Open axle side of the fork for arm rotation.
            for d in (-1,1):
                x,y = sign*px,py+d*22
                beams.append(_pad(m,(x,y,(pz+145)/2-7),(28,8,159-pz),3,'Y'))
            holes.append(m.cyl(7,61,(sign*px,py,pz),'y'))
    for dx,dy in ((-111,-155),(142,100),(-119,100)):
        x = m.Q_PROP_X-m.FRAME_X+dx
        z = m.HUB_DROP+48
        beams.extend([m.cyl(23,156-z,(x,dy,(156+z)/2)),
                      _pad(m,(x,dy+(-12 if dy<0 else 29),151),(41,66,42),8,'Y')])
        holes.append(m.cyl(7,115,(x,dy,z+45)))
    q = m.q_join(beams).cut(cq.Compound.makeCompound([p.val() for p in holes]))
    return q.translate((m.FRAME_X,*awd.rear_axis(m)))


@lru_cache(maxsize=1)
def shapes(m):
    parts = {'susp_rear_frame': _frame(m)}
    for axle, track, build in (('f',awd.FRONT_TRACK,_front),('r',awd.REAR_TRACK,_rear)):
        _,y,z = road_wheel.centre(m,axle+'l')
        for suffix,q in build(m,track/2+awd.WHEEL_OFFSET).items():
            for side,part in (('l',q),('r',q.mirror('YZ'))):
                parts[f'susp_{axle}{side}_{suffix}'] = part.translate((m.FRAME_X,y,z))
    return parts


def payload(m):
    """Geometry-driven viewer rig. Each pair of endpoints is in installed mm."""
    corners = {}
    for corner,(sign,_) in road_wheel.CORNERS.items():
        front = corner[0]=='f'
        side = 'left' if sign==1 else 'right'
        x,y,z = road_wheel.centre(m,corner)

        def world(p):
            return (m.FRAME_X+sign*p[0],y+p[1],z+p[2])

        prefix = 'susp_'+corner+'_'
        delta = cq.Vector(FRONT_AXIS if front else REAR_AXIS).normalized()
        base = cq.Vector(FRONT_BASE if front else REAR_BASE)
        top = base+delta*(FRONT_LENGTH if front else REAR_LENGTH)
        rigid = [prefix+k for k in ('carrier','bearing','damper','caliper','disc')]
        rigid.extend(k for k in road_wheel.COLORS if k.startswith('wheel_'+corner+'_'))
        if front:
            rigid.append(prefix+'ball')
            rigid.extend(k for k in front_drive.COLORS if k.startswith(side+'_')
                         and ('outer' in k or 'hub' in k))
            inner = front_drive.inner_face(m,sign)+sign*front_drive.BOOT_END
            outer = x-sign*(front_drive.HUB_DEPTH+front_drive.BOOT_END)
            shaft = side+'_halfshaft'
            pin = _incline_point((-58.5,0,130))
            links = {'lower': [(477,-7,-134),(715,0,-140)],
                     'link': [(493.5,51,4),pin]}
            spring = [(base+delta*SPRING_START).toTuple(),top.toTuple()]
            ratio = 1
        else:
            rigid += [f'awd_{s}_{side}' for s in ('outer','boot_out','hub','hub_bolt')]
            inner = x-sign*(awd.TIP_RECESS+awd.SHAFT_LENGTH[side]-45)
            outer = x-sign*(awd.TIP_RECESS+awd.PIN_LENGTH+61)
            shaft = 'awd_shaft_'+side
            links = {k:[a,b] for k,(a,b,_) in REAR_ARMS.items()}
            links['trailing'] = [TRAILING_EYE,(710,-57,-56)]
            spring = [REAR_SPRING,(*REAR_SPRING[:2],REAR_TOP)]
            a,b = links['lower']
            ratio = (REAR_SPRING[0]-a[0])/(b[0]-a[0])
        spans = {prefix+k:list(map(world,p)) for k,p in links.items()}
        spans[shaft] = [(inner,y,m.Q_AXLE[1] if front else z),(outer,y,z)]
        corners[corner] = dict(face=(x,y,z), sign=sign, rigid=rigid, links=spans,
                               rod=[world(base.toTuple()),world(top.toTuple())],
                               spring=list(map(world,spring)), leverage=ratio)
    return dict(corners=corners, limit=TRAVEL, radius=road_wheel.RADIUS,
                sidewall=road_wheel.WIDTH/2-awd.WHEEL_OFFSET+1)


def _incline_point(p):
    axis = cq.Vector(0,0,1)
    normal = cq.Vector(FRONT_AXIS)
    return cq.Vertex.makeVertex(*p).rotate((0,0,0),axis.cross(normal).toTuple(),
        math.degrees(axis.getAngle(normal))).translate(FRONT_BASE).Center().toTuple()
