"""Octavia 1Z vehicle-side service interfaces in the crank frame (estimated mm).

Locations beyond the firewall describe system relationships, not measured
body datums. The manual 02Q never carries an automatic oil exchanger.
"""
import cadquery as cq

# Remote equipment is available via Details but does not obscure the engine.
CONTEXT = ('tank_lift','tank_feed','tank_return_fuel','diesel_cooler',
           'pedal_sender','brake_switch','clutch_sender','warning_lamp','fuel_relay')
OPTIONS = ('atf_exchanger','aux_heater','aux_supply','aux_return')


def duct(m):
    x,y,_,seam=m.airbox_layout()
    z=seam-m.AM['airbox_size'][2]/2
    # Raised cross-duct between the airbox lower chamber and grille.
    x-=15
    y-=m.AM['airbox_size'][1]/2
    w,h=m.AM['airbox_dirty_port']
    def shell(t):
        elbow=m.box(w+6-2*t,69+t,h+6-2*t,(x,y-34.5+t/2,z)).edges('|Y').fillet(5)
        upright=m.box(w+6-2*t,56-2*t,176-2*t,(x,y-44,z+68)).edges('|Z').fillet(10)
        cross=m.box(194-2*t,70-2*t,65-2*t,(x-68.5,y-47,z+132)).edges('|Y').fillet(19)
        mouth=m.box(89-2*t,86+t,55-2*t,(x-121,y-77-t/2,z+132)).edges('|Y').fillet(14)
        return elbow.union(upright).union(cross).union(mouth)
    lip=m.box(99,8,63,(x-121,y-116,z+132)).edges('|Y').fillet(16)
    seam=m.box(196,72,4,(x-68.5,y-47,z+132)).edges('|Z').fillet(9)
    top=m.box(137,54,6,(x-58,y-47,z+164)).edges('|Z').fillet(7).edges('>Z').fillet(2)
    return shell(0).union(lip).union(seam).union(top).cut(shell(3))


# S20-0225 / S20-0227 show two connections at the same end of the
# return cooler. The inner passage, sleeve and underfloor route are estimates.
_COOLER_X = -620
_COOLER_Y = 890
_COOLER_Z = -65
_COOLER_HALF = 116
_COOLER_PITCH = 44
_COOLER_BEND = 16
_LIFT_X, _LIFT_Y, _LIFT_TOP = -280, 1930, 120


def cooler_path():
    x,y,z=_COOLER_X,_COOLER_Y,_COOLER_Z
    left,right=x-_COOLER_PITCH/2,x+_COOLER_PITCH/2
    inlet,turn=y+_COOLER_HALF+38,y-_COOLER_HALF+12
    return [(right,inlet,z),(right,turn,z),(left,turn,z),(left,inlet,z)]


def tank_line_points(m,feed):
    """From the filter lid to the lift unit, opposite to flow for supply."""
    x,y,_=m.fuel_filter_center()
    z=m.AM['fuel_filter_top']+17
    sign=1 if feed else -1
    px=_LIFT_X+sign*21
    py=y+sign*m.AM['tandem_fuel_port_y']
    track=-552 if feed else -605
    level=395+10*sign
    ty=1650-55*sign
    # Drop the outboard return behind the right front tyre, past the
    # 316 mm rolling envelope at the wheel centre (Y=200).
    drop=595 if feed else 620
    path=[(x+22,py,z),(x+22,py,z+13),(x+22,py+24*sign,level),
          (track,py+24*sign,level),(track,drop,level),(track,drop,_COOLER_Z)]
    # Shift the paired pipes inboard behind the subframe to skirt the
    # inner edge of the heat exchanger. Supply moves over first.
    shift=640 if feed else 665
    path.extend([(track,shift,_COOLER_Z),(track+(34 if feed else 44),shift,_COOLER_Z)])
    track+=34 if feed else 44
    if not feed:
        inlet,first,last,outlet=cooler_path()
        # Straight section preceding the inlet also clears the feed line.
        path.extend([(track,inlet[1]+8,_COOLER_Z),
                     (inlet[0],inlet[1]+8,_COOLER_Z),first,last])
        track=outlet[0]
    return path+[(track,ty,_COOLER_Z),(px,ty,_COOLER_Z),
                 (px,ty,156),(px,_LIFT_Y,156),(px,_LIFT_Y,_LIFT_TOP)]


