"""BMM accessory service geometry in the crank frame, mm.

Visual references for silhouettes only, without VIN or dimensional confirmation:
* 02M family motor, https://lsgauto.bg/skoda-octavia-ii-1z-1190047382
* BMM 4x4 mount 1K0199262AT,
  https://anunturi-auto.4tuning.ro/suporti-motor/skoda/octavia/tampon-motor-cod-1k0199262at-skoda-octavia-2-79949252.html

Shaft clearances, pockets and cable stubs follow the existing assembly.
The alternator and compressor inserts are simplified cutaway envelopes.
"""
import math

import cadquery as cq


def stator(m):
    x,y,z=m.AM['alternator_center']
    # Narrower end turns are visible through the side windows.
    core=m.oil_ring(110,83,42,(x,y,z),'x')
    for side in (-1,1):
        turns=m.oil_ring(103,85,18,(x+side*29,y,z),'x')
        core=core.union(turns.edges('%Circle').fillet(2))
    # The mounting lug projects into the winding envelope near the rear rim.
    return core.cut(m.box(25,21,19,(-150,-115,65)))


def regulator(m):
    x,y,z=m.AM['alternator_center']
    seat=x+m.AM['alternator_length']/2
    q=m.oil_ring(107,32,8,(seat+4,y,z),'x').edges('>X').fillet(1)
    for angle in range(0,360,30):
        slot=m.box(12,8,20,(seat+4,y,z+39)).edges('|X').fillet(3)
        q=q.cut(slot.rotate((0,y,z),(1,y,z),angle))
    q=q.union(m.box(12,55,21,(seat+12,y,z+27)).edges('|X').fillet(4))
    socket=m.box(25,22,16,(seat+29,y+10,z+27)).edges("|X").fillet(3)
    socket=socket.cut(m.box(15,16,10,(seat+36,y+10,z+27)).edges("|X").fillet(2))
    q=q.union(socket).union(m.box(12,9,3,(seat+31,y+10,z+35)))
    return q.union(m.cyl(4,12,(seat+22,y-16,z+27),'x'))


def compressor_insert(m):
    x,y,z=m.AM['ac_center']
    drum=m.oil_ring(74,25,99,(x,y,z),'x')
    # Illustrative piston bores. The driving shaft is part of the pulley.
    for i in range(6):
        a=i*math.pi/3
        drum=drum.cut(m.cyl(8,71,(x+16,y+25*math.sin(a),z+25*math.cos(a)),'x'))
    return drum


def control_valve(m):
    x,y,z=m.AM['ac_center']
    seat=x+m.AM['ac_length']/2
    y+=29
    q=m.cyl(11,4,(seat+2,y,z),'x').edges('>X').fillet(.8)
    q=q.union(m.cyl(8,16,(seat+10,y,z),'x'))
    q=q.union(m.box(18,13,14,(seat+22,y,z)).edges('|X').fillet(2))
    return q.cut(m.box(9,9,9,(seat+29,y,z)).edges('|X').fillet(1))


def spring(m):
    # Stationary torsion spring pack on the cast arm. The enclosed spring
    # is shown by its can and pivot as a single service assembly.
    # The front rib reaches Y=-95 at Z=86, opposite the Ø130 alternator.
    # Seat the spring off centre on the arm, inside that 15 mm corridor.
    y,z=m.AM['tensioner_yz'][0]-2.5,90
    can=m.cyl(6.5,20,(-166,y,z),'x').edges('<X').fillet(1)
    for dx in (0,5,10,15):
        can=can.union(m.cyl(7,2,(-174+dx,y,z),'x').edges('%Circle').fillet(.7))
    return can.union(m.cyl(5,6,(-178,y,z),'x').edges('<X').chamfer(.5))


def lifting_eye(m,timing):
    # Index on the small radiator-face pilots in head_front_relief.
    x,dz=(-160,85) if timing else (177,44)
    z=m.HEAD_Z+dz
    top=m.HEAD_Z+145
    q=m.box(16,5,top-z+9,(x,-80,(top+z-9)/2)).edges('|Y').fillet(5)
    q=q.union(m.cyl(16,5,(x,-80,top),'y')).cut(m.cyl(9,7,(x,-80,top),'y'))
    # The timing end lies just under the upper cast lip.
    q=q.union(m.cyl(7,11,(x,-76,z),'y')).union(m.cyl(2.8 if timing else 3.9,9,(x,-69,z),'y'))
    q=q.union(m.cyl(2.25,6,(x,-64,z),'y'))
    return q.union(m.cyl(6,4,(x,-82.5,z),'y').edges('<Y').chamfer(.8))


