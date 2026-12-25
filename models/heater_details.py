"""Heater branch and optional equipment envelopes, estimated millimetres."""
import cadquery as cq


def branch(m,x,y,z,radius):
    # Hose-side spigot on a split saddle. The bore terminates at the hose skin.
    q=m.oil_ring(2*radius+5,2*radius,22,(x,y,z),'y')
    q=q.union(m.cyl(9,19,(x+radius+7,y,z),'x'))
    q=q.cut(m.cyl(radius,30,(x,y,z),'y'))
    return q.cut(m.cyl(6,23,(x+radius+7,y,z),'x'))


def shapes(m):
    d={}
    core=m.box(206,42,157,(0,487,227)).edges('|Y').fillet(7)
    for i in range(15):
        core=core.union(m.box(175,45,3,(0,487,157+10*i)))
    for x in (-38,38):
        core=core.union(m.cyl(11,36,(x,448,272),'y'))
    d['cabin_core']=core
    d['heater_takeoff']=branch(m,244,-282,292,14)
    collar=m.oil_ring(27,22,21,(-20,-106,222),'x')
    collar=collar.union(m.cyl(9,23,(-20,-125,222),'y')).cut(m.cyl(11,30,(-20,-106,222),'x'))
    d['heater_collar']=collar.cut(m.cyl(6,25,(-20,-125,222),'y'))
    paths={
        'heater_supply':[(274.5,-282,292),(425,-282,292),(425,200,292),
                         (279,200,292),(279,367,292),(38,367,272),(38,430,272)],
        'heater_back':[(-20,-136.5,222),(-20,-255,222),(395,-255,222),
                       (395,-255,263),(395,164,263),(300,164,263),(300,342,263),
                       (-38,342,272),(-38,430,272)]}
    for key,pts in paths.items():
        d[key]=m.service_sweep(pts,9,18).cut(m.service_sweep(pts,6,18))
    # Separate optional models for inspection, never attached to a manual box.
    atf=m.box(99,72,54,(616,119,75)).edges('|Z').fillet(12)
    for i in range(9):
        atf=atf.union(m.box(104,77,2,(616,119,51+i*6)).edges('|Z').fillet(14))
    for x in (590,642):
        atf=atf.union(m.cyl(10,28,(x,119,114))).cut(m.cyl(7,39,(x,119,110)))
    d['atf_exchanger']=atf
    unit=m.box(114,83,104,(-531,-263,19)).edges('|Y').fillet(14)
    unit=unit.union(m.cyl(43,64,(-531,-263,89)))
    for i,x in enumerate((-552,-518)):
        unit=unit.union(m.cyl(9,27,(x,-210,52),'y'))
        pts=[(x,-196.5,52),(x,-147-26*i,52),(-401+34*i,-147-26*i,52),
             (-401+34*i,415-24*i,52),(-137,415-24*i,171)]
        d[('aux_supply','aux_return')[i]]=m.service_sweep(pts,7,13)
    d['aux_heater']=unit
    return d


def poses(m,deg):
    for k in ('heater_takeoff','heater_collar','heater_supply','heater_back',
              'cabin_core','atf_exchanger','aux_heater','aux_supply','aux_return'):
        yield k,k,(0,0,0)