def tank_line_sections(m,feed):
    # Split at a tangent in the straight drop behind the firewall. The
    # cooler has wider bends than the compact elbows above the filter lid.
    path=tank_line_points(m,feed)
    split=(*path[4][:2],0)
    return ((path[:5]+[split],14),([split]+path[5:],_COOLER_BEND))


def tank_sweep(m,feed,radius):
    front,back=(m.service_sweep(points,radius,bend)
                for points,bend in tank_line_sections(m,feed))
    return front.union(back)


def tank_line_samples(m,feed):
    samples=[]
    for points,bend in tank_line_sections(m,feed):
        section=m.formed_hose(points,bend).sample(.15)[0]
        part=[p.toTuple() for p in section]
        part[0],part[-1]=points[0],points[-1]
        samples.extend(part[1:] if samples else part)
    return samples


def tank_line(m,feed):
    r=m.AM['fuel_line_od']/2
    path=tank_line_points(m,feed)
    start,end=path[0],path[-1]
    q=tank_sweep(m,feed,r)
    # Sockets overlap the nipples radially and meet the tube on axis.
    for (x,y,z),bore,depth in ((start,5.9,11),(end,7.1,9)):
        socket=m.cyl(bore+1.6,depth+3,(x,y,z+(3-depth)/2)).edges('%Circle').fillet(.6)
        socket=socket.cut(m.cyl(bore,depth+1,(x,y,z-(depth+1)/2)))
        q=q.union(socket)
    return q.cut(tank_sweep(m,feed,m.AM['fuel_line_id']/2))


def diesel_cooler(m):
    x,y,z=_COOLER_X,_COOLER_Y,_COOLER_Z
    body=m.box(80,2*_COOLER_HALF,19,(x,y,z)).edges('|Z').fillet(6)
    for dx in range(-33,34,6):
        body=body.union(m.box(4,213,8,(x+dx,y,z-12)).edges('|Y').fillet(1))
    for s in (-1,1):
        # End crimps, pierced mounting ears, tubular unions on the same end.
        body=body.union(m.box(82,7,22,(x,y+s*110,z)).edges('|Y').fillet(2))
        lug=(x,y+s*(_COOLER_HALF+13),z+6)
        tab=m.box(26,30,5,(x,lug[1]-5*s,z+6)).edges('|Z').fillet(6)
        body=body.union(tab.cut(m.cyl(4.5,8,lug)))
        px=x+s*_COOLER_PITCH/2
        body=body.union(m.cyl(7,16,(px,y+_COOLER_HALF+7,z),'y'))
        body=body.union(m.cyl(8.5,4,(px,y+_COOLER_HALF+11,z),'y'))
    # The one-piece return in the parts catalogue includes the inner liner.
    return body.cut(m.service_sweep(cooler_path(),m.AM['fuel_line_od']/2,_COOLER_BEND))


def lift_module(m):
    x,y,z=_LIFT_X,_LIFT_Y,_LIFT_TOP
    basket=m.cyl(54,114,(x,y,z-109.5)).edges('%Circle').fillet(5)
    for dz in (-149,-66):
        basket=basket.union(m.cyl(55.5,4,(x,y,z+dz)).edges('%Circle').fillet(1))
    # Twin guide posts and stepped centre neck carry the flange above the pot.
    for sign in (-1,1):
        basket=basket.union(m.cyl(4,31,(x,y+sign*41,z-39)))
        basket=basket.union(m.cyl(7,10,(x,y+sign*41,z-49)))
    basket=basket.union(m.cyl(32,32,(x,y,z-39)))
    cap=m.cyl(67,10,(x,y,z-23)).edges('%Circle').fillet(2)
    cap=cap.union(m.oil_ring(134,116,10,(x,y,z-19)))
    for i in range(12):
        tooth=m.box(7,10,6,(63,0,0)).edges('|Z').fillet(1)
        cap=cap.union(tooth.rotate((0,0,0),(0,0,1),30*i).translate((x,y,z-13)))
    socket=m.box(36,25,18,(x,y+22,z-10)).edges('|Z').fillet(4)
    socket=socket.cut(m.box(31,20,14,(x,y+22,z-6)).edges('|Z').fillet(2))
    q=basket.union(cap).union(socket)
    for sign in (-1,1):
        px=x+sign*21
        q=q.union(m.cyl(7,19,(px,y,z-9.5)))
        q=q.union(m.cyl(8.5,3,(px,y,z-12)))
        # Open delivery/return ports terminate in the unsectioned pump.
        q=q.cut(m.cyl(m.AM['fuel_line_id']/2,61,(px,y,z-29.5)))
    return q


