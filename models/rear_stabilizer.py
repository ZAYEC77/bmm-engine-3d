"""Anti-roll bar on the 1X1 rear carrier. Local axes match rear_suspension."""
import math

import cadquery as cq
import numpy as np

if __package__:
    from . import rear_suspension as rear
else:
    import rear_suspension as rear

EXTRA = {
    'bar_clamp': ('Скоба втулки заднього стабілізатора з болтами', '#949ea6'),
    'bar_bush': ('Втулка заднього стабілізатора', '#30363c'),
    'link': ('Стійка заднього стабілізатора', '#818891'),
}
# 1K0 511 409 BE variant, 20.7 x 2.8 tube and 95.5 mm coupling rod.
# Pick-up coordinates and bends are estimated from workshop plate S42-0233.
RADIUS = 20.7/2
PITCH = 95.5
AXIS = np.array([0.,-85.,-120.])
TOP = np.array([610.,-175.,-65.])
TIP = TOP-[0,0,PITCH]


def _sphere(p,r):
    return cq.Workplane('XY').sphere(r).rotate((0,0,0),(0,1,0),90).translate(tuple(p))


def _hex(x,y,z,diameter,length):
    return cq.Workplane('YZ',origin=(x,y,z)).polygon(6,diameter).extrude(length)


def stud(m):
    """Ball stud clamps to the trailing blade, independent of the link eye."""
    x,y,z = TOP
    return m.q_join([_sphere(TOP,9),m.cyl(5,39,(x+22,y,z),'x'),
                     m.cyl(9,6,(631,y,z),'x'),_hex(640,y,z,18,9)])


def _link(m,s):
    x,y,z = TIP
    body = m.q_join([m.cyl(14,23,tuple(TOP),'x').edges('%Circle').fillet(3),
                     s._bar(tuple(TOP),tuple(TIP),7),
                     m.cyl(15,23,(x,y,z),'x').edges('%Circle').fillet(2)])
    # Open the socket on the stud side for the full articulation cone.
    body = body.cut(_sphere(TOP,9.25)).cut(m.cyl(7,20,(x+10,y,TOP[2]),'x'))
    return body.cut(m.cyl(5.55,31,(x,y,z),'x'))


def _bearing(m,s):
    centre = (295,*AXIS[1:])
    # D-shaped rubber bush retained by a strapped saddle on the rear face
    # of the subframe. The two M8 screws run forward into the machined pad.
    def arch(r,width):
        return m.cyl(r,width,centre,'x').union(m.box(width,21,2*r,(295,-95.5,-120)))
    bush = arch(13.4,29).cut(m.cyl(RADIUS+.15,35,centre,'x'))
    saddle = arch(17,24).cut(arch(13.4,34))
    for z in (-140,-100):
        foot = s._pad(m,(295,-103,z),(27,6,11),3,'Y')
        head = cq.Workplane('XZ',origin=(295,-93,z)).polygon(6,15).extrude(7)
        pin = m.cyl(4,28,(295,-114,z),'y')
        saddle = m.q_join([saddle,foot,head,pin])
    return bush,saddle


def shapes(m,s):
    bush,clamp = _bearing(m,s)
    # The journal span passes below the rear final drive. End eyes are
    # flattened and bolted to the coupling rods in single shear.
    half = [(0,-85,-120),(495,-85,-120),(589,-102,-125),(589,-160,-157)]
    path = [(-x,y,z) for x,y,z in half[:0:-1]]+half[1:]
    tube = m.service_sweep(path,RADIUS,32).cut(m.service_sweep(path,RADIUS-2.8,32))
    _,y,z = TIP
    pad = s._pad(m,(589,y+8,z+1),(14,47,31),10,'X')
    eye = m.q_join([pad,m.cyl(5,55,(609.5,y,z),'x'),_hex(574,y,z,19,8),
                    _hex(624,y,z,18,10)])
    bar = m.q_join([tube,eye,eye.mirror('YZ')])
    bar = bar.translate((m.FRAME_X,*s.awd.rear_axis(m)))
    return bar,dict(link=_link(m,s),bar_clamp=clamp,bar_bush=bush)


def pose(upright):
    """Close the fixed-length link against the moving trailing blade."""
    top = upright[:3,:3]@TOP+upright[:3,3]
    ray = TIP-AXIS
    angle = 0.
    for _ in range(10):
        c,t = math.cos(angle),math.sin(angle)
        rotation = np.array([[1.,0.,0.],[0.,c,-t],[0.,t,c]])
        rotated = rotation@ray
        bottom = AXIS+rotated
        d = top-bottom
        error = d@d-PITCH**2
        if abs(error)<1e-8:
            break
        angle += error/(2*(d[2]*rotated[1]-d[1]*rotated[2]))
    else:
        raise ValueError('Rear drop link cannot reach the trailing blade')
    return dict(susp_rear_bar=rear._matrix(rotation,AXIS,AXIS),
                link=rear._matrix(rear._align(TOP-TIP,d),TIP,bottom))
