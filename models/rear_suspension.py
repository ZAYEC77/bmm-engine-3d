"""Octavia 1Z5 4x4 four-link rear axle, coordinates in mm.

The local half axle has X outboard, Y aft, and origin at the centre of
the axle. Wheel and CV stations are inherited from the drivetrain. Pivot
stations are reconstruction estimates, not factory measurements. See
docs/chassis.md and workshop views 495, 544, 557, 578.
"""
import math

import cadquery as cq
import numpy as np


# Inner and outer eye centres, on the same side of the vehicle.
ARMS = {
    'upper': ((332,-42,87), (690,-22,104)),
    'toe': ((321,-134,-18), (682,-117,-18)),
    'lower': ((346,112,-92), (678,84,-94)),
}
EYE = (609,-416,-41)
BLADE_BOLTS = ((640,-103,-68), (640,-103,-105))
DAMPER = (626,94,25)
DIRECTION = np.array([-36.,21.,342.])
LENGTH = np.linalg.norm(DIRECTION)
PAN = (516,117,-93)
PAD = (516,117,186)
# The helix starts and ends on +X. Follow the actual contact on the pan.
WIRE = 6.5
RADIUS = 54
HUB = (757,0,0)

EXTRA = {
    'trailing_bracket': ('Кронштейн поздовжнього важеля', '#80878b'),
    'trailing_pin': ('Болт переднього сайлентблока', '#9da3a6'),
    'trailing_bolt_1': ('Верхній болт поздовжнього важеля', '#9da3a6'),
    'trailing_bolt_2': ('Нижній болт поздовжнього важеля', '#9da3a6'),
    'damper_bolt': ('Нижній болт амортизатора', '#a6acb0'),
}
for _key, _title in (('upper','верхнього важеля'), ('toe','тяги сходження'),
                     ('lower','нижнього важеля')):
    for _end, _text in (('inner','Внутрішній'), ('outer','Зовнішній')):
        EXTRA[f'{_key}_{_end}_pin'] = (f'{_text} болт {_title}', '#a6acb0')


def datums(s):
    return dict(**ARMS, trailing=(EYE,BLADE_BOLTS[0]), hub=HUB,
                damper=(DAMPER,tuple(DAMPER+DIRECTION)), spring=(PAN,PAD))


def _cross(v):
    x,y,z = v
    return np.array([[0.,-z,y], [z,0.,-x], [-y,x,0.]])


def _align(u, v):
    """Shortest rotation from u to v for the small working angles."""
    a,b = u/np.linalg.norm(u), v/np.linalg.norm(v)
    k = _cross(np.cross(a,b))
    return np.eye(3)+k+k@k/(1+a@b)


def _matrix(r, origin, end):
    mat = np.eye(4)
    mat[:3,:3] = r
    mat[:3,3] = end-r@origin
    return mat


def _upright(lift):
    """Close the three transverse lengths and the trailing eye in Y,Z.

    The trailing blade bolts to the carrier. As a result it must share its
    pose, even during wheel spin. A small transverse deflection is allowed
    in the front rubber bushing. Unknowns are lateral and fore-aft motion
    and three incremental rotations about the wheel centre.
    """
    anchors, ends = np.array(list(ARMS.values()),float).transpose(1,0,2)
    lengths = np.linalg.norm(ends-anchors,axis=1)
    hub = np.array(HUB,float)
    moved = hub + [0.,0.,lift]
    rot = np.eye(3)
    for _ in range(8):
        v = (ends-hub)@rot.T
        w = rot@(EYE-hub)
        link = moved+v-anchors
        n = np.linalg.norm(link,axis=1)
        residual = np.r_[n-lengths,(moved+w-EYE)[1:]]
        if np.max(np.abs(residual)) < 1e-10:
            return _matrix(rot,hub,moved)
        unit = link/n[:,None]
        jac = np.vstack([np.c_[unit[:,:2],np.cross(v,unit)],
                         np.c_[np.eye(3)[:,:2],-_cross(w)][1:]])
        step = np.linalg.solve(jac,-residual)
        moved[:2] += step[:2]
        k = _cross(step[2:]/2)
        rot = np.linalg.solve(np.eye(3)-k,np.eye(3)+k)@rot
    raise ValueError('Rear linkage failed to close')


