"""Octavia II 1Z wheel guidance, left side in the vehicle centre plane (mm).

X points outboard, Y rearward, Z=0 at the hub. Upper seat, clevis and rear
console are estimated installation points. Dimensions and sources in
docs/chassis.md. The two bearing centres below define one longitudinal axis.
"""
import math

import cadquery as cq
import numpy as np


EXTRA = {
    'bush': ('Передній сайлентблок важеля', '#42484e'),
    'pivot': ('Осьовий болт важеля M12×1,5×110', '#b7bdbf'),
    'bracket': ('Кронштейн із заднім сайлентблоком важеля', '#929a9e'),
    'pinch': ('Стяжний болт кулака M12×1,5×80', '#b7bdbf'),
}

FRONT = (477, -7, -143)
REAR = (439, 208, -143)
BALL = (715, 0, -120)
TAB = (529, 91, 244)
LINK_PITCH = 335
END = (505.5, 107, TAB[2]-math.sqrt(LINK_PITCH**2-(505.5-TAB[0])**2-(107-TAB[1])**2))
BAR_AXIS = (0, 244, -19)


def _sphere(p, r, axis='z'):
    # Align the pole with the stud. Otherwise STEP can reconstruct a
    # complementary spherical patch where the transverse shaft exits.
    result = cq.Workplane('XY').sphere(r)
    if axis == 'x':
        result = result.rotate((0,0,0),(0,1,0),90)
    return result.translate(p)


def _world(m):
    return m.FRAME_X, m.Q_AXLE[0], m.Q_AXLE[1]-m.HUB_DROP


def with_clevis(m, console):
    """Double-shear front bearing seat, integral with the side console."""
    x, y, z = FRONT
    lugs = [m.box(46, 100, 13, (x, y, -109)).edges('|Z').fillet(9)]
    for side in (-1, 1):
        cy = y+side*38.5
        lugs += [m.cyl(20, 23, (x, cy, z), 'y'),
                 m.box(40, 23, 37, (x, cy, z+18.5))]
    base = m.q_join(lugs).cut(m.cyl(6.3, 110, FRONT, 'y'))
    return console.union(base.translate(_world(m)))


def roll_bar(m):
    """Keep the original journals and centre bend. Drop both ends aft of CVs."""
    x, y, z = END
    def leg(sign):
        return [(m.FRAME_X+sign*(x-22.5-(11 if dy>12 else 0)), y+m.Q_AXLE[0]+dy, height)
                for dy, height in ((12, _world(m)[2]+z+8), (91, m.BAR_Z))]
    path = leg(-1)+m.roll_path()[2:-2]+leg(1)[::-1]
    bar = m.service_sweep(path, m.BAR_R, 39)
    # Forged eye, pin and ball head. The socket belongs to the drop link.
    eye = m.box(15, 48, 33, (x-22.5, y+6, z+4)).edges('|X').fillet(13)
    end = m.q_join([eye, m.cyl(6, 40, (x-20, y, z), 'x'), _sphere(END, 9, 'x'),
                    m.cyl(10, 3, (x-31.5, y, z), 'x'),
                    cq.Workplane('YZ', origin=(x-39, y, z)).polygon(6, 20).extrude(7)])
    return m.q_join([bar, end.translate(_world(m)), end.mirror('YZ').translate(_world(m))])


def _transform(source, destination, linear):
    mat = np.eye(4)
    mat[:3, :3] = linear
    mat[:3, 3] = destination-linear @ source
    return mat


def _align(source, target):
    """Minimal relative rotation between two non-opposing vectors."""
    a, b = source/np.linalg.norm(source), target/np.linalg.norm(target)
    x, y, z = np.cross(a, b)
    cross = np.array([[0., -z, y], [z, 0., -x], [-y, x, 0.]])
    return np.eye(3)+cross+cross @ cross/(1+a @ b)


def _strut(s):
    base = np.array(s.FRONT_BASE, dtype=float)
    axis = np.array(s.FRONT_AXIS, dtype=float)
    axis /= np.linalg.norm(axis)
    top = base+s.FRONT_LENGTH*axis
    return base, axis, top


