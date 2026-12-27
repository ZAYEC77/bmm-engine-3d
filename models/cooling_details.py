"""BMM cooling pack. Casting, blade profiles and placement are estimates (mm)."""
import cadquery as cq

# Smaller V35 on vehicle right (-X), larger V7 with J293 on the left.
FANS = (('fan_right', -123, 132, 95, 7), ('fan_main', 99, 88, 112, 9))


def fan(m, radius, count):
    """Swept vanes between a dished hub and an outer stiffening ring."""
    hub = m.cyl(35, 21, axis='y').edges('%Circle').fillet(3)
    hub = hub.cut(m.cyl(27, 9, (0,-10,0),'y'))
    hub = hub.union(m.cyl(10, 7, (0,-8,0),'y'))
    hub = hub.union(m.oil_ring(radius*2, radius*2-5, 12, (0,0,0),'y'))
    blade = (cq.Workplane('XZ', origin=(0,-4,0))
             .moveTo(30,-8).threePointArc((radius*.63,-5),(radius-4,-23))
             .lineTo(radius-1,5).threePointArc((radius*.63,22),(30,9))
             .close().extrude(-8))
    return m.q_join([hub]+[blade.rotate((0,0,0),(0,1,0),360*i/count) for i in range(count)])


def shroud(m):
    y = m.RAD_Y
    q = m.box(462,6,271,(0,y+22,105)).edges('|Y').fillet(7)
    for x in (-228,228):
        for z in (6,206):
            q=q.union(m.box(6,5,12,(x,y+18.5,z)))
    # Motor stays behind the blade disc, at the engine side of the shell.
    for name,x,z,r,_ in FANS:
        q=q.union(m.cyl(r+9,36,(x,y+37,z),'y'))
        q=q.cut(m.cyl(r+4,39,(x,y+37,z),'y'))
        motor=m.cyl(32,20,(x,y+56,z),'y').edges('%Circle').fillet(2)
        for i in range(3):
            arm=m.box(r+8,6,9,(x+r/2+3,y+51,z)).edges('|X').fillet(2)
            motor=motor.union(arm.rotate((x,y,z),(x,y+1,z),120*i+18))
        q=q.union(motor)
    return q


def hose(m,pts,r,bend):
    q=m.service_sweep(pts,r,bend)
    # Crimp cuffs on the straight lands, clear of the bends.
    for end,other in ((pts[0],pts[1]),(pts[-1],pts[-2])):
        axis=(cq.Vector(*other)-cq.Vector(*end)).normalized()
        cuff=cq.Solid.makeCylinder(r+1.3,5,cq.Vector(*end)+axis*2,axis)
        q=q.union(cq.Workplane(obj=cuff).edges('%Circle').fillet(.6))
    return q.cut(m.service_sweep(pts,r-2,bend))


def outlet_sender(m):
    """G83 in the lower hose at the regulator end, S19-0301 item 18."""
    # The nose passes through the return wall. A radial seal sits in
    # the barrel groove below the stop flange.
    q=m.cyl(4,16,(0,0,9.5)).edges('<Z').fillet(1)
    q=q.union(m.cyl(9.95,10,(0,0,20)))
    q=q.cut(m.oil_ring(22,17,2.4,(0,0,19)))
    q=q.union(m.cyl(11,3,(0,0,26.5)).edges('%Circle').fillet(.6))
    q=q.union(m.cyl(8,5,(0,0,29)))
    socket=m.box(18,15,18,(0,0,38)).edges('|Z').fillet(4)
    socket=socket.cut(m.box(13,10,14,(0,0,42)).edges('|Z').fillet(2))
    q=q.union(socket).union(m.box(3,7,8,(9,0,39)).edges('|X').fillet(1))
    for x in (-3,3):
        q=q.union(m.box(1,2,10,(x,0,39)).edges('>Z').chamfer(.35))
    return q.translate(m.G83_SEAT)


