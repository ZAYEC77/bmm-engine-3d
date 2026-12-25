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
    start=x+m.AM['airbox_size'][0]/2
    # Bent rectangular snorkel from the dirty side to the grille.
    def shell(t):
        q=m.box(82+t,56-2*t,46-2*t,(start+41-t/2,y,z)).edges('|X').fillet(6)
        q=q.union(m.box(54-2*t,207-2*t,46-2*t,(785,-225.5,z)).edges('|Z').fillet(13))
        q=q.union(m.box(245-2*t,56-2*t,46-2*t,(689.5,-301,z)).edges('|X').fillet(6))
        return q.union(m.box(103-2*t,124+t,46-2*t,(618.5,-335-t/2,z)).edges('|Y').fillet(6))
    lip=m.box(111,9,54,(618.5,-392.5,z)).edges('|Y').fillet(8)
    return shell(0).union(lip).cut(shell(3))


def fuel(m):
    x,y,_=m.fuel_filter_center()
    z=m.AM['fuel_filter_top']+17
    d={}
    lift=m.cyl(54,141,(-280,1930,24)).edges('%Circle').fillet(6)
    lift=lift.union(m.cyl(67,10,(-280,1930,97))).union(m.box(36,25,18,(-280,1952,110)))
    for s,k in ((1,'tank_feed'),(-1,'tank_return_fuel')):
        px=-280+s*21
        lift=lift.union(m.cyl(7,19,(px,1930,110.5)))
        # Nominal paired body lines. Avoid the tank vent and return, shafts
        # and subframe before turning under the rear seat.
        py=y+s*m.AM['tandem_fuel_port_y']
        track=-585+20*s
        level=303+10*s
        d[k]=m.service_sweep([(x+22,py,z),(x+22,py,z+13),(x+22,py+24*s,level),(track,py+24*s,level),
            (track,450,level),(track,450,-65),(track,1650-55*s,-65),(px,1650-55*s,-65),
            (px,1650-55*s,156),(px,1930,156),(px,1930,120)],5,14)
    d['tank_lift']=lift
    cooler=m.box(112,232,19,(-605,890,-65)).edges('|Z').fillet(9)
    for dx in (-42,-30,-18,-6,6,18,30,42):
        cooler=cooler.union(m.box(4,213,8,(-605+dx,890,-77)).edges('|Y').fillet(1))
    for track in (-605,-565):
        cooler=cooler.cut(m.cyl(5,235,(track,890,-65),'y'))
    d['diesel_cooler']=cooler
    # G81 on the horizontal return leg between pump and filter.
    probe=m.oil_ring(19,10,34,(22,-92,321),'x')
    probe=probe.union(m.cyl(7,15,(22,-92,335)))
    d['g81']=probe.union(m.box(14,18,17,(22,-92,349)).edges('|Z').fillet(3)).cut(
        m.box(9,13,12,(22,-92,354)))
    return d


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
    d['fuse_box']=carrier
    relay=m.box(29,33,33,(0,0,16.5)).edges('|Z').fillet(2)
    d['relay_30']=relay.translate((605,68,255))
    d['relay_15']=relay.translate((649,68,255))
    d['fuel_relay']=relay.translate((383,522,375))
    d['glow_controller']=m.box(62,52,43,(631,75,201.5)).edges('|Z').fillet(5).union(
        m.box(38,23,18,(631,40,202)))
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
    servo=servo.union(m.cyl(11,24,(398,316,z),'y')).union(m.cyl(20,45,(429,440,z),'y'))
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
    ax,y,z,_=m.airbox_layout()
    x=ax-m.AM['airbox_size'][0]/2-37
    maf=m.oil_ring(73,65,46,(x,y,z),'x')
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