def datums(s):
    base, axis, top = _strut(s)
    return dict(hub=(770.5, 0., 0.), front=FRONT, rear=REAR, ball=BALL, end=END, tab=TAB, bar_axis=BAR_AXIS,
                top=top.tolist(), base=base.tolist(), spring=(base+s.SPRING_START*axis).tolist())


def pose(s, lift, rack=0.):
    """Solve for specified hub height, fixed upper seat and rigid lower arm.

    The ball-to-seat distance fixes the telescopic strut length. Choose the
    orientation about the kingpin that preserves the tie-rod length.
    Roll bar angle follows the fixed pitch between the two ball studs.
    """
    base, axis, top = _strut(s)
    hub = np.array([770.5, 0., 0.])
    ball, pivot = np.array(BALL), np.array(FRONT)
    span = top-ball
    along = span @ axis
    arm = ball-pivot
    axis_arm = np.subtract(REAR, FRONT)
    x,y,z = axis_arm/np.linalg.norm(axis_arm)
    cross = np.array([[0.,-z,y],[z,0.,-x],[-y,x,0.]])
    angle = -lift/arm[0]
    for _ in range(8):
        ca, sa = math.cos(angle), math.sin(angle)
        rotation = np.eye(3)+sa*cross+(1-ca)*(cross@cross)
        joint = pivot+rotation @ arm
        span_new = top-joint
        slide = math.sqrt(along**2+span_new @ span_new-span @ span)-along
        upright = _align(span+slide*axis, span_new)
        upright = s.steering.turn(upright,span_new,ball,joint,rack)
        error = (joint+upright @ (hub-ball))[2]-lift
        if abs(error) < 1e-10:
            break
        angle += error/arm[0]

    def extend(station):
        foot = base+station*axis
        scale = np.eye(3)+np.outer(axis, axis)*slide/(s.FRONT_LENGTH-station)
        return _transform(foot, joint+upright @ (foot-ball), upright @ scale)

    tab = joint+upright @ (TAB-ball)
    crank = np.subtract(END, BAR_AXIS)
    turn = 0.
    for _ in range(8):
        ca, sa = math.cos(turn), math.sin(turn)
        roll = np.array([[1., 0., 0.], [0., ca, -sa], [0., sa, ca]])
        ray = roll @ crank
        end = BAR_AXIS+ray
        link = tab-end
        error = link @ link-LINK_PITCH**2
        if abs(error) < 1e-9:
            break
        turn += error/(2*(link[2]*ray[1]-link[1]*ray[2]))

    anchor = _transform(ball, joint, upright)
    lower = _transform(pivot, pivot, rotation)
    start,tip=s.steering.INNER,s.steering.END
    inner=start+[rack,0,0]
    tie=_transform(start,inner,_align(tip-start,joint+upright@(tip-ball)-inner))
    extension=np.diag([1+rack/100,1.,1.])
    lip=np.array([265.,*start[1:]])
    return dict(tie=tie, tip=tie, bellows=_transform(lip,lip,extension),
                susp_f_slide=_transform(start,inner,np.eye(3)),upright=anchor, damper=anchor, pinch=anchor, lower=lower, bush=lower, ball=lower,
                mount=_transform(top, top, upright), spring=extend(s.SPRING_START),
                rod=_transform(top, top, upright), roll_bar=_transform(BAR_AXIS, BAR_AXIS, roll),
                link=_transform(END, end, _align(np.subtract(TAB, END), link)))


SHOULDER = 286  # wiper on the strut body, distance along its axis


def _plate(points, z, thickness, radius):
    return (cq.Workplane('XY', origin=(0, 0, z)).polyline(points).close().extrude(thickness)
            .edges('|Z').fillet(radius))