def pose(s, lift):
    upright = _upright(lift)
    def moved(p):
        return upright[:3,:3]@p+upright[:3,3]

    matrices = dict(upright=upright, trailing=upright, trailing_bolt_1=upright,
                    trailing_bolt_2=upright, damper_bolt=upright)
    for key,(a,b) in ARMS.items():
        u,v = np.subtract(b,a), moved(b)-a
        r = _align(u,v)
        # Split twist between the rubber bushings at the two ends, to
        # retain the clevis orientation without changing the eye spacing.
        axis = v/np.linalg.norm(v)
        normal = np.array([0.,1.,0.])
        y0 = normal-axis*axis[1]
        y1 = upright[:3,1]-axis*(axis@upright[:3,1])
        mid = _align(y0,y0+y1)
        yy = r[:,1]-axis*(axis@r[:,1])
        matrices[key] = _matrix(mid@_align(yy,y0)@r,a,a)
        matrices[key+'_outer_pin'] = upright

    # Shock body pivots on the lower bolt. The rod telescopes from the
    # fixed upper support. The two sections meet at the wiper.
    top = DAMPER+DIRECTION
    d = moved(DAMPER)
    r = _align(DIRECTION,top-d)
    matrices['damper'] = _matrix(r,DAMPER,d)
    matrices['rod'] = _matrix(r,top,top)
    lower = matrices['lower']
    point = np.add(PAN,[RADIUS,0,0])
    stop = np.add(PAD,[RADIUS,0,0])
    offset = lower[:3,:3]@point+lower[:3,3]-point
    # Interpolate end displacements along the spring without narrowing
    # the wire package. A small seating gap allows the pan to tilt.
    r = np.eye(3)
    r[:,2] -= offset/(stop[2]-point[2])
    matrices['spring'] = _matrix(r,stop,stop)
    return matrices


def _bolt(m, p, axis, r, start, length, grip=None):
    """Simplified flanged bolt and, where visible, lock nut on the joint."""
    def head(a,h):
        return cq.Workplane('YZ',origin=(a,0,0)).polygon(6,r*3.42).extrude(h)
    parts = [head(start-7,7),m.cyl(r*2,2,(start-1,0,0),'x'),
             m.cyl(r,length,(start+length/2,0,0),'x')]
    if grip:
        parts.extend([head(start+grip+2,8),m.cyl(r*2,2,(start+grip+1,0,0),'x')])
    q=m.q_join(parts)
    if axis=='y':
        q=q.rotate((0,0,0),(0,0,1),90)
    return q.translate(p)


def _holes(*tools):
    return cq.Compound.makeCompound([q.val() for q in tools])


def _fork(m,s,p):
    """Twin vertical lugs on the rear carrier, open towards the arm."""
    x,y,z=p
    pieces=[]
    for side in (-1,1):
        c=(x,y+side*22,z)
        pieces.extend([m.cyl(16,8,c,'y'),
                       s._pad(m,(x+21,c[1],z),(43,8,32),5,'Y')])
    pieces.append(s._pad(m,(x+40,y,z),(16,48,32),5,'X'))
    return m.q_join(pieces)


def _lateral(m,s,k):
    a,b = ARMS[k]
    pieces = [m.cyl(19,30,a,'y')]
    if k=='lower':
        # 1K0 505 311 type pressed spring arm. An open channel grows
        # into a deep round spring pocket and a fork over the outer bush.
        outline = [(346,102),(390,93),(481,51),(524,46),(607,61),(645,60),
                   (645,108),(606,125),(566,172),(518,189),(472,176),
                   (391,136),(346,125)]
        def sheet(points,z,h,r):
            return cq.Workplane('XY',origin=(0,0,z)).polyline(points).close().extrude(h).edges('|Z').fillet(r)
        bowl = sheet(outline,-113,54,9)
        bowl = bowl.union(m.cyl(73,54,(516,117,-86)))
        bowl = bowl.cut(m.cyl(65,50,(516,117,-68)))
        bowl = bowl.cut(m.cyl(24,70,(516,117,-87)))
        bowl = bowl.cut(sheet([(357,105),(432,78),(442,131),(357,122)],-108,59,5))
        bowl = bowl.cut(sheet([(587,75),(637,66),(637,104),(590,121)],-108,59,5))
        pieces.append(bowl)
        for y in (62,106):
            pieces.extend([m.cyl(18,8,(678,y,-94),'y'),
                           s._pad(m,(659,y,-94),(42,8,36),4,'Y')])
        pieces.append(s._pad(m,(638,84,-94),(12,50,36),4,'X'))
    else:
        pieces.append(m.cyl(19,30,b,'y'))
        if k=='upper':
            # Offset pressed link arches above the rear halfshaft.
            stations = [a,(417,-38,107),(512,-28,112),(616,-22,98),b]
            width,height = 28,28
        else:
            stations = [a,b]
            width,height = 19,23
        for u,v in zip(stations,stations[1:]):
            span = np.subtract(v,u)
            length = np.linalg.norm(span)
            q = s._pad(m,(length/2,0,0),(length+1,width,height),4,'X')
            q = q.cut(s._pad(m,(length/2,0,height*.35),(length+5,width-9,height),3,'X'))
            axis = cq.Vector(1,0,0)
            vector = cq.Vector(*span)
            q = q.rotate((0,0,0),axis.cross(vector).toTuple(),math.degrees(axis.getAngle(vector)))
            pieces.append(q.translate(u))
    return m.q_join(pieces).cut(_holes(m.cyl(7.6,90,a,'y'),
                                        m.cyl(8.6,90,b,'y')))