def starter(m):
    # The retracted pinion does not mesh with the spinning ring gear.
    # Face is shared with the existing 02Q pilot and two drilled ears.
    y,z=m.Q_START
    face=m.END_FACE+96
    parts=[m.q_axial(face-34,face+2,27,y,z),
           m.q_taper(face-48,face-33,17,27,y,z),
           m.q_axial(face-61,face-46,13,y,z),
           m.q_axial(face,face+11,37,y,z),
           m.q_axial(face+9,face+125,33,y,z).edges('>X').fillet(4),
           m.q_axial(face+37,face+41,34,y,z),
           m.q_axial(face+110,face+115,34,y,z),
           m.q_axial(face+123,face+134,15,y,z).edges('>X').fillet(2)]
    for yy,zz in m.Q_START_BOLTS:
        # Simplified M12 shanks through the separator. The upper one ends
        # in the pilot, the lower one just beyond the sheet (estimated).
        tip=m.END_FACE-(15 if (yy,zz) in m.UPPER_SEATS else 2)
        parts.extend([m.q_web(face,face+9,(y,z),(yy,zz),19),
                      m.q_axial(face,face+9,10,yy,zz),
                      m.q_axial(tip,face+11,5.85,yy,zz).edges('<X').chamfer(.7),
                      m.q_bolt(face+9,yy,zz)])
    # Solenoid and copper terminal on the upper side of the starter.
    parts.extend([m.q_axial(face+24,face+98,19,y,z+49),
                  m.box(29,23,30,(face+40,y,z+39)).edges('|X').fillet(4),
                  m.q_axial(face+95,face+106,15,y,z+49),
                  m.q_axial(face+103,face+118,4,y-6,z+49),
                  m.box(17,11,10,(face+110,y+6,z+49)).edges('|X').fillet(2)])
    return m.q_join(parts)


def pickup(m):
    # Read the seven-tooth rotor at the inside face of the rear shield.
    # Maintain the axial gap with the full swept rotor at X=-197.7.
    q=m.box(2.6,21,12,(-195.7,39,354)).edges('|X').fillet(4)
    q=q.union(m.cyl(3.3,5,(-193.5,45,354),'x'))
    return q.union(m.cyl(5,1,(-196.6,36,354),'x'))


def side_mount(m,timing):
    # Machined bracket seats on the timing pad or the three gearbox bosses.
    # The isolator shell is open across Y, with an inset compliant core.
    if timing:
        seat=229
        holes=[(-287,-24),(-287,27)]
        x,y=-357,1.5
        plate=m.box(91,77,12,(-320,y,seat+6)).edges('|Z').fillet(10)
    else:
        seat=158.5
        holes=[(449,-8),(421,33),(451,66)]
        x,y=508,33
        plate=(cq.Workplane('XY',origin=(0,0,seat))
               .polyline([(409,29),(445,-21),(519,-12),(519,72),(443,79)])
               .close().extrude(12).edges('|Z').fillet(8))
    for hx,hy in holes:
        plate=plate.cut(m.cyl(5.8,16,(hx,hy,seat+6)))
    z=seat+22
    shell=m.box(68,67,43,(x,y,z)).edges('|Y').fillet(16)
    shell=shell.cut(m.box(59,80,34,(x,y,z)).edges('|Y').fillet(12))
    core=m.box(59,49,35,(x,y,z)).edges('|Y').fillet(11)
    q=plate.union(shell).union(core)
    q=q.union(m.cyl(10,71,(x,y,z),'y'))
    return q.cut(m.cyl(5.5,74,(x,y,z),'y'))


def refrigerant_line(m,suction):
    # Service ends only. Neither the evaporator nor the condenser is in
    # this powertrain model. Retain the difference in tube diameters.
    x,y,z=m.AM['ac_center']
    x+=m.AM['ac_length']/2
    y+=12 if suction else -12
    z-=27
    r=7 if suction else 5
    bend=17 if suction else 13
    turn=-41 if suction else -59
    level=-166 if suction else -143
    points=[(x,y,z),(turn,y,z),(turn,y,level),(-332,y,level),
            (-332,15 if suction else -247,level)]
    line=m.service_sweep(points,r,bend)
    line=line.union(m.cyl(r+3,12,(x+6,y,z),'x'))
    end=cq.Vector(*points[-1])
    towards=(cq.Vector(*points[-2])-end).normalized()
    line=line.union(m.cyl(r+2,15,(end+7.5*towards).toTuple(),'y'))
    bore=[(x-1,y,z),*points[1:-1],(end-towards).toTuple()]
    return line.cut(m.service_sweep(bore,r-1.5,bend))


def shapes(m):
    x,y,z=m.AM['alternator_center']
    parts={
        'alt_stator':stator(m),
        'alt_regulator':regulator(m),
        'ac_barrel':compressor_insert(m),
        'ac_control':control_valve(m),
        'belt_spring':spring(m),
        'lift_eye_timing':lifting_eye(m,True),
        'lift_eye_gearbox':lifting_eye(m,False),
        'starter_motor':starter(m),
        'cam_pickup':pickup(m),
        'mount_timing':side_mount(m,True),
        'mount_gearbox':side_mount(m,False),
        'ac_suction':refrigerant_line(m,True),
        'ac_discharge':refrigerant_line(m,False),
    }
    for side,tag in ((-1,'front'),(1,'rear')):
        parts['alt_bearing_'+tag]=m.oil_ring(36,20.4,7,(x+side*46.5,y,z),'x')
    for sign,tag in ((-1,'lower'),(1,'upper')):
        screw=m.oil_screw(4,10).rotate((0,0,0),(1,0,0),-90)
        parts['bracket_screw_'+tag]=screw.translate((-150,-105,sign*25))
    return parts


def poses(m,deg):
    for name in ('alt_stator','alt_regulator','alt_bearing_front','alt_bearing_rear',
                 'ac_barrel','ac_control','belt_spring','bracket_screw_lower',
                 'bracket_screw_upper','lift_eye_timing','lift_eye_gearbox',
                 'starter_motor','cam_pickup','mount_timing','mount_gearbox',
                 'ac_suction','ac_discharge'):
        yield name,name,(0,0,0)