def _fastener(m, length):
    """Flange head at X=0; tips follow the nominal shank length."""
    return m.q_join([m.cyl(6, length, (length/2, 0, 0), 'x'),
                     m.cyl(12, 2.4, (-1.2, 0, 0), 'x'),
                     cq.Workplane('YZ', origin=(-10, 0, 0)).polygon(6, 20.7).extrude(8)])


def _lower(m, s):
    # Stamped steel pressing. Leave the rolled edge proud of the central
    # web. The flange for the three ball-joint studs remains planar.
    outline = [(491,-23),(559,-31),(642,-38),(731,-38),(731,38),
               (646,42),(586,64),(519,99),(473,143),(455,169),(424,169),
               (434,123),(454,90),(493,59),(513,47),(512,26),(491,9)]
    arm = _plate(outline, -151, 16, 8)
    front = [(509,-16),(556,-24),(668,-28),(668,27),(622,40),(585,53),
             (533,58),(522,43),(521,14)]
    back = [(438,154),(459,104),(500,69),(540,68),(477,124),(450,154)]
    for polygon in (front, back):
        arm = arm.cut(_plate(polygon, -153, 11, 4))
        arm = arm.cut(_plate(polygon, -138, 5, 4))
    for x,y,r in ((546,21,19),(589,-1,8),(619,-1,7),(644,-1,6),(486,96,6),
                  (463,125,6),(524,-2,4)):
        arm = arm.cut(m.cyl(r, 24, (x,y,-143)))
    eye = m.cyl(24, 33, FRONT, 'y')
    peg = m.cyl(9.4, 82, (439,198,-143), 'y')
    arm = m.q_join([arm, eye, peg]).cut(m.cyl(20, 40, FRONT, 'y'))
    bush = m.q_join([m.cyl(20, 33, FRONT, 'y'), m.cyl(10, 53, FRONT, 'y')])
    for d in (-1,1):
        arm = arm.cut(m.cyl(23.2, 10, (477, FRONT[1]+d*21.5, -143), "y"))
        bush = bush.union(m.cyl(23, 4, (477, FRONT[1]+d*18.5, -143), 'y'))
    bush = bush.cut(m.cyl(6.85, 60, FRONT, 'y'))
    pivot = _fastener(m,110).rotate((0,0,0),(0,0,1),90).translate((477,-57,-143))

    # Rear console with captured bushing, forked mounting tabs and three
    # holes. The inner screw axis coincides with the outer console pad.
    inner = s._pad(m,(413,214,-122),(52,52,22),10)
    outer = _plate([(448,181),(471,181),(471,207),(462,236),(448,236)],-142,28,6)
    bearing = m.cyl(31,50,REAR,'y').edges('%Circle').fillet(3)
    bracket = m.q_join([bearing,inner,outer,m.cyl(27,56,REAR,'y')])
    for x,y,r in ((417,214,8),(460,195,5.5),(456,221,5.5)):
        bracket = bracket.cut(m.cyl(r,90,(x,y,-140)))
    bracket = bracket.cut(m.cyl(11,80,REAR,'y'))
    for d in (-1,1):
        bracket = bracket.cut(m.cyl(6,80,(439+d*16,208,-143),'y'))

    # The cup is bolted to the pressing; the spherical head on the stud
    # rotates inside this cup when the wheel moves. Three through-studs
    # are part of the ball-joint assembly, rather than empty bores.
    seat = _plate([(674,-6),(706,-35),(727,-35),(727,35),(706,35),(674,6)],-135,6,4)
    joints = [seat,m.cyl(17,18,(715,0,-124)).edges('>Z').chamfer(1.5)]
    for x,y in [(686,0),(717,-26),(717,26)]:
        arm = arm.cut(m.cyl(5.4,25,(x,y,-143)))
        joints.extend([m.cyl(5,32,(x,y,-146)),
                       cq.Workplane('XY', origin=(x,y,-159)).polygon(6,17.4).extrude(8)])
    cup = m.q_join(joints).cut(_sphere(BALL,12.25))
    return dict(lower=arm, bush=bush, pivot=pivot, bracket=bracket, ball=cup)


