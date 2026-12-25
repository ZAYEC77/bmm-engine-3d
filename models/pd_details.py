"""BMM unit injectors and tandem service parts, in the crank frame (mm).

Workshop references bmm_pd_service, bmm_pd_seals and bmm_tandem_service
in specs/bmm-parts.json establish the service breakdown. Dimensions and
hardware positions are estimated. Internal pump elements indicate the
working volumes only, with no assumed supplier-specific pumping cycle.
"""
import math
import cadquery as cq


# y, height above deck, nominal thread radius, distance from gasket plane
PUMP_FIXINGS = {
    'tandem_upper_outer': (-49, 75, 4, 6),
    'tandem_upper_inner': (41, 68, 4, 55),
    'tandem_lower': (-27, 54, 3, 42),
    'tandem_lower_right': (18, 46, 3, 42),
}
SEALS = {'pd_upper_ring': 33, 'pd_middle_ring': 27, 'pd_lower_ring': 21}


def socket_screw(m, r, length):
    """Socket head on Z=0 with shank towards negative Z."""
    shank=m.cyl(r,length,(0,0,-length/2)).edges('<Z').chamfer(.4)
    cap=m.cyl(r+2.4,6,(0,0,3)).edges('>Z').chamfer(.55)
    key=cq.Workplane('XY').polygon(6,1.7*r).extrude(5).translate((0,0,2))
    return shank.union(cap).cut(key)


def spring(m):
    """Static installed return spring, with flat end seats and sliding guide."""
    radius,wire,pitch=7.35,1.1,4.9
    path=cq.Wire.makeHelix(pitch,5*pitch,radius,center=(0,0,83.3))
    plane=cq.Plane(origin=(radius,0,83.3),xDir=(1,0,0),
                   normal=(0,2*math.pi*radius,pitch))
    q=cq.Workplane(plane).circle(wire).sweep(path,isFrenet=True)
    for z in (82.55,108.55):
        q=q.union(m.oil_ring(17.8,11.2,1.1,(0,0,z)))
    return q


def control_valve(m):
    # The cast lug window continues up past the body into the open chamber.
    q=m.cyl(6,24,(0,10,62)).edges('>Z').fillet(1)
    q=q.union(m.box(11,9,8,(0,12,48)).edges('|Z').fillet(1))
    q=q.union(m.cyl(6.5,2,(0,10,55)))
    return q.cut(m.cyl(9.05,34,(0,0,60)))


def injector_clamp(m):
    # Fork sits on the 76 mm shoulder and clears the upper guide.
    profile=[(-5,-6),(9,-6),(29,2),(30,13),(16,15),(-5,7)]
    q=(cq.Workplane('XY').polyline(profile).close().extrude(4)
       .edges('|Z').fillet(2).translate((0,0,76)))
    q=q.cut(m.cyl(8.15,6,(0,0,78)))
    return q.cut(m.cyl(3.6,6,(24,8,78)))


def rocker_pedestal(m):
    # Stationary bridge seats on the existing cam cap at the +Y web.
    q=m.cyl(7,10,(0,16,125),'x').edges('%Circle').fillet(.6)
    leg=m.box(10,3.4,25,(0,19.25,112.5)).edges('|Z').fillet(.75)
    q=q.union(leg).union(m.box(10,12,14,(0,23,119)).edges('|Z').fillet(1.8))
    q=q.cut(m.cyl(4.05,12,(0,16,125),'x'))
    q=q.cut(m.cyl(5.1,8,(0,25,130)))
    return q.cut(m.cyl(2.7,18,(0,25,119)))


def loom(m):
    # Keep right of the head studs. Drop each boot into its own lug pocket.
    q=m.cyl(2.55,291,(8.5,45,117),'x')
    for x in m.XS:
        q=q.union(m.cyl(2,36,(x,45,99.5)))
        boot=m.box(9,4.5,10,(x,46.25,79)).edges('|Z').fillet(1)
        q=q.union(boot).union(m.box(10,5,2,(x,46.25,81)).edges('|Z').fillet(.7))
    # Keyed connector at the gearbox end within the cover.
    q=q.union(m.cyl(5,14,(153,45,117),'x'))
    return q.union(m.box(7,11,11,(161,45,117)).edges('|X').fillet(2))


