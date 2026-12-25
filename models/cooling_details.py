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
    return m.service_sweep(pts,r,bend).cut(m.service_sweep(pts,r-2,bend))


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
    # G83 on the transverse outlet section, below the lower tank tee.
    sender=m.oil_ring(35,28,19,(-168,y,-120),'x')
    sender=sender.union(m.cyl(10,19,(-168,y+21,-120),'y'))
    sender=sender.union(m.box(18,19,14,(-168,y+38,-120)).edges('|Y').fillet(3))
    parts['g83']=sender.cut(m.box(12,13,8,(-168,y+42,-120))).cut(m.cyl(14,28,(-168,y,-120),'x'))
    # Sleeve on the straight part of the bypass. Keep the hose bore open.
    parts['upper_pipe']=m.oil_ring(22,18,116,(-6,-106,222),'x')
    parts['upper_pipe_seal']=m.oil_ring(22,18,3,(-65.5,-106,222),'x').edges('%Circle').fillet(.55)
    parts['pipe_clip']=m.oil_ring(26,22,9,(0,0,0),'x').union(m.box(9,14,5,(0,0,14)))
    parts['pipe_clip_bolt']=m.cyl(3,6,(0,0,0),'y').union(
        cq.Workplane('XZ',origin=(0,-3,0)).polygon(6,8).extrude(3))
    # Split sleeves and branch stubs seated against the host pipes.
    tee=m.oil_ring(27,22,21,(16,-106,222),'x')
    tee=tee.union(m.cyl(8,23,(16,-125,222),'y')).cut(m.cyl(11,30,(16,-106,222),'x'))
    parts['coolant_tee']=tee.cut(m.cyl(6,25,(16,-125,222),'y'))
    parts['oil_coolant_feed']=hose(m,[(77,-170,-16.5),(77,-170,6),(77,-222,6),
        (16,-222,6),(16,-222,222),(16,-136.5,222)],8,13)
    outlet=m.oil_ring(33,28,22,(-68,-211,-23))
    outlet=outlet.union(m.cyl(8,20,(-47,-211,-23),'x')).cut(m.cyl(14,30,(-68,-211,-23)))
    parts['coolant_return_tee']=outlet.cut(m.cyl(6,28,(-47,-211,-23),'x'))
    parts['oil_coolant_return']=hose(m,[(123,-170,-16.5),(123,-170,7),(123,-211,7),
        (123,-211,-23),(-37,-211,-23)],8,11)
    return parts


def poses(m,deg):
    for k in ('fan_shroud','fan_main','fan_right','fan_driver','g83','upper_pipe',
              'upper_pipe_seal','coolant_tee','oil_coolant_feed','coolant_return_tee',
              'oil_coolant_return'):
        yield k,k,(0,0,0)
    for i,side in enumerate((-1,1),1):
        yield 'radiator_o_ring',f'radiator_o_ring_{i}',(244*side,m.RAD_Y,105+161.5*side)
        x=-42 if side<0 else 40
        yield 'pipe_clip',f'pipe_clip_{i}',(x,-106,222)
        yield 'pipe_clip_bolt',f'pipe_clip_bolt_{i}',(x,-116,236)