def _shock(m, s):
    # 55 mm strut, pressed spring pan, offset stabiliser tab and upper
    # bearing. The lower and upper seats bound the deforming coil exactly.
    start, height = s.SPRING_START, s.FRONT_LENGTH
    def turned(points):
        return s.front_drive.turn(points).rotate((0,0,0),(0,-1,0),90)
    body = turned([(0,0),(0,24.5),(3,27.5),(SHOULDER-10,27.5),
                   (SHOULDER-9,29.5),(SHOULDER-2,29.5),(SHOULDER,27.5),(SHOULDER,0)])
    pan = turned([(start-19,25),(start-19,30),(start-9,55),
                  (start-8,64),(start,64),(start,25)])
    body = s._incline(m.q_join([body, pan]))
    # The upper ball stud passes through the rear ear of the strut.
    tab = s._pad(m, (550,90,241), (9,30,27), 7, 'X')
    gusset = _plate([(546,75),(563,60),(589,61),(588,76),(554,92),(546,92)],225,13,3)
    bolt = m.cyl(6, 41, (549,91,244), 'x')
    nut = cq.Workplane('YZ', origin=(554,91,244)).polygon(6,20).extrude(10)
    body = m.q_join([body, tab, gusset, bolt, nut, _sphere(TAB,9,'x')])
    # Fixed-length piston slides into the strut. Only the spring compresses.
    body = body.cut(s._incline(m.cyl(11.2,s.BORE_DEPTH+2,(0,0,SHOULDER-s.BORE_DEPTH/2+1))))
    foot = SHOULDER-s.ROD_INSERT
    rod = m.cyl(11,height-foot,(0,0,(height+foot)/2))
    coil = s._coil(height-start,53,6.7).translate((0,0,start))
    upper = m.q_join([m.cyl(39,24,(0,0,12)),m.cyl(63,8,(0,0,4)),m.cyl(55,8,(0,0,22))])
    for i in range(3):
        r = math.radians(120*i)
        upper = upper.union(m.cyl(5,19,(47*math.cos(r),47*math.sin(r),35)))
    upper = upper.union(cq.Workplane('XY',origin=(0,0,23)).polygon(6,24).extrude(14))
    return dict(damper=body, rod=s._incline(rod), spring=s._incline(coil),
                mount=s._incline(upper.translate((0,0,height))))


def _link(m, s):
    # Both spherical heads stay on their mounting bolts. Open sockets
    # let the rod articulate without stretching, even at full rebound.
    knee=(506,70,-15)
    heel=(510,86,-76)
    link = s._bar(END,heel,6).union(_sphere(heel,6)).union(s._bar(heel,knee,6))
    link = link.union(_sphere(knee,6)).union(s._bar(knee,TAB,6))
    for p, side in [(END,-1),(TAB,1)]:
        x,y,z = p
        socket = m.cyl(14,15,(x-6.85*side,y,z),'x').edges('%Circle').fillet(3)
        link = link.union(socket)
        link = link.cut(_sphere(p,9.4,'x')).cut(cq.Workplane(obj=cq.Solid.makeCone(9.4,14.5,12,(x,y,z),(side,0,0))))
    return link