def bleed_parts(m):
    path=m.upper_pipe_path()
    x,y,z=m.G83_SEAT
    tube=m.service_sweep(path,5,11)
    tube=tube.union(m.cyl(7.5,3,(-135.5,m.VENT_Y,m.VENT_Z),'x').edges('%Circle').fillet(.55))
    tube=tube.union(m.cyl(6.5,4,(213,-131,m.WATER_Z+26)).edges('%Circle').fillet(.55))
    tube=tube.cut(m.service_sweep(path,3,11))
    # Both ears bear against the blind bosses on the valve cover.
    depth=-76-(m.VENT_Y-1)
    ear=m.box(14,depth,17,(0,depth/2-1,11)).edges('|Y').fillet(3)
    clip=m.cyl(7.5,10,axis='x').union(ear)
    # Owner photos show two combs on the three transverse metal runs.
    # Locate both lower saddles from the actual fuel line axes.
    spine=m.box(10,8,32,(0,-5,-15)).edges('|X').fillet(2)
    clip=clip.union(spine)
    for feed in (True,False):
        _,fy,fz=m.fuel_line_points(feed)[4]
        centre=(0,fy-m.VENT_Y,fz-m.VENT_Z)
        clip=clip.union(m.cyl(8.5,10,centre,'x'))
    for feed in (True,False):
        _,fy,fz=m.fuel_line_points(feed)[4]
        clip=clip.cut(m.cyl(m.AM['fuel_line_od']/2,12,(0,fy-m.VENT_Y,fz-m.VENT_Z),'x'))
    clip=clip.cut(m.cyl(5,20,axis='x'))
    clip=clip.cut(m.cyl(2.85,depth+2,(0,depth/2-1,12.5),'y'))
    screw=m.cyl(2.5,depth+7,(0,(depth+7)/2,0),'y').edges('>Y').chamfer(.4)
    screw=screw.union(m.cyl(4.95,1.4,(0,-.7,0),'y'))
    head=cq.Workplane('XZ',origin=(0,-1.4,0)).polygon(6,9).extrude(3.7)
    return dict(upper_pipe=tube,
                # Historical key, S19-0301 places item 17 on G83.
                upper_pipe_seal=m.oil_ring(20,17,2.4,(x,y,z+19)).edges('%Circle').fillet(.55),
                pipe_clip=clip,pipe_clip_bolt=screw.union(head.edges('<Y').chamfer(.4)))


def distributor(m):
    """Air bleed off the upper radiator hose at the gearbox end."""
    q=m.oil_ring(33,28,16,(0,0,0),'y')
    q=q.union(m.cyl(6,23,(0,0,11.5)))
    q=q.union(m.cyl(7,3,(0,0,20)).edges('%Circle').fillet(.5))
    q=q.cut(m.cyl(14,22,axis='y')).cut(m.cyl(3,25,(0,0,12)))
    return q.translate((213,-131,m.WATER_Z))


def oil_return(m):
    q=m.oil_ring(33,28,22,(0,0,0))
    q=q.union(m.cyl(8,30.5,(15.25,0,0),'x'))
    q=q.union(m.cyl(9.3,3,(26.5,0,0),'x').edges('%Circle').fillet(.6))
    q=q.cut(m.cyl(14,32)).cut(m.cyl(6,32,(15.25,0,0),'x'))
    return q.translate(m.OIL_WATER_RETURN)


def shapes(m):
    y=m.RAD_Y
    parts={'fan_shroud':shroud(m)}
    for k,x,z,r,n in FANS:
        parts[k]=fan(m,r,n).translate((x,y+35,z))
    driver=m.box(46,10,37,(99,y+71,88)).edges('|Y').fillet(4)
    for x in range(81,119,6):
        driver=driver.union(m.box(2,6,29,(x,y+78,88)))
    parts['fan_driver']=driver.union(m.box(18,9,12,(129,y+71,88)))
    # Collars butt against rolled radiator connections on the hose side.
    parts['radiator_o_ring']=m.oil_ring(31,28,3,(0,0,0)).edges('%Circle').fillet(.6)
    parts.update(bleed_parts(m))
    parts['g83']=outlet_sender(m)
    parts['coolant_tee']=distributor(m)
    parts['oil_coolant_feed']=hose(m,[(77,-170,-16.5),(77,-170,6),(77,-222,6),
        (16,-222,6),(16,-222,222),(16,-136.5,222)],8,13)
    parts['coolant_return_tee']=oil_return(m)
    parts['oil_coolant_return']=hose(m,[(123,-170,-16.5),(123,-170,7),(123,-211,7),
        (123,-211,-23),(-37.5,-211,-23)],8,11)
    return parts


def poses(m,deg):
    for k in ('fan_shroud','fan_main','fan_right','fan_driver','g83','upper_pipe',
              'upper_pipe_seal','coolant_tee','oil_coolant_feed','coolant_return_tee',
              'oil_coolant_return'):
        yield k,k,(0,0,0)
    for i,side in enumerate((-1,1),1):
        yield 'radiator_o_ring',f'radiator_o_ring_{i}',(244*side,m.RAD_Y,105+161.5*side)
        x=m.VENT_CLIPS[i-1]
        yield 'pipe_clip',f'pipe_clip_{i}',(x,m.VENT_Y,m.VENT_Z)
        yield 'pipe_clip_bolt',f'pipe_clip_bolt_{i}',(x,m.VENT_Y-1,m.VENT_Z+12.5)