def _trailing(m,s):
    x,y,z=EYE
    # Flat blade and reinforced front bushing roll. Its two rear screws
    # clamp the blade to the wheel carrier, as shown in workshop view 557.
    outline = [(-416,-60),(-312,-96),(-210,-116),(-83,-124),(-83,-49),
               (-156,-49),(-311,-55),(-416,-20)]
    def sheet(p,x,t):
        return cq.Workplane('YZ',origin=(x,0,0)).polyline(p).close().extrude(t).edges('|X').fillet(6)
    blade = sheet(outline,618,22)
    recess = [(-385,-55),(-310,-84),(-221,-102),(-140,-110),(-140,-50),(-175,-49),(-310,-61)]
    blade = blade.cut(sheet(recess,613,21))
    blade = blade.union(m.cyl(32,64,EYE,'x')).cut(m.cyl(7,100,EYE,'x'))
    blade=blade.cut(m.cyl(5.25,100,(635,-175,-65),'x'))
    parts = []
    holes = [m.cyl(7,110,EYE,'x')]
    for f in (-1,1):
        px=x+f*39
        parts += [m.cyl(20,6,(px,y,z),'x'),
                  s._pad(m,(px,y,z+21),(6,44,46),6,'X')]
        for v in (-1,1):
            holes.append(m.cyl(5.5,24,(px,y+v*52,z+46)))
    parts.append(s._pad(m,(x,y,z+45),(104,130,8),15))
    bracket=m.q_join(parts).cut(_holes(*holes))
    result={'trailing_bracket':bracket,'trailing_pin':_bolt(m,EYE,'x',6,-42,91)}
    for i,p in enumerate(BLADE_BOLTS,1):
        blade=blade.cut(m.cyl(7,65,p,'x'))
        result[f'trailing_bolt_{i}']=_bolt(m,p,'x',6,-22,40)
    return dict(trailing=blade,**result)


def _shock(m,s):
    axis = cq.Vector(0,0,1)
    unit = cq.Vector(*DIRECTION)
    def locate(q):
        return q.rotate((0,0,0),axis.cross(unit).toTuple(),math.degrees(axis.getAngle(unit))).translate(DAMPER)
    shoulder=201
    body = m.q_join([m.cyl(23,185,(0,0,108.5)),m.cyl(25,7,(0,0,195)),
                     m.cyl(16,20,(0,0,16))])
    shell = locate(body).union(m.cyl(21,40,DAMPER,'x'))
    shell = shell.cut(m.cyl(9,55,DAMPER,'x'))
    mount = m.cyl(31,29,(0,0,LENGTH+15)).edges('%Circle').fillet(3)
    flange = s._pad(m,(0,0,LENGTH+15),(44,128,11),13)
    upper = mount.union(flange).union(cq.Workplane('XY',origin=(0,0,LENGTH+26)).polygon(6,24).extrude(15))
    for sign in (-1,1):
        upper=upper.cut(m.cyl(6,41,(0,sign*50,LENGTH+15)))
    # The piston enters a blind bore. Its narrow upper stud pivots in
    # the compliant mount, fixed in the sprung frame.
    shell = shell.cut(locate(m.cyl(11.2,s.BORE_DEPTH+2,(0,0,shoulder-s.BORE_DEPTH/2+1))))
    foot = shoulder-s.ROD_INSERT
    rod = m.cyl(11,LENGTH-3-foot,(0,0,(LENGTH-3+foot)/2))
    rod = rod.union(m.cyl(7,22,(0,0,LENGTH+7)))
    upper = upper.cut(m.cyl(7.75,24,(0,0,LENGTH+10)))
    # The end wire nearly seats on both pads. Include the compression
    # sleeve under the lower screw, clear of the moving shock body.
    spring=s._coil(PAD[2]-PAN[2]-.25,RADIUS,WIRE).translate(np.add(PAN,[0.,0.,.25]).tolist())
    bolt=_bolt(m,DAMPER,'x',7,-28,85).union(m.cyl(10,7,(601.5,94,25),'x'))
    seat=m.cyl(62,14,(516,117,193)).edges('>Z').fillet(5)
    return dict(damper=shell,rod=locate(rod),mount=locate(upper),
                damper_bolt=bolt,spring=spring,seat=seat)


