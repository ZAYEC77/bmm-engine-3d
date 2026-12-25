"""Heater branch and optional equipment envelopes, estimated millimetres."""
import cadquery as cq


def heater_paths(m):
    x,y,z=m.egr_coolant_points(1)[-1]
    a,b,c=m.jacket_pipe_points(1)[0]
    return {
        'heater_supply':[(x,y+18,z),(x,264,z),(x,264,272),(x,430,272)],
        'heater_back':[(a,b+18,c),(a,220,c),(38,220,c),(38,346,c),(38,346,272),(38,430,272)]}


def reducer(m,base):
    # Beaded transitions between the illustrated Ø6 jacket and Ø12 heater bores.
    profile=[(6,0),(6,4),(9,11),(10.5,11),(10.5,14),(9,14),
             (9,18),(6,18),(6,12),(3,5),(3,0)]
    return (cq.Workplane('XY').polyline(profile).close().revolve(360,(0,0),(0,1))
            .edges('%Circle').fillet(.4).translate(base))


def matrix_necks(m):
    x=m.egr_coolant_points(1)[-1][0]
    return [[(a,430,272),(a,445,272),(-91,445,z),(-91,487,z)]
            for a,z in ((x,288),(38,235))]


def matrix(m):
    """Estimated two-pass matrix with both formed tails on one side."""
    core=m.box(172,34,156,(0,487,227)).edges('|X').fillet(1.5)
    for x in (-91,91):
        header=m.box(24,42,157,(x,487,227)).edges('|Z').fillet(7)
        core=core.union(header).union(m.box(3,45,157,(x*.895,487,227)))
    rows=range(157,298,10)
    fins=[m.box(160,38,2,(0,487,z)).val() for z in rows]
    core=core.union(cq.Compound.makeCompound(fins))
    necks=matrix_necks(m)
    for pts in necks:
        core=core.union(m.service_sweep(pts,8.5,11))
        x,_,z=pts[0]
        core=core.union(m.cyl(11,5,(x,433,z),'y').edges('%Circle').fillet(.7))
    # The inlet and return share a divided tank. The far tank links them.
    for x,z,h in ((-91,281,42),(-91,203,102),(91,227,150)):
        core=core.cut(m.box(14,32,h,(x,487,z)).edges('|Z').fillet(3))
    for pts in necks:
        core=core.cut(m.service_sweep(pts,6,11))
    channels=[m.box(182,26,3,(0,487,z)).val() for z in rows if z!=257]
    return core.cut(cq.Compound.makeCompound(channels))


def shapes(m):
    d={'cabin_core':matrix(m)}
    d['heater_takeoff']=reducer(m,m.egr_coolant_points(1)[-1])
    d['heater_collar']=reducer(m,m.jacket_pipe_points(1)[0])
    for key,pts in heater_paths(m).items():
        q=m.service_sweep(pts,9,16)
        for pos,offset in ((pts[0],4),(pts[-1],-4)):
            x,y,z=pos
            q=q.union(m.cyl(10.5,5,(x,y+offset,z),'y').edges('%Circle').fillet(.65))
        d[key]=q.cut(m.service_sweep(pts,6,16))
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
