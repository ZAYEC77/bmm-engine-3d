"""1Z electromechanical steering. Local mm, +Y rear. Estimated installation."""
import cadquery as cq
import numpy as np
import math

Y,Z = 133.,-21.
INNER = np.array([336.,Y,Z])
END = np.array([638.4,133.,14.])
# Inverse fit to the nominal 10.2 m turning circle, not a measured rack stop.
LIMIT = 60.6
STEPS = 60
LABELS = {'susp_f_rack':'Кермовий механізм з електропідсилювачем',
          'susp_f_slide':'Зубчаста рейка'}
for side,name in [('l','Л'),('r','П')]:
    for key,title in [('tie','Кермова тяга'),('tip','Наконечник кермової тяги'),
                      ('bellows','Пильник рейки')]:
        LABELS['susp_f'+side+'_'+key]=title+' · '+name
COLORS={key:('#383c42' if 'bellows' in key else '#949ca4' if 'rack' in key else '#747c83') for key in LABELS}


def parts(m,s):
    def tube(x,r,w,z=Z,y=Y):
        return m.cyl(r,w,(x,y,z),'x')
    shell=[tube(0,14,530),tube(162,28,118,34,163),tube(167,30,91,34,163),
           tube(103,23,13,34,163),tube(216,32,22,34,163),
           s._pad(m,(196,154,9),(56,43,54),7,'X'),
           m.cyl(21,75,(221,161,17)),m.cyl(13,30,(221,161,64)),
           m.cyl(8,24,(221,161,89))]
    for sign in (-1,1):
        shell.extend([tube(sign*258,17,14),tube(sign*221,18,27),
                      s._pad(m,(sign*219,150,-37),(33,48,31),6,'Z'),
                      m.cyl(14,28,(sign*219,165,-57))])
    housing=m.q_join(shell).cut(tube(0,10.3,540))
    for sign in (-1,1):
        housing=housing.cut(m.cyl(5,49,(sign*219,165,-54)))
    slide=tube(0,10,672)
    for sign in (-1,1):
        slide=slide.union(cq.Workplane('XY').sphere(13).translate((sign*336,Y,Z)))
    a,b=INNER,END
    d=(b-a)/np.linalg.norm(b-a)
    def segment(start,end,r):
        return s._bar(a+d*start,a+d*end,r)
    length=np.linalg.norm(b-a)
    tie=segment(1,16,13.7).union(segment(14,length-91,7))
    tie=tie.union(segment(length-134,length-97,8.5))
    tie=tie.union(segment(length-104,length-94,12))
    tie=tie.cut(cq.Workplane('XY').sphere(13.2).translate(tuple(a)))
    tip=m.q_join([cq.Workplane('XY').sphere(15).translate(tuple(b)),
                  s._bar(b-91*d,b,10),s._bar(b-91*d,b-66*d,12)])
    tip=tip.cut(cq.Workplane('XY').sphere(10.25).translate(tuple(b)))
    tip=tip.cut(m.cyl(10,19,(638.4,133,-1)))
    outline=[(265,18.4),(272,18.4)]
    for i in range(9):
        outline.extend([(275+10*i,18.4),(279+10*i,19.6),(281+10*i,19.6)])
    outline.extend([(363,18.4),(365,18.4),(365,17.6),(265,17.6)])
    boot=m.front_drive.turn(outline).translate((0,Y,Z))
    out={'susp_f_rack':housing,'susp_f_slide':slide}
    for key,q in [('tie',tie),('tip',tip),('bellows',boot)]:
        out['susp_fl_'+key]=q
        out['susp_fr_'+key]=q.mirror('YZ')
    origin=m.FRAME_X,m.Q_AXLE[0],m.Q_AXLE[1]-m.HUB_DROP
    return {k:q.translate(origin) for k,q in out.items()}


def turn(upright,axis,ball,joint,rack):
    """Intersect the steering arm circle with the fixed tie-rod sphere."""
    p=INNER+[rack,0,0]
    length2=(END-INNER)@(END-INNER)
    u=axis/np.linalg.norm(axis)
    v=upright@(END-ball)
    parallel=u*(u@v)
    a=v-parallel
    b=np.cross(u,a)
    delta=joint+parallel-p
    c=(length2-delta@delta-a@a)/2
    x,y=delta@a,delta@b
    angle=math.atan2(y,x)+math.acos(c/math.hypot(x,y))
    i,j,k=u
    K=np.array([[0,-k,j],[k,0,-i],[-j,i,0]])
    return (np.eye(3)+math.sin(angle)*K+(1-math.cos(angle))*K@K)@upright