def corner(m,s,x):
    parts = {**s._knuckle(m,x), **s._brake(m,False,x), **_shock(m,s), **_trailing(m,s)}
    boss = [parts['carrier']]
    drill = [m.cyl(50,143,(x-73,0,0),'x')]
    for key,(a,b) in ARMS.items():
        parts[key] = _lateral(m,s,key)
        parts[key+'_inner_pin'] = _bolt(m,a,'y',6,-26,65,52)
        r = 6 if key=='lower' else 7
        # Allow the outside of the lower stamped fork to roll relative to
        # the bolt clamping the inner metal sleeve on the upright.
        grip = 56 if key=='lower' else 52
        parts[key+'_outer_pin'] = _bolt(m,b,'y',r,-grip/2,grip+15,grip)
        if key=='lower':
            boss.append(m.cyl(21,30,b,'y'))
            boss.append(s._bar((679,84,-94),(729,82,-95),15))
        else:
            boss.append(_fork(m,s,b))
        drill.append(m.cyl(r+.6,85,b,'y'))
    # Upright web around the boot, with an independent lower damper eye.
    boss.extend([s._bar((732,-22,104),(744,-9,47),16),
                 s._bar((722,-117,-18),(743,-44,-9),18),
                 s._bar((728,82,-95),(741,32,-44),15),
                 s._pad(m,(653,-102,-89),(26,42,86),7,'X'),
                 s._bar((654,-97,-88),(714,-85,-79),16),
                 s._bar((714,-85,-79),(742,-44,-19),17),
                 m.cyl(20,51,(674,94,25),'x'),
                 s._bar((697,94,25),(711,68,11),17),
                 s._bar((711,68,11),(735,43,4),15)])
    drill.extend([m.cyl(7.8,68,(669,94,25),'x'),
                  *[m.cyl(6.5,132,p,'x') for p in BLADE_BOLTS]])
    # Face the caliper seat after the damper web joins the casting.
    parts['carrier'] = m.q_join(boss).cut(_holes(*drill)).cut(parts['caliper'])
    return parts


def frame(m,s):
    """Curved carrier rails, differential bosses and three clevises per side."""
    beams = [s._pad(m,(0,-159,155),(599,58,51),10,'X'),
             s._pad(m,(0,138,151),(600,50,46),10,'X')]
    holes = []
    for sign in (-1,1):
        # The centre crossmembers neck into swept end horns, each ending
        # in a vertical rubber mounting station for the body.
        rail = [(222,-191),(382,-209),(385,-157),(332,-85),
                (339,91),(406,189),(370,223),(286,155),
                (220,160),(224,114),(274,79),(273,-88),(216,-134)]
        side = cq.Workplane('XY',origin=(0,0,116)).polyline(rail).close().extrude(50)
        side = side.edges('|Z').fillet(10).edges('>Z').fillet(9)
        beams.append(side if sign==1 else side.mirror('YZ'))
        for x,y in ((379,-188),(391,201)):
            p=(sign*x,y,145)
            beams.extend([m.cyl(35,72,p),m.cyl(28,84,p)])
            holes.append(m.cyl(13,95,p))
        # Set each gusset behind its fork to leave room for bush rotation.
        for (xx,yy,zz),_ in ARMS.values():
            x=sign*xx
            for f in (-1,1):
                y=yy+f*22
                beams.extend([m.cyl(17,8,(x,y,zz),'y'),
                              s._pad(m,(x-sign*4,y,(zz+138)/2),(42,8,142-zz),6,'Y')])
            beams.append(s._pad(m,(x-sign*29,yy,(zz+152)/2-6),(14,50,164-zz),6,'X'))
            holes.append(m.cyl(6.6,72,(x,yy,zz),'y'))
        # The rear anti-roll bar clamps on the back of the front pick-up.
        beams.extend([s._pad(m,(sign*295,-122,-108),(32,32,76),4,'Y'),
                      s._pad(m,(sign*291,-124,-43),(16,36,116),6,'X')])
        for level in (-140,-100):
            holes.append(m.cyl(4.1,24,(sign*295,-116,level),'y'))
    for dx,dy in ((-111,-155),(142,100),(-119,100)):
        x=m.Q_PROP_X-m.FRAME_X+dx
        z=m.HUB_DROP+48
        beams.extend([m.cyl(23,156-z,(x,dy,(156+z)/2)),
                      s._pad(m,(x,dy+(-12 if dy<0 else 29),151),(41,66,42),8,'Y')])
        holes.append(m.cyl(7,115,(x,dy,z+45)))
    q=m.q_join(beams).cut(_holes(*holes))
    return q.translate((m.FRAME_X,*s.awd.rear_axis(m)))