def fuel_sender(m):
    x,y,z=m.fuel_sender_center()
    # Return union, clipped sender and two-pin socket. Probe passes through
    # the port in the return wall and projects slightly into the flow.
    union=m.oil_ring(19,m.AM['fuel_line_od'],34,(x,y,z),'x')
    for sign in (-1,1):
        union=union.union(m.oil_ring(21,m.AM['fuel_line_od'],2,(x+sign*14,y,z),'x'))
    union=union.union(m.cyl(8,10,(x,y,z+12)))
    union=union.union(m.cyl(6.8,6,(x,y,z+19)))
    union=union.union(m.cyl(2,8,(x,y,z+6)).edges('<Z').fillet(.6))
    clip=m.box(18,19,1.6,(x,y-1,z+18)).edges('|Z').fillet(1.5)
    union=union.union(clip.cut(m.box(12,17,4,(x,y+3,z+18))))
    socket=m.box(14,18,17,(x,y,z+28)).edges('|Z').fillet(3)
    socket=socket.cut(m.box(9,13,12,(x,y,z+33)).edges('|Z').fillet(1.5))
    for sign in (-1,1):
        socket=socket.union(m.box(2.8,.9,7,(x,y+sign*3,z+30)))
    return union.union(socket).rotate((x,y,z),(x+1,y,z),180)


def fuel(m):
    return {'tank_feed':tank_line(m,True),'tank_return_fuel':tank_line(m,False),
            'tank_lift':lift_module(m),'diesel_cooler':diesel_cooler(m),'g81':fuel_sender(m)}


def electrics(m):
    d={}
    # Engine electronics enclosure: finned casting, two banks of sockets.
    ecu=m.box(209,116,32,(6,466,398)).edges('|Z').fillet(9)
    for dx in range(-84,96,12):
        ecu=ecu.union(m.box(4,89,8,(6+dx,466,416)).edges('|Y').fillet(1.5))
    for x in (-46,49):
        ecu=ecu.union(m.box(77,28,22,(x,396,398)).edges('|Y').fillet(3))
    d['ecu']=ecu
    # Connector bank on the engine side of the partition.
    bridge=m.box(133,19,57,(-238,413,374)).edges('|Y').fillet(5)
    for dx in range(-48,49,24):
        bridge=bridge.union(m.box(20,31,38,(-238+dx,391,374)).edges('|Y').fillet(3))
    d['bulkhead_plugs']=bridge
    # Sleeve from one ECU bank to the partition and a G450 sender branch.
    trunk=m.service_sweep([(-46,382,398),(-46,357,398),(-238,357,374),(-238,375.5,374)],7,11)
    sender=m.exhaust_details.SENSOR_Y
    lead=m.service_sweep([(-236,sender,286),(-262,sender,286),
                          (-262,sender,374),(-262,357,374),(-234,357,374)],3.8,7)
    plug=m.box(14,15,14,(-231.5,sender,286)).edges('|X').fillet(2)
    d['loom']=trunk.union(lead).union(plug)
    carrier=m.box(143,177,32,(632,105,239)).edges('|Z').fillet(9)
    for i in range(8):
        for j in range(2):
            carrier=carrier.union(m.box(8,16,15,(584+13*i,131+24*j,262)))
    # Lift-off cover represented on the carrier, clear of the relay crowns.
    cover=m.box(143,177,43,(632,105,276)).edges('|Z').fillet(9).edges('>Z').fillet(4)
    cover=cover.cut(m.box(137,171,43,(632,105,273)).edges('|Z').fillet(6))
    d['fuse_box']=carrier.union(cover)
    relay=m.box(29,33,33,(0,0,16.5)).edges('|Z').fillet(2)
    d['relay_30']=relay.translate((605,68,255))
    d['relay_15']=relay.translate((649,68,255))
    d['fuel_relay']=relay.translate((383,522,375))
    d['glow_controller']=m.box(62,52,43,(631,75,201.5)).edges('|Z').fillet(5).union(
        m.box(38,23,18,(631,40,202)))
    for key in ("fuse_box","relay_30","relay_15","glow_controller"):
        d[key]=d[key].translate((39,0,90))
    # Angled sockets start behind the exposed drive hexes.
    loom=m.cyl(4,272,(0,-100,m.HEAD_Z+36),'x')
    for x in m.XS:
        boot=m.plug_axis(m.cyl(5.3,20,(0,0,78))).translate((x,0,m.HEAD_Z))
        boot=boot.cut(m.plug_axis(m.cyl(2.25,10,(0,0,71))).translate((x,0,m.HEAD_Z)))
        loom=loom.union(boot)
    d['glow_loom']=loom
    return d