def tandem(m):
    x=m.tandem_mount_x()
    z=m.HEAD_Z
    # Pressed bridge inset into the existing full-width mounting flange.
    seal=m.box(1,120,28,(x+.5,0,z+70)).edges('|X').fillet(5)
    seal=seal.cut(m.cyl(17.3,3,(x,0,m.CAM_Z),'x'))
    result={}
    for key,(y,dz,r,depth) in PUMP_FIXINGS.items():
        seal=seal.cut(m.cyl(r+.2,3,(x,y,z+dz),'x'))
        screw=socket_screw(m,r,depth+6).rotate((0,0,0),(0,1,0),90)
        result[key]=screw.translate((x+depth,y,z+dz))
    result['tandem_gasket']=seal
    # Functional envelopes in the cast pockets. No inferred gears or vanes.
    result['tandem_vacuum_stage']=m.oil_ring(33.6,16,18,(x+20,0,m.CAM_Z),'x')
    result['tandem_fuel_stage']=m.cyl(7.5,12,(x+19,0,m.CAM_Z-28),'x').edges('%Circle').chamfer(.8)
    seat=(x+m.AM['tandem_length']-13,25,m.CAM_Z-20)
    check=m.oil_ring(8.4,4.8,10,seat,'x')
    check=check.union(m.cyl(2.6,3,seat,'x').edges('<X').fillet(.9))
    result['tandem_check']=check
    return result


def shapes(m):
    q=m.cyl(6,8,(0,0,14)).edges('>Z').chamfer(.6)
    q=q.union(m.cyl(4,10,(0,0,5)).edges('<Z').chamfer(.7))
    q=q.cut(m.cyl(1.5,18,(0,0,10))).cut(m.cyl(.55,4,(0,0,0)))
    needle=m.cyl(1.45,16.9,(0,0,9.55)).edges('<Z').chamfer(.9)
    clip=m.oil_ring(10.6,8,1,(0,0,6.5)).cut(m.box(4,1.3,2,(5,0,6.5)))
    ring=m.oil_ring(19,16,2.4,(0,0,0)).edges('%Circle').fillet(.65)
    result={
        'pd_nozzle':q, 'pd_needle':needle, 'pd_circlip':clip,
        'pd_heat_seal':m.oil_ring(14,8,3,(0,0,8.5)).edges('%Circle').chamfer(.2),
        'pd_solenoid':control_valve(m), 'pd_return_spring':spring(m),
        'pd_clamp':injector_clamp(m), 'pd_clamp_bolt':socket_screw(m,3.5,12),
        'pd_pedestal':rocker_pedestal(m), 'pd_shaft_bolt':socket_screw(m,2.5,14),
        'pd_harness':loom(m),
        'pd_rail_plug':m.cyl(4.5,2,(191,m.RAIL_Y,m.RAIL_Z),'x').edges('>X').chamfer(.45),
        **{k:ring for k in SEALS},
        **tandem(m),
    }
    return result


def poses(m,deg=0):
    # Moving adjuster and plunger pin use the existing rocker and plunger transforms.
    for i,x in enumerate(m.XS,1):
        y,z=m.VM['injector_y'],m.HEAD_Z
        for k in ('pd_nozzle','pd_needle','pd_circlip','pd_heat_seal',
                  'pd_solenoid','pd_return_spring','pd_clamp'):
            yield k,f'{k}_{i}',(x,y,z)
        for k,h in SEALS.items():
            yield k,f'{k}_{i}',(x,y,z+h)
        yield 'pd_clamp_bolt',f'pd_clamp_bolt_{i}',(x+24,y+8,z+80)
    for i,x in enumerate(m.MAIN_XS,1):
        yield 'pd_pedestal',f'pd_pedestal_{i}',(x,0,m.HEAD_Z)
        yield 'pd_shaft_bolt',f'pd_shaft_bolt_{i}',(x,25,m.HEAD_Z+126)
    yield 'pd_harness','pd_harness',(0,0,m.HEAD_Z)
    for k in ('pd_rail_plug',*PUMP_FIXINGS,'tandem_gasket',
              'tandem_vacuum_stage','tandem_fuel_stage','tandem_check'):
        yield k,k,(0,0,0)