def _upright(m,s,x,seat,caliper):
    """Estimated 55 mm housing with rear steering arm and front brake ears.

    X increases towards the wheel. Keep the cast web inboard of the brake
    hat and machine the bearing and strut bores after joining the ribs.
    """
    def rib(sections):
        wires = [cq.Workplane('YZ',origin=p).ellipse(ry,rz).val()
                 for p,ry,rz in sections]
        return cq.Workplane(obj=cq.Solid.makeLoft(wires,ruled=True))

    casting = [s.front_drive.turn([(x-81,44),(x-81,57),(x-77,61),
                (x-58,63),(x-40,61),(x-29,61),(x-25,58),(x-25,44)]),
               s._incline(seat)]
    # Broad, relieved arch carrying the split clamp over the CV bell.
    casting.append(rib([((633,18,83),30,25),((669,14,83),32,20),
                        ((712,8,71),39,18),((754,1,52),46,23)]))
    for side in (-1,1):
        casting.append(rib([((639,18+side*23,77),9,18),
                            ((704,7+side*29,63),8,20),
                            ((760,side*38,38),12,21)]))
    # The steering arm points aft, ending in the tapered tie-rod socket.
    eye = (638.4,133,-23)
    casting.extend([rib([((638,128,-23),16,12),((682,112,-19),26,13),
                         ((739,71,-13),32,16),((762,51,-6),22,23)]),
                    m.cyl(18,35,eye).edges('%Circle').fillet(2)])
    taper = cq.Workplane(obj=cq.Solid.makeCone(9,7,39,(638.4,133,-42),(0,0,1)))
    # Lower ball-pin pad with two shoulders flowing into the ring.
    casting.extend([s._pad(m,(715,0,-83),(43,41,33),9,'Z'),
                    rib([((711,0,-82),18,14),((735,0,-72),23,15),
                         ((760,0,-54),32,15)]),
                    m.cyl(8,31,(715,0,-103)), _sphere(BALL,12)])
    holes = [taper,s._incline(m.cyl(27.5,120,(0,0,34))),
             m.cyl(50,200,(x-70,0,0),'x')]
    # Four raised machined lands on the wheel bearing flange.
    for y in (-42,42):
        for z in (-42,42):
            casting.append(m.cyl(11,49,(x-53,y,z),'x').edges('%Circle').fillet(1.5))
            holes.append(m.cyl(5.3,80,(x-53,y,z),'x'))
    # Two distinct interfaces for the removable caliper bracket.
    for sign in (-1,1):
        y,z = -103,sign*64
        casting.extend([m.cyl(14,19,(728,y,z),'x'),
                        rib([((726,y,z),11,11),((736,-81,sign*55),21,13),
                             ((747,-59,sign*43),22,14),((759,-44,sign*36),17,15)])])
        hole = m.cyl(6.3,54,(741,y,z),'x')
        holes.append(hole)
        pad = m.cyl(14,21,(748,y,z),'x')
        neck = s._bar((748,y,z),(748,-111,sign*42),12)
        caliper = caliper.union(pad).union(neck).cut(hole)
    body = casting[0]
    for detail in casting[1:]:
        body = body.union(detail)
    for tool in holes:
        body = body.cut(tool)
    # Pressed taper and ball pin remain on the carrier as the socket swings.
    pin = cq.Workplane(obj=cq.Solid.makeCone(9,7,39,(638.4,133,-42),(0,0,1)))
    pin = pin.union(m.cyl(6,20,(638.4,133,4))).union(_sphere((638.4,133,14),10))
    pin = pin.union(cq.Workplane('XY',origin=(638.4,133,-49)).polygon(6,21).extrude(8.5))
    # Machine the underside of the split sleeve clear of the inclined shaft.
    body=body.cut(m.cyl(60,118,(602,0,0),"x")).cut(m.cyl(57.5,74,(694,0,0),"x"))
    return body.cut(caliper).union(pin),caliper


def shapes(m,s,x):
    parts = {**s._knuckle(m,x), **s._brake(m,True,x), **_lower(m,s), **_shock(m,s)}
    # Front calipers and machined seating lands face the radiator.
    parts['caliper'] = parts['caliper'].mirror('XZ')
    seat = m.cyl(38,68,(0,0,34))
    ear = s._pad(m,(0,38,34),(62,34,37),6,'X')
    seat = (seat.union(ear).cut(m.box(4,60,80,(0,48,34)))
            .cut(m.cyl(6.3,100,(0,42,34),'x')))
    bolt = _fastener(m,80).translate((-31,42,34))
    nut = cq.Workplane('YZ', origin=(31,42,34)).polygon(6,21).extrude(12)
    parts['pinch'] = s._incline(bolt.union(nut))
    parts['carrier'],parts['caliper'] = _upright(m,s,x,seat,parts['caliper'])
    parts['link'] = _link(m,s)
    return parts