def cabin(m):
    z=m.vacuum_takeoff()[2]-28
    servo=m.cyl(101,102,(429,371,z),'y').edges('%Circle').fillet(23)
    servo=servo.union(m.cyl(104,7,(429,372,z),'y').edges('%Circle').fillet(2))
    servo=servo.union(m.cyl(11,20,(398,318,z),'y')).union(m.cyl(20,45,(429,440,z),'y'))
    servo=servo.union(m.cyl(7,6,(398,307,z),'y')).union(m.cyl(16,6,(398,319,z),'y'))
    # Shallow vacuum chamber behind the nipple, clear of the outer rolled seam.
    servo=servo.cut(m.cyl(73,38,(429,346,z),'y').edges('%Circle').fillet(5))
    servo=servo.union(m.cyl(7,54,(429,480,z),'y'))
    d={'brake_servo':servo.cut(m.cyl(5,26,(398,315,z),'y'))}
    pedal=m.box(46,34,74,(318,540,160)).edges('|Y').fillet(7)
    d['pedal_sender']=pedal.union(m.cyl(21,53,(318,540,162),'x')).union(
        m.box(25,23,24,(318,540,206)))
    d['brake_switch']=m.cyl(14,39,(429,486,z),'y').cut(
        m.cyl(7,42,(429,486,z),'y')).union(m.box(23,25,25,(429,486,z-23)))
    d['clutch_sender']=m.oil_ring(43,30,48,(525,492,308),'y').union(
        m.box(32,35,22,(525,492,334)).edges('|Y').fillet(4))
    lamp=m.box(31,16,19,(430,689,410)).edges('|Y').fillet(4)
    for x in (424,436):
        lamp=lamp.union(m.oil_ring(12,8,3,(x,698,410),'y'))
    d['warning_lamp']=lamp
    return d


def air_meter(m):
    # Housing shoulders and the two opposite cartridge screw ears follow
    # 074 906 461 B photographs. The carrier window is schematic.
    x,y,z=m.maf_datum()
    maf=m.oil_ring(73,65,54,(x,y,z),'x')
    for dx,r in ((-24,38),(15,39),(26,37)):
        maf=maf.union(m.oil_ring(2*r,65,3,(x+dx,y,z),'x'))
    blade=m.box(16,10,37,(x,y,z+16)).edges('|Z').fillet(2)
    blade=blade.cut(m.box(19,6,11,(x,y,z+6)).edges('|X').fillet(1.5))
    maf=maf.union(blade)
    for sign in (-1,1):
        ear=m.cyl(6,18,(x,y+16*sign,z+35))
        screw=m.cyl(4,4,(x,y+16*sign,z+46)).edges('>Z').chamfer(.5)
        slot=cq.Workplane('XY',origin=(x,y+16*sign,z+46)).polygon(6,4).extrude(3)
        maf=maf.union(ear.cut(m.cyl(32.5,20,(x,y,z),'x'))).union(screw.cut(slot))
    maf=maf.union(m.box(17,33,3,(x,y,z+42.5)).edges('|Z').fillet(2))
    maf=maf.union(m.box(29,22,25,(x,y,z+46)).edges('|Z').fillet(3))
    maf=maf.union(m.box(26,32,15,(x,y-19,z+53)).edges('|Y').fillet(3)).cut(
        m.box(21,17,10,(x,y-30,z+53)))
    # Clock the plug toward the engine, leaving room over the duct for the
    # heater return. Both parts retain the original clean-air centreline.
    return maf.rotate((x,y,z),(x+1,y,z),-90)


def shapes(m):
    return {**fuel(m),**electrics(m),**cabin(m),'snorkel':duct(m),'maf':air_meter(m)}


def poses(m,deg):
    for k in (*CONTEXT,'ecu','bulkhead_plugs','loom','fuse_box','relay_30','relay_15',
              'glow_controller','glow_loom','brake_servo','snorkel','maf','g81'):
        yield k,k,(0,0,0)
