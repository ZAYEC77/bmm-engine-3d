"""BMM educational reconstruction. X crank axis, Y lateral, Z up; mm."""
import json, math, sys
from functools import lru_cache
from pathlib import Path
import cadquery as cq
if __package__:
    from models import (accessory_details, cooling_details, exhaust_details,
                        heater_details, pd_details, vehicle_details, front_drive, transaxle, drivetrain)
    from models.datums import EngineFrame
    from models.geometry_cache import cached_shape
    from models.timing_drive import layout, Arc, wheel_kinematics, tooth_offset, tooth_breakpoints, viewer_path_payload, solve_path
else:
    import accessory_details, cooling_details, exhaust_details, heater_details, pd_details, vehicle_details, front_drive, transaxle, drivetrain
    from datums import EngineFrame
    from geometry_cache import cached_shape
    from timing_drive import layout, Arc, wheel_kinematics, tooth_offset, tooth_breakpoints, viewer_path_payload, solve_path
import numpy as np
import trimesh
ROOT=Path(__file__).resolve().parents[1]
S=json.loads((ROOT/'specs/bmm.json').read_text())
FRAME=EngineFrame.from_spec(S)
TANDEM_FIXINGS=pd_details.PUMP_FIXINGS
R=FRAME.crank_radius; L=S['rod_length']; P=S['pitch']; D=FRAME.deck_z
XS=list(FRAME.cylinder_x)
PH=[0,math.pi,math.pi,0]
MAIN_XS=[i*P for i in range(-2,3)]
M=S['main_support_model']
BD=S['bearing_dimensions']['main']
HOUSING=sum(BD['housing_diameter'])/2
SHELL_WIDTH=sum(BD['shell_width'])/2
SHELL_ID=S['main_journal_diameter']+M['diametral_clearance']

RM=S['rod_support_model']
RB=S['bearing_dimensions']['rod']
ROD_HOUSING=sum(RB['housing_diameter'])/2
ROD_SHELL_WIDTH=sum(RB['shell_width'])/2
ROD_SHELL_ID=S['rod_journal_diameter']+RM['diametral_clearance']

def pose(a,i):
    t=a+PH[i]; y=R*math.sin(t); z=R*math.cos(t)
    pin=z+math.sqrt(L*L-y*y)
    return y,z,pin,math.degrees(math.atan2(y,pin-z))

def box(x,y,z,c=(0,0,0)):
    return cq.Workplane('XY').box(x,y,z).translate(c)

def cyl(r,h,c=(0,0,0),axis='z'):
    q=cq.Workplane('XY').circle(r).extrude(h).translate((0,0,-h/2))
    if axis=='x': q=q.rotate((0,0,0),(0,1,0),90)
    if axis=='y': q=q.rotate((0,0,0),(1,0,0),90)
    return q.translate(c)

@cached_shape
def main_shell(upper):
    ring=cyl(HOUSING/2,SHELL_WIDTH,axis='x').cut(cyl(SHELL_ID/2,SHELL_WIDTH+2,axis='x'))
    sign=1 if upper else -1
    return ring.intersect(box(SHELL_WIDTH+2,HOUSING+2,HOUSING/2,(0,0,sign*HOUSING/4)))

@cached_shape
def main_cap():
    q=box(M['cap_width'],2*M['cap_half_width'],M['cap_depth'],(0,0,-M['cap_depth']/2))
    q=q.cut(cyl(HOUSING/2,M['cap_width']+2,axis='x'))
    for y in [-M['bolt_offset'],M['bolt_offset']]:
        q=q.cut(cyl(M['bolt_hole_diameter']/2,M['cap_depth']+2,(0,y,-M['cap_depth']/2)))
    return q

@cached_shape
def main_saddle():
    q=box(M['saddle_width'],142,78,(0,0,39))
    q=q.cut(cyl(HOUSING/2,M['saddle_width']+2,axis='x'))
    for y in [-M['bolt_offset'],M['bolt_offset']]:
        q=q.cut(cyl(M['bolt_hole_diameter']/2,30,(0,y,14)))
    return q

def gallery_drill(a,b,r):
    """Axis-aligned cylindrical passage with specified centerline endpoints."""
    delta=[b[i]-a[i] for i in range(3)]
    axes=[i for i,v in enumerate(delta) if abs(v)>1e-9]
    assert len(axes)==1
    i=axes[0]
    return cyl(r,abs(delta[i]),tuple((a[j]+b[j])/2 for j in range(3)),'xyz'[i])

def gallery_block_routes():
    lm=S['lubrication_model']
    y=lm['gallery_block_y']
    z=lm['filter_bottom']
    x=lm['filter_xy'][0]
    result=[]
    for name,xx,zz in [('dirty',x+lm['filter_feed_x_offset'],lm['gallery_dirty_z']),
                       ('clean',x,lm['gallery_clean_z'])]:
        result.extend([(name,((lm['gallery_x_min'],y,zz),(xx+1,y,zz))),
                       (name,((xx,y,min(z,zz)-1),(xx,y,max(z,zz)+1))),
                       (name,((xx,y+1,z),(xx,-96,z)))])
    return result

def gallery_block_voids():
    lm=S['lubrication_model']
    return [gallery_drill(*ends,lm['gallery_radius']) for _,ends in gallery_block_routes()]

def gallery_head_routes():
    lm=S['lubrication_model']
    y=-abs(lm['gallery_head_y'])
    z=HEAD_Z+lm['gallery_head_z_offset']
    e=lm['gallery_head_x_extent']
    return [((-e,y,z),(e,y,z))]+[((x,-53,z),(x,y-1,z)) for x in XS]

def gallery_head_voids():
    """Circular main gallery and square branches for STEP round-trip stability."""
    lm=S['lubrication_model']
    main,*branches=gallery_head_routes()
    q=[gallery_drill(*main,lm['gallery_head_radius'])]
    side=lm['gallery_head_branch_side']
    for a,b in branches:
        assert a[0]==b[0] and a[2]==b[2]
        q.append(box(side,abs(b[1]-a[1]),side,
                     tuple((u+v)/2 for u,v in zip(a,b))))
    return q

def gallery_drain_void():
    lm=S['lubrication_model']
    x,y=lm['gallery_drain_xy']
    return gallery_drill((x,y,D-S['cast_block_model']['deck_thickness']-1),
                         (x,y,HEAD_Z+21),lm['gallery_drain_radius'])

def casting_relief(x, y, z, length, height, depth):
    """Estimated shallow obround exterior pocket, open at the +Y face."""
    radius=height/2
    half=length/2-radius
    center_y=y-depth/2+0.5
    tool=box(2*half,depth+1,height,(x,center_y,z))
    for dx in (-half,half):
        tool=tool.union(cyl(radius,depth+1,(x+dx,center_y,z),'y'))
    return tool


# Estimated crankcase interfaces in mm. X is positive towards the gearbox.
END_FACE=S['cast_block_model']['rail_length']/2
FLANGE_SEAT=END_FACE-6
FLANGE_FIXINGS=((-73,-59),(73,-59),(-76,28),(76,28),(-35,70),(35,70))
CORE_SEATS=tuple((x,50,171) for x in XS)
HEAD_DOWELS=tuple((x,-S['head_model']['bolt_offset'],D) for x in (-P,P))

def cover_blank(depth,x,gap=0):
    return box(depth,170+2*gap,160+2*gap,(x,0,0)).edges('|X').fillet(24+gap)

# Estimated interfaces for the manual gearbox installation, in mm.
JET_SEATS=tuple((x+9.5,-61,76) for x in XS)
GEARBOX_SEATS=((END_FACE,-112,54),(END_FACE,112,40))
OIL_PLUG_SEATS=tuple((-175,-95,S['lubrication_model'][k]) for k in ('gallery_dirty_z','gallery_clean_z'))
DRAIN_SEAT=(XS[2],-54,130)
FLYWHEEL_FACE=MAIN_XS[-1]+S['crank_model']['main_width']/2+S['crank_model']['flange_width']-2
FLYWHEEL_PCD=S['crank_model']['flange_bolt_circle']
# Offset one hole to give the wheel a unique installation phase.
FLYWHEEL_ANGLES=tuple(360*i/S['crank_model']['flange_bolt_count']+(3 if i==0 else 0)
                       for i in range(S['crank_model']['flange_bolt_count']))

def flange_centres():
    for angle in FLYWHEEL_ANGLES:
        a=math.radians(angle)
        yield FLYWHEEL_PCD/2*math.cos(a),FLYWHEEL_PCD/2*math.sin(a)

# N14 bare BMM: centre lines picked by eye in the local crank frame.
# Each path runs through cast junctions (X,Z), not a drilled passage.
# From the manifolds, increasing X is screen LEFT.
MANIFOLD_WEBS=(
    ((-162,-78),(-91,-78),(-12,-78),(74,-78),(145,-78)),
    ((-162,-11),(-91,-11),(-12,-11),(74,-11),(145,-11)),
    ((-162,52),(-12,52),(145,52)),
    ((145,-78),(74,-11),(-12,52),(-91,-11),(-162,52)),
    ((145,52),(74,-11)),
    ((-162,-78),(-91,-11)), ((-12,-78),(-12,-11)),
    ((-162,52),(-162,-78)), ((145,52),(145,-78)),
)
RADIATOR_WEBS=(
    ((-120,-78),(-68,-78),(4,-78),(46,-78),(119,-32),(166,-72)),
    ((-120,52),(-68,-11),(4,52),(46,-11)),
    ((-120,-78),(-68,-11),(-56,-46),(4,-78)),
    ((-68,-11),(4,-42),(46,-11),(46,-78)),
    ((-120,-11),(-68,-11)), ((-68,-78),(-56,-46)),
    ((4,52),(4,-42)), ((46,-11),(119,-32)),
    ((-120,-78),(-120,52)), ((119,-32),(155,-32),(166,-72)),
)


def skirt_web(side, start, end, height):
    """Drafted flank running between two cast junctions, in the crank frame."""
    x,z=start
    dx,dz=end[0]-x,end[1]-z
    # End the legs inside the feet. At the two diagonal crossings the
    # narrow crest leaves a visible break between the ribs and the wall.
    slim=(start,end) in (((74,-11),(-12,52)),((4,52),(46,-11)),
                         ((-162,-78),(-91,-11)))
    inset=4 if slim else 0
    root,tip=(3.6,1.7) if slim else (height*.95,height*.42)
    reach=102.5 if dz==0 else 101
    length=math.hypot(dx,dz)-2*inset
    bar=(cq.Workplane('YZ',origin=(-length/2,0,0))
         .polyline([(side*90,-root),(side*90,root),
                    (side*reach,tip),(side*reach,-tip)]).close().extrude(length)
         .edges('|X').fillet(1.4))
    return (bar.rotate((0,0,0),(0,1,0),-math.degrees(math.atan2(dz,dx)))
            .translate((x+dx/2,0,z+dz/2)))


def cast_cheek(side, outline, inner, outer, corner, lip):
    """Rounded cast land on a long face, distances measured from Y=0."""
    pad=(cq.Workplane('XZ',origin=(0,side*outer,0))
         .polyline(outline).close().extrude(side*(outer-inner))
         .edges('|Y').fillet(corner))
    return pad.edges('>Y' if side>0 else '<Y').fillet(lip) if lip else pad


def skirt_shoulders(skirt):
    # The front belt turns down at the filter and climbs again above the
    # gearbox-end pan rail. The arched lower return is visible from below.
    arc=(cq.Workplane('XZ',origin=(0,-90,0))
         .moveTo(-183,-98).lineTo(-82,-98).lineTo(-71,-101)
         .lineTo(43,-101).threePointArc((96,-86),(149,-97))
         .lineTo(178,-99).lineTo(178,-87).lineTo(150,-84)
         .threePointArc((96,-71),(39,-86)).lineTo(-70,-86)
         .lineTo(-81,-89).lineTo(-183,-89).close().extrude(11)
         .edges('|Y').fillet(4).edges('<Y').fillet(2.4))
    skirt=skirt.union(arc)
    for side,outline,reach in (
        (-1,[(-132,80),(49,80),(49,55),(10,62),(-51,63),(-73,48),
             (-109,48),(-132,58)],100),
        (-1,[(-79,-13),(-78,50),(-60,61),(-60,-12)],102),
        (-1,[(-128,-95),(-129,-74),(-112,-61),(-105,-94)],100),
        (-1,[(-82,-97),(-74,-64),(-62,-69),(-54,-97)],103),
        (-1,[(35,-97),(39,-68),(50,-58),(57,-90)],102),
        (-1,[(155,-86),(157,-48),(178,-20),(178,-91)],101),
        (-1,[(36,-10),(121,-24),(164,-24),(176,-8),(174,1),
             (159,-12),(120,-13),(69,3),(37,5)],100),
        (1,[(-179,-88),(-179,-99),(165,-99),(181,-88),(171,-81),
            (121,-84),(84,-75),(-15,-85),(-87,-78)],101),
        (1,[(-184,-91),(-177,66),(-155,78),(-156,52),
            (-169,25),(-170,-48),(-152,-90)],100),
        (1,[(138,-88),(148,-61),(154,-8),(173,27),(178,-68),(167,-89)],99),
    ):
        skirt=skirt.union(cast_cheek(side,outline,90,reach,4,1.8))
    # The shelf edge runs almost parallel to the upper web. Keep the
    # edge crisp to avoid a sliver on STEP reimport through this crossing.
    shelf=[(-179,48),(-179,82),(-124,82),(-122,55),(-98,55),
           (-96,82),(112,82),(166,67),(166,45),(23,47),
           (-70,39),(-143,39)]
    skirt=skirt.union(cast_cheek(1,shelf,90,99.5,4,0))
    # Cast the timing-side return around the two gallery closures,
    # leaving their circular sealing lands on the original Y=-95 plane.
    cheek=cast_cheek(-1,[(-189,-3),(-187,65),(-164,52),(-165,6)],91,100,7,2)
    for x,_,z in OIL_PLUG_SEATS:
        cheek=cheek.cut(cyl(8,8,(x,-99,z),'y'))
    return skirt.union(cheek)


def cast_skirt(skirt):
    # Sink the skin BEFORE joining the webs, so that the entire bay
    # follows the web feet. The rear face retains 5 mm of iron and the
    # oil galleries above the front bay retain their original backing.
    for side,depth,outline in (
        (1,3,[(-170,-76),(151,-76),(151,46),(-170,46)]),
        (-1,2.5,[(-181,-73),(-123,-73),(-123,-9),(-163,-9),(-181,-27)]),
        (-1,2.5,[(-116,-72),(177,-72),(177,-17),(114,-17),(50,-6),(-116,-6)]),
    ):
        pocket=(cq.Workplane('XZ',origin=(0,side*97,0)).polyline(outline)
                .close().extrude(side*(2+depth)).edges('|Y').fillet(8)
                .edges('<Y' if side>0 else '>Y').fillet(2.2))
        skirt=skirt.cut(pocket)
    skirt=skirt_shoulders(skirt)
    for side,paths in ((1,MANIFOLD_WEBS),(-1,RADIATOR_WEBS)):
        for i,path in enumerate(paths):
            for a,b in zip(path,path[1:]):
                skirt=skirt.union(skirt_web(side,a,b,8 if i==0 else 6))

    # The flared roots vanish into the skirt. The spot faces retain the
    # accessory and transfer-box datums. Bore only after joining the webs.
    seats=[]
    for side,stations in ((1,[-162,-91,-12,74,145]),(-1,[-120,-68,4,46])):
        for i,x in enumerate(stations):
            for z in (-78,52 if i%2==0 else -11):
                seats.append((x,side,z,9))
    # The fourth junction (4,-42) carries the slanted dipstick guide.
    seats.extend((x,-1,z,11) for x,z in ((-56,-46),(119,-32),(166,-72)))
    holes=[]
    for x,side,z,r in seats:
        root=cq.Solid.makeCone(r+5.5,r-1,14,(x,side*90,z),(0,side,0))
        end=106.5 if r==9 else 109
        pad=cyl(r,end-94,(x,side*(end+94)/2,z),'y')
        pad=pad.edges('>Y' if side>0 else '<Y').fillet(1)
        skirt=skirt.union(pad.union(cq.Workplane(obj=root)))
        holes.append((cyl(4.3,12,(x,side*102,z),'y') if r==9 else
                      cyl(5,14,(x,-104,z),'y')).val())
    return skirt.cut(cq.Compound.makeCompound(holes))


def deck_windows():
    # Blind water-side cores in the deck. Keep the bore fire lands intact.
    for x in XS:
        for side in (-1,1):
            for dx in (-18,18):
                if x==XS[2] and side<0 and dx<0: continue  # oil drain
                yield (cq.Workplane('XY',origin=(x+dx,46*side,D-10))
                       .slot2D(20,6,-side*math.copysign(20,dx)).extrude(11))
    for x in MAIN_XS:
        for side in (-1,1):
            yield cyl(5.5,11,(x,side*32,D-4.5))
    for x in XS:
        for side in (-1,1):
            yield cyl(3.5,10,(x,side*54,D-4))
    # Recess at the central water return, clear of the head locating sleeve.
    yield cq.Workplane('XY',origin=(0,-59,D-8)).slot2D(40,5).extrude(9)

def filter_land():
    # Irregular machined gasket face. Lower edge wraps the return pad.
    outline=[(52,97),(61,108),(139,108),(149,98),(149,25),
             (119,2),(93,-6),(55,14)]
    face=cq.Workplane('XZ',origin=(0,-48,0)).polyline(outline).close().extrude(47)
    face=face.edges('|Y').fillet(7)
    # Raised upper part tapers back into the jacket.
    bevel=cq.Workplane('YZ',origin=(48,0,0)).polyline(
        [(-96,99),(-96,110),(-77,110)]).close().extrude(108)
    return face.cut(bevel).cut(box(110,48,96,(100,-63,35)))

def filter_ports(b):
    # The underside of the adapter seats flush. Retain the lands around
    # both gallery mouths and between the two independent circuits.
    for x,z,w,h in ((79,80,34,19),(121,80,34,19),(119,54,20,16),(86,54,23,12)):
        b=b.cut(box(w,4,h,(x,-94,z)).edges('|Y').fillet(4))
    for x,z in FILTER_FIXINGS:
        b=b.cut(cyl(5,2,(x,-95,z),'y'))
    # The pressed sheet nests in an estimated half-millimetre rebate.
    # The bosses and port lands still register on the original Y=-95 face.
    return b.cut(filter_holder_gasket())

def jacket_bands(b):
    # Join the barrel lands with long rounded strips. Keep the radial
    # lips at the centres of the barrels, including their existing bevels.
    for side,levels in ((1,(127,158,200)),(-1,(100,204))):
        for z in levels:
            strip=box(340,8,4.8,(0,side*50,z)).edges('|X').fillet(2)
            b=b.union(strip)
    # Vertical, rounded buttresses carry the head-bolt lands down to
    # scalloped roots. No extra marks or invented casting identifiers.
    for side in (-1,1):
        for x in MAIN_XS[1:-1]:
            b=b.union(cyl(8,112,(x,side*48,154)))
    for x,z in RADIATOR_POSTS:
        post=cyl(8.5,25,(x,-59,z),'y').edges('<Y').fillet(1.3)
        b=b.union(post).cut(cyl(4.1,15,(x,-65,z),'y'))
    # Narrow hose spigot on the gearbox side of the radiator face.
    stem=cyl(10,34,(130,-66,176),'y')
    stem=stem.union(cyl(11.5,4,(130,-79,176),'y').edges('%Circle').fillet(.8))
    b=b.union(stem).cut(cyl(7,37,(130,-67,176),'y'))
    return b

def jacket_takeoff(side):
    # Estimated service connection to the existing vertical deck drilling.
    return (CORE_SEATS[0 if side<0 else 1][0]+18,67,190)

def pump_inlet_casting(b):
    # Estimated return passage, clear of the first bore and the idler.
    # Cast the cross drillings into the web before opening the pump eye.
    for size,pos in [((13,110,14),(-182,-5,130)),((102,16,14),(-138,-49,130)),
                     ((15,16,37),(-94,-49,144))]:
        b=b.union(box(*size,pos).edges('|Z').fillet(3))
    for start,end in pump_return_cores():
        b=b.cut(gallery_drill(start,end,3.5))
    return b.cut(cyl(12,14,(-94,-56,162),'y'))

def pump_return_cores():
    return [((-182,55,130),(-182,-52,130)),
            ((-184,-49,130),(-92,-49,130)),
            ((-94,-49,128),(-94,-49,162))]

def local_water_cores(b):
    # Open pockets behind the pressed plugs and the drain. Each rises
    # to an actual slot in the top face. Maintain a dry cylinder wall.
    for x,y,z in CORE_SEATS:
        b=b.cut(cyl(3.4,4,(x,44,z),'y'))
        b=b.cut(gallery_drill((x,44,z),(x+18,44,z),2.25))
        b=b.cut(gallery_drill((x+18,44,z),(x+18,44,D-6),2.25))
    for side in (-1,1):
        x,y,z=jacket_takeoff(side)
        neck=cyl(7,20,(x,y-10,z),'y').edges('>Y').fillet(.8)
        b=b.union(neck).cut(gallery_drill((x,44,z),(x,y+1,z),3))
    x,_,z=DRAIN_SEAT
    b=b.cut(gallery_drill((x,-44,z),(x+18,-44,z),2))
    b=b.cut(gallery_drill((x+18,-44,z),(x+18,-44,D-6),2))
    return b


def jacket_detail(b):
    b=jacket_bands(b)
    # Radiator-side cast coolant neck and paired mounting ears.
    x,z=-94,162
    neck=cyl(26,34,(x,-63,z),'y').edges('<Y').fillet(1.5)
    for dx,dz in ((-6,-27),(6,27)):
        neck=neck.union(cyl(7,27,(x+dx,-66.5,z+dz),'y'))
        neck=neck.cut(cyl(3.2,18,(x+dx,-72,z+dz),'y'))
    b=b.union(neck).cut(cyl(19.5,32,(x,-66,z),'y'))
    b=b.cut(cyl(22,5,(x,-79,z),'y'))
    for side,x,z in [(-1,-158,177),(-1,-39,175),(-1,-12,112),
                     *((1,x,z) for x,z in MANIFOLD_POSTS)]:
        b=b.union(cyl(9,21,(x,side*56,z),'y').edges('%Circle').fillet(1))
        b=b.cut(cyl(4.2,15,(x,side*60,z),'y'))
    b=b.cut(cq.Compound.makeCompound([tool.val() for tool in deck_windows()]))
    return pump_inlet_casting(local_water_cores(filter_ports(b)))


def service_registers(b,galleries):
    for x,y,z in GEARBOX_SEATS:
        # Cast ears with an axial sleeve bore and tapered reinforcing webs.
        sign=1 if y>0 else -1
        ear=cyl(16,23,(x-11.5,y,z),'x').edges('<X').fillet(2)
        root=box(23,23,32,(x-11.5,sign*100,z))
        b=b.union(ear).union(root)
        for dz in (-11,11):
            brace=cq.Workplane('XY',origin=(0,0,z+dz-2.5)).polyline(
                [(144,sign*94),(177,sign*94),(177,sign*117)]).close().extrude(5)
            b=b.union(brace)
        b=b.cut(cyl(8,12,(x-5,y,z),'x')).cut(cyl(5.6,26,(x-11,y,z),'x'))
    for x,y,z in OIL_PLUG_SEATS:
        b=b.cut(cyl(3.5,5,(x,y+1.5,z),'y'))
        if galleries:
            b=b.cut(gallery_drill((x,-91,z),(-159,-91,z),2.5))
    x,y,z=DRAIN_SEAT
    y+=4
    b=b.union(cyl(11,5,(x,y-1.5,z),'y').edges('<Y').fillet(.8))
    b=b.cut(cyl(6,12,(x,y+1,z),'y'))
    for x,y,z in JET_SEATS:
        b=b.cut(cyl(4.1,10,(x,y,z+4)))
        if galleries:
            b=b.cut(gallery_drill((x,-91,38),(x,-91,83),1.3))
            b=b.cut(gallery_drill((x,-91,83),(x,y,83),1.3))
    if galleries:
        b=b.cut(gallery_drill((99,-91,38),(JET_SEATS[-1][0]+1,-91,38),2.5))
    return b

@cached_shape
def gearbox_dowel():
    return (cq.Workplane('YZ').circle(8).circle(5.6).extrude(22)
            .edges('%Circle').chamfer(.5).translate((-11,0,0)))

@cached_shape
def service_plug(drain):
    # Axis +Y into the casting. Shoulder and recessed internal hex.
    r,h=(6,9) if drain else (3.5,3.5)
    q=cyl(r,h,(0,h/2,0),'y').edges('>Y').chamfer(.45)
    q=q.union(cyl(r+2,1,(0,-.5,0),'y'))
    q=q.union(cyl(r+1.5,3,(0,-2.5,0),'y').edges('<Y').chamfer(.45))
    if drain:
        # Captive sealing lip and external hex above the washer.
        hexagon=cq.Workplane('XZ',origin=(0,-3,0)).polygon(6,15).extrude(4)
        q=q.union(hexagon.edges('<Y').chamfer(.45))
        q=q.cut(cyl(2,1.2,(0,-7,0),'y'))
    else:
        q=q.cut(cq.Workplane('XZ').polygon(6,r*1.3).extrude(4).translate((0,-1,0)))
        q=q.cut(cyl(2.45,.55,(0,-4,0),'y'))
    # Turned thread runout immediately behind the shoulder.
    relief=cyl(r+.1,.65,(0,.75,0),'y').cut(cyl(r-.45,1,(0,.75,0),'y'))
    return q.cut(relief)

@cached_shape
def thrust_half(positive,upper):
    # Grooves face the rotating cheek, flat backs seat on main bearing 3.
    x=M['saddle_width']/2
    q=cyl(34.5,1.85,(x+.925,0,0),'x').cut(cyl(27.15,4,(x+1,0,0),'x'))
    q=q.intersect(box(4,72,35,(x+1,0,17.55)))
    for angle in (-45,45):
        q=q.cut(box(.6,2.2,11,(x+1.9,0,31)).rotate((0,0,0),(1,0,0),angle))
    if not upper: q=q.mirror('XY')
    return q if positive else q.mirror('YZ')

def jet_path():
    # Stay between the rod beam and web, above the swept big end.
    # A tangent bend aims the outlet up and in towards the piston crown.
    a=cq.Vector(0,3,-3)
    def arc(deg):
        t=math.radians(deg)
        return cq.Vector(0,15+5*math.sin(t),2-5*math.cos(t))
    return cq.Wire.assembleEdges([cq.Edge.makeLine(a,arc(0)),
                                cq.Edge.makeThreePointArc(arc(0),arc(22.5),arc(45))])

@cached_shape
def piston_jet():
    # Hollow banjo eye and continuous bent tube terminating below the skirt.
    eye=cyl(7,6,(0,0,-3)).edges('%Circle').fillet(.45)
    path=jet_path()
    a=path.startPoint()
    plane=cq.Plane(origin=a,normal=(0,1,0))
    def pipe(r):
        return cq.Workplane(plane).circle(r).sweep(path)
    q=eye.union(pipe(1.5)).cut(pipe(.85))
    return q.cut(cyl(4.1,9,(0,0,-3)))

@cached_shape
def jet_pressure_valve():
    # Retaining screw, axial drilling and annular cross-feed at the eye.
    q=cyl(4,14,(0,0,1)).edges('>Z').chamfer(.5)
    q=q.cut(cyl(5,2.4,(0,0,-3)).cut(cyl(3,3,(0,0,-3))))
    q=q.union(cyl(6.5,1,(0,0,-6.5)))
    q=q.union(cq.Workplane('XY').polygon(6,12).extrude(4).translate((0,0,-11)))
    # Stepped seat in the open position. The ball and spring are separate
    # inspection solids, without a simulated pressure response.
    q=q.cut(cyl(2.25,8,(0,0,-.5)))
    q=q.cut(cyl(1.25,13,(0,0,2))).cut(cyl(.8,10,(0,0,-3),'y'))
    return q.cut(cyl(2,.65,(0,0,-11)))

@cached_shape
def jet_ball():
    return cq.Workplane('XY').sphere(1.65).translate((0,0,1.65))

@cached_shape
def jet_spring():
    # Short open helix with integral end seats against ball and screw.
    path=cq.Wire.makeHelix(.9,3.6,1.45)
    wire=cq.Workplane('XZ').center(1.45,0).circle(.17).sweep(path,isFrenet=True)
    q=wire.translate((0,0,-4.05))
    q=q.union(cyl(1.85,.55,(0,0,-4.225)))
    return q.union(cyl(1.8,.55,(0,0,-.275)))


def block_registers(b):
    for sign in (-1,1):
        b=b.cut(cover_blank(7,sign*(FLANGE_SEAT+3.5),.2))
        for y,z in FLANGE_FIXINGS:
            b=b.cut(cyl(3.1,4,(sign*(FLANGE_SEAT-1),y,z),'x'))
    for x,y,z in CORE_SEATS:
        b=b.cut(cyl(14,13,(x,y+1,z),'y'))
    for y,z in UPPER_SEATS:
        # Estimated pilot recesses, not nominal fastener diameters.
        b=b.cut(cyl(6,18,end_point(8,y,z),'x'))
    for x,y,z in HEAD_DOWELS:
        b=b.cut(cyl(7,9,(x,y,z-3.5)))
    return b

@cached_shape
def core_plug():
    # Pressed cup with a rounded base and rolled outer edge, open to +Y.
    q=cyl(14,5,(0,-3,0),'y').edges('<Y').fillet(1.1)
    tool=cyl(12.65,5,(0,-1.7,0),'y').edges('<Y').fillet(.8)
    cup=q.cut(tool).edges('>Y').fillet(.28)
    # Stamped circular stiffening bead and a shallow dished central panel.
    bead=cyl(10,.7,(0,-4,0),'y').cut(cyl(8,2,(0,-4,0),'y'))
    cup=cup.union(bead.edges('>Y').fillet(.28))
    return cup.cut(cyl(6.8,1,(0,-4,0),'y').edges('<Y').fillet(.35))

@cached_shape
def head_dowel():
    q=(cq.Workplane('XY').circle(7).circle(5.55).extrude(15)
       .edges('%Circle').chamfer(.32).translate((0,0,-8)))
    # Rolled locating bush with a longitudinal expansion gap.
    return q.cut(box(.65,4,17,(0,6,-.5)))

@cached_shape
def crank_seal(rear):
    # Two flexible lips and a recessed face. Leave running clearance in
    # place of radial elastomer interference in the rigid collision model.
    r=S['crank_model']['flange_radius' if rear else 'nose_radius']
    a=FLANGE_SEAT-.75
    profile=[(0,.12),(.75,.12),(2.4,1.5),(4,.12),(4.5,.12),(6.4,1.5),
             (6.4,2.4),(3.2,3),(3.2,4.7),(6.4,4.7),(6.4,6.7),(6.1,7),
             (.3,7),(0,6.7)]
    sign=1 if rear else -1
    return cq.Workplane('XY').polyline([(sign*(a+x),r+y) for x,y in profile]).close().revolve(360,(0,0),(1,0))

@cached_shape
def sealing_flange(rear):
    # Fully recessed cover clears the existing timing wheel at X=-199.5.
    r=S['crank_model']['flange_radius' if rear else 'nose_radius']+7
    q=cover_blank(6,END_FACE-3).edges('>X').fillet(1)
    q=q.union(cyl(r+5,2,(FLANGE_SEAT,0,0),'x'))
    # Open cast reliefs retain a perimeter rail, central boss and radial webs.
    pad=cover_blank(3,END_FACE-.6)
    pad=pad.intersect(box(4,159,149,(END_FACE,0,0)).edges('|X').fillet(21))
    pad=pad.cut(cyl(r+5,6,(END_FACE,0,0),'x'))
    for angle in (0,45,90,135):
        pad=pad.cut(box(6,240,5,(END_FACE,0,0)).rotate((0,0,0),(1,0,0),angle))
    for y,z in FLANGE_FIXINGS:
        pad=pad.cut(cyl(10,6,(END_FACE,y,z),'x'))
    if rear:
        pad=pad.cut(box(6,34,32,(END_FACE,-69,0)))
    q=q.cut(pad).cut(cyl(r,10,(END_FACE-3,0,0),'x'))
    for y,z in FLANGE_FIXINGS:
        # Integral representation of recessed heads and short locating shanks.
        q=q.union(cyl(3,3,(FLANGE_SEAT-1.5,y,z),'x'))
        q=q.cut(cyl(7,4,(END_FACE-1,y,z),'x'))
        head=cyl(5.6,2.8,(END_FACE-1.6,y,z),'x').edges('>X').fillet(.5)
        socket=cq.Workplane('YZ').polygon(6,6).extrude(3).translate((END_FACE-2.2,y,z))
        q=q.union(head).cut(socket)
    if rear:
        return q.cut(cyl(2.6,5,(END_FACE-1.5,-68,10),'x'))
    return q.mirror('YZ')

@cached_shape
def crank_encoder():
    # Stamped carrier with an indexing aperture and a separate smooth
    # magnetic track. Magnetic poles are not physical cut teeth.
    r=S['crank_model']['flange_radius']
    profile=[(0,0),(4.2,0),(4.2,2.7),(4,2.9),(2.2,2.9),(1.6,3.5),
             (1.6,8),(2.1,8.5),(4.2,8.5),(4.2,9.7),(0,9.7)]
    q=cq.Workplane('XY').polyline([(END_FACE+.3+x,r+y) for x,y in profile]).close().revolve(360,(0,0),(1,0))
    q=q.cut(cyl(1.5,4,(END_FACE+1.5,51.5,0),'x'))
    return q.cut(cyl(1.85,.6,(END_FACE+1.9,51.5,0),'x'))

@cached_shape
def magnetic_track():
    x=FLYWHEEL_FACE-.5
    band=cyl(56,4,(x-2,0,0),'x').cut(cyl(54.7,5,(x-2,0,0),'x'))
    return band.edges('%Circle').chamfer(.16)

@cached_shape
def engine_speed_sender():
    # Radial pickup, fixing lug and keyed connector on the gearbox end.
    x=END_FACE+2.25
    q=box(4.5,23,12,(x,-68.5,0)).edges('|Y').fillet(1)
    q=q.union(cyl(6,4.5,(x,-68,10),'x')).union(box(4.5,12,6,(x,-68,6)))
    q=q.union(cyl(2.5,3,(END_FACE-1.5,-68,10),'x'))
    q=q.cut(cyl(3,2,(END_FACE+4,-68,10),'x'))
    q=q.union(box(13,22,19,(END_FACE+6.5,-91,0)).edges('|Y').fillet(3))
    q=q.cut(box(9,16,15,(END_FACE+6.5,-96,0)).edges('|Y').fillet(2))
    for z in (-4,0,4):
        q=q.union(box(1,10,1.4,(END_FACE+6.5,-93,z)))
    return q.union(box(3,7,5,(END_FACE+13,-94,0)))

def flywheel_profile(points):
    return (cq.Workplane('XY').polyline([(FLYWHEEL_FACE+x,r) for x,r in points])
            .close().revolve(360,(0,0),(1,0)))

@cached_shape
def flywheel_primary():
    # Relieved back clears G28 and both projecting gearbox sleeves.
    q=flywheel_profile([(0,14),(0,43),(1,44),(12,49),(12,129),(14,131),
                        (16,131),(16,137),(28,137),(28,134),(34,134),
                        (35,133),(35,128),(29,126),(29,59),(32,58),
                        (32,49),(27,45),(14,45),(14,14)])
    for y,z in flange_centres():
        q=q.cut(cyl(7.1,1.2,(FLYWHEEL_FACE,y,z),'x'))
        q=q.cut(cyl(5.25,16,(FLYWHEEL_FACE+7,y,z),'x'))
    for i in range(12):
        a=math.radians(15+i*30)
        q=q.cut(cyl(5,5,(FLYWHEEL_FACE+13,118*math.cos(a),118*math.sin(a)),'x'))
    # Turned concentric steps behind the pressed outer drum.
    for r in (65,104):
        q=q.cut(flywheel_profile([(11,r),(13,r),(13.6,r+1),(13,r+2),(11,r+2)]))
    return q

@cached_shape
def starter_ring():
    # Estimated trapezoidal starter teeth, built in one closed contour.
    points=[]
    n=132
    for i in range(n):
        for step,r in ((-.32,140),(-.18,144),(.18,144),(.32,140)):
            a=2*math.pi*(i+step)/n
            points.append((r*math.cos(a),r*math.sin(a)))
    return (cq.Workplane('YZ',origin=(FLYWHEEL_FACE+16,0,0)).polyline(points)
            .close().moveTo(0,0).circle(137).extrude(12))

@cached_shape
def flywheel_secondary():
    q=flywheel_profile([(32,46),(32,59),(36,64),(36,131),(37,132),
                        (50,132),(51,131),(51,121),(52,120),(52,76),
                        (51,75),(47,75),(47,49),(46,46)])
    for i in range(6):
        for offset,r,rad,depth in ((0,3.5,126,20),(15,6,61,18)):
            a=math.radians(60*i+offset)
            q=q.cut(cyl(r,depth,(FLYWHEEL_FACE+42,rad*math.cos(a),rad*math.sin(a)),'x'))
        a=math.radians(60*i+15)
        q=q.cut(cyl(7.5,2,(FLYWHEEL_FACE+47,61*math.cos(a),61*math.sin(a)),'x'))
        if i%2==0:
            a=math.radians(60*i+30)
            q=q.union(cyl(3,7,(FLYWHEEL_FACE+53,126*math.cos(a),126*math.sin(a)),'x').edges('>X').chamfer(.6))
    q=q.cut(flywheel_profile([(50.6,120.5),(51.7,120.5),(51.7,121.8),(50.6,121.8)]))
    return q

@cached_shape
def flywheel_bolt():
    q=cyl(4.9,25,(1.5,0,0),'x').edges('<X').chamfer(.7)
    q=q.union(cyl(9,1.6,(14.8,0,0),'x'))
    q=q.union(cyl(8,7,(19,0,0),'x').edges('>X').fillet(.6))
    points=[((5 if i%2==0 else 3.8)*math.cos(math.pi*i/12),
             (5 if i%2==0 else 3.8)*math.sin(math.pi*i/12)) for i in range(24)]
    drive=cq.Workplane('YZ',origin=(17,0,0)).polyline(points).close().extrude(6)
    return q.cut(drive).translate((FLYWHEEL_FACE,FLYWHEEL_PCD/2,0))

# Octavia 1Z 02Q 4x4. Estimated from the owner's five views, in mm.
# +X is outboard. All cast features are referenced to the crank or axle.
Q_AXLE=(200,-32)
Q_JOINT=END_FACE+116
Q_FLANGE_SEAT=Q_JOINT+73
Q_FLANGE_LENGTH=103.5  # left face X=418.5, 486 mm to the wheel stub tip
Q_START_BOLTS=((-142,94),(-186,14))
Q_EARS=((126,140),(-17,184),*Q_START_BOLTS,
        (-142,-105),(-35,-170),(73,-160),(146,-94))
# N34-11723, position 5. Estimated bottom pair registered to the two
# lower pan pads. Leave room for the vertical sockets on the end towers.
PAN_BELL_SEATS=Q_EARS[5:7]
PAN_BELL_DEPTH=40
Q_START=(-166,52)
Q_ANGLE_LUGS=((70,59),(7,75),(57,-64),(-27,-74))

def q_join(parts):
    solid=parts[0].val().fuse(*(p.val() for p in parts[1:]))
    return cq.Workplane('XY').newObject([solid]).clean()

def q_axial(a,b,r,y=0,z=0):
    return cyl(r,b-a,((a+b)/2,y,z),'x')

def q_taper(a,b,r,s,y=0,z=0):
    return (cq.Workplane('YZ',origin=(a,y,z)).circle(r)
            .workplane(offset=b-a).circle(s).loft())

def q_spokes(a,b,y,z,inner,outer,count,phase=0):
    rib=box(b-a,outer-inner,4.4,((b+a)/2,y+(inner+outer)/2,z)).edges('|Y and <X').fillet(1.4)
    return [rib.rotate((0,y,z),(1,y,z),phase+360*i/count) for i in range(count)]

def q_web(a,b,p,t,w):
    y,z=p
    dy,dz=t[0]-y,t[1]-z
    return (box(b-a,math.hypot(dy,dz),w,((a+b)/2,math.hypot(dy,dz)/2,0))
            .rotate((0,0,0),(1,0,0),math.degrees(math.atan2(dz,dy))).translate((0,y,z)))

# S13-0540/0541, S34-0879 and N34-11723. Estimated sheet gauges and
# edge profiles in the common BMM YZ frame, not manufacturing dimensions.
Q_PLATE = .5
Q_SHIELD = .7
SHIELD_FIXING = (120, -99)


def sheet_profile(points, start, gauge, radius):
    return (cq.Workplane('YZ', origin=(start, 0, 0)).polyline(points).close()
            .extrude(gauge).edges('|X').fillet(radius))


@lru_cache(maxsize=1)
def q_intermediate_plate():
    """Stationary separator on the engine side of the rotating flywheel."""
    x = END_FACE
    # The scallop on the gearbox side admits the starter. The opposite
    # face is continuous sheet in front of the pinion and ring gear.
    blank = (cq.Workplane('YZ', origin=(x, 0, 0))
             .moveTo(-202, 42).threePointArc((-200, 70), (-177, 89))
             .lineTo(-155, 104).lineTo(-124, 119)
             .threePointArc((-74, 150), (-34, 161))
             .lineTo(-28, 189).lineTo(-11, 197)
             .lineTo(132, 151).lineTo(141, 137).lineTo(121, 104)
             .threePointArc((149, 60), (161, 14))
             .lineTo(164, -42).lineTo(157, -101).lineTo(105, -127)
             .lineTo(82, -171).lineTo(68, -174).lineTo(46, -157)
             .lineTo(-23, -168).lineTo(-34, -183).lineTo(-48, -179)
             .lineTo(-64, -151).lineTo(-149, -116).lineTo(-166, -65)
             .lineTo(-181, -7).lineTo(-200, 6).close().extrude(Q_PLATE)
             .edges('|X').fillet(6))
    # Follow the rear seal carrier with a 5 mm land. Only the G28
    # connector needs to project beyond that window, above the pan.
    opening = cover_blank(2, x, gap=-5)
    connector = box(2, 30.5, 19.6, (x,-87,0)).edges('|X').fillet(.6)
    blank = blank.cut(opening.union(connector))
    top = [(-11,111),(14,87),(68,108),(80,134),(-9,162)]
    # A separate removable guard closes only the differential-side port.
    port = [(103,-14),(124,-19),(141,-35),(129,-63),(110,-86),(101,-77)]
    for points, r in [(top,7),(port,4)]:
        blank = blank.cut(sheet_profile(points, x-1, 2, r))
    holes = [(y,z,5.5 if (y,z) in PAN_BELL_SEATS else 7) for y,z in Q_EARS]
    holes += [(y,z,8.15) for _,y,z in GEARBOX_SEATS]
    holes.append((*SHIELD_FIXING, 3.4))
    drills = [q_axial(x-1,x+2,r,y,z).val() for y,z,r in holes]
    return blank.cut(cq.Compound.makeCompound(drills))


@lru_cache(maxsize=1)
def q_flywheel_shield():
    """Small stamped guard with captive representation of the M6 screw."""
    x = END_FACE
    y, z = SHIELD_FIXING
    edge = [(98,-8),(127,-10),(151,-30),(135,-67),(129,-103),
            (116,-111),(97,-83)]
    emboss = [(105,-31),(122,-29),(134,-40),(118,-76),(105,-72)]
    inside = [(108,-34),(121,-32),(130,-41),(116,-72),(108,-70)]
    guard = sheet_profile(edge, x-Q_SHIELD, Q_SHIELD, 5)
    crown = sheet_profile(emboss, x-1.9, 1.4, 4).edges('<X').fillet(.7)
    guard = guard.union(crown).cut(sheet_profile(inside, x-1.2, 2, 3))
    face = x-Q_SHIELD
    head = (cq.Workplane('YZ', origin=(face-4,y,z)).polygon(6,11.55)
            .extrude(3.4).edges('<X').chamfer(.45))
    return q_join([guard, head, q_axial(face-.8,face,6.6,y,z),
                   q_axial(face-.5,face+8,2.9,y,z)])


@lru_cache(maxsize=1)
def q_bell():
    a,b=END_FACE,Q_JOINT
    y,z=Q_AXLE
    # Cast skirt, joint lands, differential bulge and starter pocket.
    walls=[q_taper(a,b,159,148),q_axial(a,a+10,165),
           q_axial(b-9,b,153),q_taper(a+20,b,89,73,y,z),
           q_axial(b-9,b,79,y,z),q_axial(a,a+96,40,*Q_START),
           q_axial(a+86,a+96,44,*Q_START)]
    for u,v in Q_EARS:
        walls.extend([q_axial(a,a+24,14,u,v),
                      q_web(a,a+10,(u,v),(.8*u,.8*v),23)])
    for u,v in PAN_BELL_SEATS:
        walls.append(q_axial(a+22,a+PAN_BELL_DEPTH,12,u,v))
        walls.append(q_web(a+9,a+PAN_BELL_DEPTH-3,(u,v),(.87*u,.87*v),6))
    walls.append(q_web(a,a+11,Q_EARS[0],Q_EARS[1],10))
    for u in (28,73,114):
        walls.append(q_web(a,a+10,(u,179-.306*u),(.76*u,104),5))
    for u,v in Q_START_BOLTS:
        walls.append(q_axial(a+6,a+96,11,u,v))
    # Long cast beads fade into the two parting lands.
    for angle in (55,79,108,176,198,225,252,278,305):
        bead=q_taper(a+8,b-6,7,6,157,0).rotate((a+8,157,0),(a+8,157,1),-5)
        walls.append(bead.rotate((0,0,0),(1,0,0),angle))
    walls.append(cyl(12,19,(278,-166,95)))
    shell=q_join(walls)
    # Hollow engine side. Keep the entire ring-gear sweep unobstructed.
    # Leave the pressure-plate sweep and the CSC seat clear.
    pads=[q_axial(a+102,b,37),
          q_axial(a+96,b,42,67,49),q_axial(a+96,b,34,46,-58),
          oil_ring(180,169,6,(a+99,0,0),'x')]
    pads.extend(q_spokes(a+96,a+103,0,0,43,150,14,6))
    # A single through tool per starter axis. Overlapping cutters in a
    # compound used to leave a 1 mm membrane inside each stepped hole.
    drills=[q_axial(a-1,a+28,7,*p) for p in Q_EARS
            if p not in PAN_BELL_SEATS and p not in Q_START_BOLTS]
    drills.extend(q_axial(a-1,a+PAN_BELL_DEPTH+1,5.5,*p) for p in PAN_BELL_SEATS)
    drills.extend(q_axial(a-1,a+98,6.3,*p) for p in Q_START_BOLTS)
    drills.append(q_axial(a-1,a+10,3.1,*SHIELD_FIXING))
    seats=[]
    for _,u,v in GEARBOX_SEATS:
        seats.extend([q_axial(a,a+12,13,u,v),q_web(a,a+12,(u,v),(u-18,102) if u<0 else (1.31*u,1.31*v),21)])
        drills.append(q_axial(a-1,a+14,8.15,u,v))
    # Bevel drive mounting face, with stepped register and four drilled lugs.
    diff=[q_axial(a+4,a+25,43,y,z),q_axial(a,a+8,34,y,z),
                 oil_ring(145,136,11,(a+16,y,z),"x")]
    diff.extend(q_spokes(a+10,a+23,y,z,39,87,12))
    for dy,dz in Q_ANGLE_LUGS:
        diff.append(q_axial(a+5,a+43,11,y+dy,z+dz))
        drills.append(q_axial(a+3,a+46,5.5,y+dy,z+dz))
    drills.extend([q_axial(a-2,a+44,22,y,z),q_axial(a+64,b+1,14)])
    shell=q_join([shell]+diff).cut(q_axial(a-2,a+102,146))
    casting=q_join([shell]+pads+seats).cut(q_axial(a-2,a+98,33,*Q_START))
    casting=casting.cut(q_axial(a+96,b+1,40,*Q_START))
    body=casting.cut(cq.Compound.makeCompound([p.val() for p in drills]))
    # Allow for the sheet in the clutch flange without moving the shaft,
    # bevel-drive pilot, starter mounting face or gearbox split.
    body=body.cut(box(3,420,450,(a+Q_PLATE-1.5,-45,0)))
    return transaxle.hollow_bell(sys.modules[__name__], body)

Q_END=Q_JOINT+130
Q_LOBES=((-52,-18,52),(28,17,62),(0,-69,48))

def q_bolt(a,y,z):
    return (cq.Workplane('YZ',origin=(a,y,z)).polygon(6,15).extrude(7)
            .edges('>X').chamfer(.8))

@lru_cache(maxsize=1)
def q_case():
    a,b=Q_JOINT,Q_END
    y,z=Q_AXLE
    cast=[q_axial(a,a+8,153),q_taper(a+4,b,141,96),
          q_axial(a,a+8,79,y,z),q_taper(a+5,a+63,74,62,y,z),
          q_axial(a+60,a+73,48,y,z),
          box(49,102,78,(a+30,141,-33)).edges('|Y').fillet(15)]
    for u,v,r in Q_LOBES:
        cast.append(q_taper(a+35,b,r+14,r+3,u,v))
    for i in range(12):
        theta=math.radians(15+i*30)
        u,v=145*math.cos(theta),145*math.sin(theta)
        cast.extend([q_axial(a,a+24,10,u,v),q_bolt(a+24,u,v)])
        rib=(cq.Workplane('XY',origin=(0,0,-2.5))
             .polyline([(a+6,105),(a+6,151),(a+26,147),(b-5,95),(b-5,75)])
             .close().extrude(5))
        cast.append(rib.rotate((0,0,0),(1,0,0),15+i*30))
    for i in range(-3,4):
        u,v=y+70*math.cos(i*.49),z+70*math.sin(i*.49)
        cast.extend([q_axial(a,a+37,9,u,v),q_bolt(a+37,u,v)])
    # Machined pads for the mount and selector.
    cast.extend([box(55,127,59,(b-27.5,23,94.5)).edges('|Z').fillet(10),
                 cyl(30,59,(369,-9,116.5))])
    # A local casting scallop continues the bellhousing starter seat.
    # Keep the estimated disengaged motor clear of the 02Q joint flange.
    body=q_join(cast).cut(q_axial(a-1,a+85,40,*Q_START))
    return transaxle.hollow_case(sys.modules[__name__], body)

@cached_shape
def q_cover():
    a=Q_END
    lobes=[]
    for i,(y,z,r) in enumerate(Q_LOBES):
        tip=a+(48,33,28)[i]
        lobes.extend([q_axial(a,a+6,r+3,y,z),
                      q_axial(a,tip,r,y,z).edges('>X').fillet(9)])
        if i:
            lobes.append(q_axial(tip-6,tip+9,r*.62,y,z).edges('>X').fillet(9))
            lobes.append(oil_ring(2*r-11,2*r-21,8,(tip,y,z),'x'))
            lobes.extend(q_spokes(tip-6,tip+5,y,z,r*.56,r-6,10,5))
    for y,z in ((-37,60),(-80,-71),(-41,-115),(23,-29),(85,40)):
        lobes.append(q_axial(a,a+39,12,y,z).edges('>X').fillet(2))
    lobes.extend([q_web(a,a+24,(-40,-114),(0,-73),14),
                  q_web(a,a+28,(-79,-71),(-45,-28),16),
                  q_web(a,a+24,(-37,60),(18,21),17),
                  q_web(a,a+24,(-37,60),(-52,-16),15),
                  q_axial(a+38,a+51,49,-52,-18)])
    q=q_join(lobes).cut(q_axial(a+45,a+54,42,-52,-18))
    for y,z in ((-37,60),(-41,-115),(23,-29),(85,40)):
        q=q.cut(q_axial(a+24,a+42,4.8,y,z))
    return q

@cached_shape
def q_flange():
    a=Q_FLANGE_SEAT
    y,z=Q_AXLE
    length=Q_JOINT+Q_FLANGE_LENGTH-a
    profile=[(0,11),(0,30),(length-16,30),(length-9,front_drive.FLANGE_RADIUS),
             (length,front_drive.FLANGE_RADIUS),(length,39),(length-9,35),(16,22),(16,11)]
    q=(cq.Workplane('XY').polyline(profile).close().revolve(360,(0,0),(1,0))
       .translate((a,y,z)))
    for i in range(6):
        q=q.cut(q_axial(a+length-16,a+length+1,4.4,y+45*math.cos(i*math.pi/3),z+45*math.sin(i*math.pi/3)))
    return q

@cached_shape
def q_mount():
    outline=[(399,-35),(461,-25),(469,77),(438,115),(403,90)]
    bracket=(cq.Workplane('XY',origin=(0,0,124)).polyline(outline).close()
             .extrude(32).edges('|Z').fillet(9).edges('>Z').fillet(3))
    for x,y in ((449,-8),(421,33),(451,66)):
        bracket=bracket.union(cyl(13,5,(x,y,156))).cut(cyl(6,43,(x,y,141)))
    for x,y in ((413,-20),(422,83)):
        bracket=bracket.union(cyl(12,4,(x,y,156)))
        bracket=bracket.union(cq.Workplane('XY',origin=(x,y,158)).polygon(6,18).extrude(7))
    return bracket.cut(q_axial(395,475,8,11,139))

@cached_shape
def q_selector():
    # Two cable pins and counterweight on the external shift turret.
    plate=(cq.Workplane('XY',origin=(0,0,166))
           .polyline([(351,-51),(394,-78),(393,-10),(382,14),(358,3)])
           .close().extrude(8).edges('|Z').fillet(4))
    return q_join([cyl(24,8,(369,-9,150)),cyl(14,23,(369,-9,163)),plate,
                   cyl(8,10,(369,-9,175)),cyl(6,8,(386,-65,176)),
                   cyl(3.5,26,(386,-65,189)),
                   box(11,43,16,(387,14,161)).edges('|Z').fillet(3),
                   box(9,17,48,(387,31,179)).edges('|X').fillet(5),
                   cyl(4,23,(387,23,195),'y')])

@cached_shape
def q_bleeder():
    return q_join([cyl(8,18,(278,-166,113.5)),q_axial(255,305,8,-166,122),
                   q_axial(260,269,10,-166,122),q_axial(287,299,10,-166,122),
                   cyl(5,25,(278,-166,138)),cyl(7,7,(278,-166,143)),
                   cyl(3,9,(278,-166,151))])

# Transverse bevel drive. Estimated exterior on the existing differential
# axis. The front output passes through the casting towards negative X.
Q_PROP_X=64
Q_PROP_FACE=356
Q_RIGHT_FACE=-133.5  # 601 mm to the right wheel stub tip, see Octavia 4x4 datums
Q_SUPPORT_X=74
Q_SUPPORT_Z=(-11,-78)

@lru_cache(maxsize=1)
def q_angle():
    y,z=Q_AXLE
    a=END_FACE
    # Cast barrel with bearing cover, taper to the right output seal and
    # a reduced input neck under the compressor outlet.
    walls=[q_taper(21,107,70,64,y,z),q_axial(15,27,73,y,z),
           q_taper(8,31,40,59,y,z),q_axial(6,18,38,y,z),
           q_axial(102,114,66,y,z),q_taper(110,119,64,36,y,z),
           q_axial(116,a-8,36,y,z),q_axial(a-10,a-3,70,y,z),
           q_axial(a-8,a,33,y,z)]
    walls.extend(q_spokes(11,22,y,z,38,69,10,18))
    walls.extend(q_spokes(a-13,a-6,y,z,35,66,10,9))
    for i in range(10):
        theta=math.radians(18+36*i)
        u,v=y+67*math.cos(theta),z+67*math.sin(theta)
        walls.extend([q_axial(10,36,8,u,v),q_bolt(4,u,v)])
    # Parallel cast ribs and fill boss.
    for angle in (35,75,115,235,275,315):
        rib=box(84,9,4,(65,y+66,z)).edges('|X').fillet(1.5)
        walls.append(rib.rotate((0,y,z),(1,y,z),angle))
    walls.append(cyl(12,20,(78,y,z+65)))
    # Thin lugs reach the four recessed seats of the 02Q bell.
    drills=[q_axial(4,a+1,22,y,z),cyl(7,10,(78,y,z+74))]
    for dy,dz in Q_ANGLE_LUGS:
        u,v=y+dy,z+dz
        walls.extend([q_web(a-12,a-5,(y+.58*dy,z+.58*dz),(u,v),19),
                      q_axial(a-15,a+5,11,u,v)])
        drills.append(q_axial(a-17,a+7,5.5,u,v))
    # Longitudinal pinion snout, rear seal land and axial ribs.
    x=Q_PROP_X
    snout=q_taper(231,303,53,34).rotate((0,0,0),(0,0,1),90).translate((x,0,z))
    walls.extend([snout,cyl(42,10,(x,293,z),'y'),cyl(34,20,(x,305,z),'y'),
                  cyl(36,5,(x,312.5,z),'y')])
    for i in range(6):
        rib=box(5,53,13,(x,271,z+39)).edges('|Y').fillet(1)
        walls.append(rib.rotate((x,0,z),(x,1,z),i*60))
    drills.append(cyl(20,25,(x,306,z),'y'))
    for h in Q_SUPPORT_Z:
        walls.append(cyl(11,46,(Q_SUPPORT_X,144.5,h),'y'))
        drills.append(cyl(4.3,16,(Q_SUPPORT_X,128.5,h),'y'))
    body=q_join(walls).cut(cq.Compound.makeCompound([d.val() for d in drills]))
    return transaxle.hollow_angle(sys.modules[__name__], body)

@cached_shape
def q_right_drive():
    y,z=Q_AXLE
    a=Q_RIGHT_FACE
    q=q_join([q_axial(a,a+10,front_drive.FLANGE_RADIUS,y,z),q_taper(a+8,a+26,49,26,y,z),
              q_axial(a+24,a+33,26,y,z),q_axial(a+30,-8,18,y,z),
              q_taper(-20,-8,18,30,y,z),q_axial(-9,6,30,y,z),q_axial(0,5,34,y,z)])
    q=q.cut(q_axial(a-1,a+12,37,y,z)).cut(q_axial(a,7,11,y,z))
    for cy,cz in cv_holes():
        q=q.cut(q_axial(a-1,a+24,4.4,cy,cz))
    return q

@cached_shape
def q_prop_drive():
    x,z=Q_PROP_X,Q_AXLE[1]
    a=Q_PROP_FACE
    q=cyl(26,a-315,(x,(a+315)/2,z),'y').union(cyl(32,8,(x,325,z),'y'))
    for i in range(3):
        arm=box(46,13,28,(x+21,a-6.5,z)).edges('|Y and >X').fillet(12)
        arm=arm.cut(cyl(5.5,17,(x+32,a-6.5,z),'y'))
        q=q.union(arm.rotate((x,0,z),(x,1,z),120*i))
    return q.cut(cyl(12,14,(x,a-6,z),'y'))

@cached_shape
def q_angle_support():
    # Bridge the engine pads and bevel-drive seats on the DPF layout.
    x=Q_SUPPORT_X
    q=box(16,9,67,(x,114,-44.5)).edges('|Z').fillet(2)
    for z in Q_SUPPORT_Z:
        q=q.union(cyl(10,15,(x,114,z),'y')).cut(cyl(4.4,17,(x,114,z),'y'))
    return q


# Front CV interfaces, shared with front_drive. Dimensions in mm.
HUB_DROP=45
CV_TEETH=36

def cv_holes():
    for i in range(6):
        angle=math.radians(30+60*i)
        yield Q_AXLE[0]+45*math.cos(angle), Q_AXLE[1]+45*math.sin(angle)

def cv_band(radius,width):
    strap=oil_ring(2*radius+2.4,2*radius,width,(0,0,0),'x')
    ear=box(width,9,4,(0,0,radius+2)).edges('|X').fillet(1)
    return strap.union(ear).cut(box(width+1,5,1.5,(0,0,radius+2.4)))

def cv_screw():
    # Captive spline socket fixing. Origin on the inner joint back face.
    q=q_axial(0,52,4).edges('>X').chamfer(.6)
    q=q.union(q_axial(-8,0,6.3).edges('<X').chamfer(.65))
    q=q.union(q_axial(-1.6,0,7.5))
    socket=cq.Workplane('YZ',origin=(-9,0,0)).rect(5.5,5.5).extrude(6)
    for a in (0,30,60):
        q=q.cut(socket.rotate((0,0,0),(1,0,0),a))
    return q


@cached_shape
def pipe_seat(i):
    # Estimated cast bosses on the outside of the bell only.
    x,y,z=HOT_EYES[i]
    if i==1:
        seat=cyl(11,64,(x,y,z-42)).cut(cyl(4.2,16,(x,y,z-17)))
    else:
        root=(71,126) if i==0 else (-135,-39)
        a=x-38 if i==0 else x-45
        seat=q_axial(a,x-10,11,y,z).union(q_web(a+1,a+11,(y,z),root,14))
        seat=seat.cut(q_axial(x-25,x-9,4.2,y,z))
    # Keep the shared 02Q casting pristine when trimming the three pipe seats.
    return seat.cut(q_axial(198,296,146)).cut(q_bell().translate((0,0,0)))

@cached_shape
def pipe_screw(i):
    x,y,z=HOT_EYES[i]
    head=cq.Workplane('XY').polygon(6,15).extrude(-6).edges('<Z').chamfer(.7)
    q=head.union(cyl(9,2,(0,0,1))).union(cyl(4,30,(0,0,17)))
    if i==1:
        return q.rotate((0,0,0),(0,1,0),180).translate((x,y,z+12))
    return q.rotate((0,0,0),(0,1,0),-90).translate((x+12,y,z))

def dpf_inlet():
    _,y,z=turbine_center()
    return [(-25,y,z),(-94,y,z),(-94,342,z),(-94,342,158)]

DPF_EXIT=[(-94,342,4),(-94,342,-69),(-94,635,-69)]
# The section and tap heights are estimates. Keep the pressure chambers
# outside the two monolith faces, with no axial bypass along the can.
DPF_CORE_RADIUS=62
DPF_CORE_Z=(48,117)
DPF_TAP_Z=(127,38)

@cached_shape
def dpf_body():
    # S26-0297, item 7. Rolled seams, tapered caps and two pressure chambers.
    profile=[(0,4),(29,4),(56,17),(66,26),(69,26),(69,31),(65,31),
             (65,135),(69,135),(69,140),(65,140),(57,147),(28,158),(0,158)]
    shell=(cq.Workplane('XZ').polyline(profile).close().revolve(360,(0,0),(0,1))
           .translate((-94,342,0)))
    neck=service_sweep(dpf_inlet(),24,44).union(q_axial(-31,-25,28,*turbine_center()[1:]))
    # Estimated sensor seats on the straight section after the turbine bend.
    # Keep the gas path open at the welded saddle and the gasket counterbore.
    _,y,z=turbine_center()
    neck=neck.union(cyl(12,11,(-94,251,z+24.5)))
    neck=neck.union(q_axial(-123,-113,9,279,z))
    # Welded land for the pressure pipe stay, with a blind radial fixing.
    shell=shell.union(q_axial(-170,-152,9,342,101))
    shell=shell.cut(q_axial(-171,-161,3,342,101))
    void=[(0,3),(23,3),(23,5),(54,19),(DPF_CORE_RADIUS,27),
          (DPF_CORE_RADIUS,138),(55,144),(26,155),(20,155),(20,160),(0,160)]
    cavity=(cq.Workplane('XZ').polyline(void).close().revolve(360,(0,0),(0,1))
            .translate((-94,342,0)))
    q=shell.union(neck).cut(service_sweep(dpf_inlet(),20,44))
    q=q.cut(cavity)
    q=q.cut(cyl(8.2,14,(-94,251,z+25)))
    q=q.cut(q_axial(-124,-113,5.2,279,z))
    q=q.cut(oil_ring(52,42,2,(-25,y,z),'x'))
    for z in DPF_TAP_Z:
        q=q.union(q_axial(-174,-158,8,342,z)).cut(q_axial(-175,-151,4,342,z))
    return q

@cached_shape
def exhaust_front():
    q=service_sweep(DPF_EXIT,26,48)
    # Swaged ferrules and continuous rolled crests of the flexible joint.
    profile=[(0,417),(29,417),(30,420),(30,428),(32,429)]
    for y in range(429,541,8):
        profile.extend([(36,y+3),(36,y+5),(32,y+8)])
    profile.extend([(30,542),(30,550),(29,553),(0,553)])
    flex=(cq.Workplane('XY').polyline(profile).close().revolve(360,(0,0),(0,1))
          .translate((-94,0,-69)))
    q=q.union(flex)
    # G495 seat before the flexible link.
    q=q.union(q_axial(-72,-63,9,404,-69))
    return q.cut(service_sweep(DPF_EXIT,23,48)).cut(q_axial(-73,-62,5.2,404,-69))

# Photo traced in plan, front towards -Y. Scale and installed Z are estimates.
FRAME_X=85
FRAME_LAPS=((340,370),(289,526),(226,563))
BAR_DX=304
BAR_Y=444
BAR_Z=-96
BAR_R=11.5

def frame_plate(points,z,h,r):
    return (cq.Workplane('XY',origin=(FRAME_X,0,z)).polyline(points).close()
            .extrude(h).edges('|Z').fillet(r))

def frame_hole(dx,y,r):
    return cyl(r,110,(FRAME_X+dx,y,-145))

@cached_shape
def front_carrier():
    # Offset pendulum socket and inspection window are asymmetric.
    half=[(0,352),(191,352),(340,292),(368,359),(329,459),
          (301,540),(245,552),(235,593),(0,593)]
    outline=half+[(-x,y) for x,y in reversed(half[1:-1])]
    pocket=[(x*.954,456+(y-456)*.922) for x,y in outline]
    tray=frame_plate(outline,-182,34,16).cut(frame_plate(pocket,-190,27,14))
    ribs=[tray,cyl(61,50,(FRAME_X+73,401,-163)),
          box(179,109,14,(FRAME_X+73,404,-167)).edges('|Z').fillet(15),
          box(85,48,23,(FRAME_X-155,472,-169)).edges('|Z').fillet(17)]
    cuts=[frame_hole(73,401,51),
          box(65,29,70,(FRAME_X-155,472,-166)).edges('|Z').fillet(13)]
    for x in range(-200,201,40):
        ribs.append(box(6,88,25,(FRAME_X+x,545,-172)))
    for y in (507,546):
        ribs.append(box(467,6,23,(FRAME_X,y,-171)))
    for sign in (-1,1):
        ribs.append(box(44,104,26,(FRAME_X+sign*BAR_DX,BAR_Y,-137)).edges('|Z').fillet(10))
        for dx,y in (*FRAME_LAPS,(337,328),(270,343),
                     (BAR_DX,BAR_Y-36),(BAR_DX,BAR_Y+36)):
            x=FRAME_X+sign*dx
            ribs.append(cyl(18,38,(x,y,-167)))
            cuts.extend([frame_hole(sign*dx,y,7),cyl(12,10,(x,y,-186))])
        for y in (359,415,468):
            ribs.append(box(102,6,22,(FRAME_X+sign*270,y,-171)))
        ribs.append(box(7,178,22,(FRAME_X+sign*221,432,-171)))
    return q_join(ribs).cut(q_join(cuts))

@cached_shape
def frame_insert():
    # Simplified rubber with reliefs and a centre bore.
    x,y=FRAME_X+73,401
    q=cyl(51,46,(x,y,-163)).cut(cyl(8,56,(x,y,-163)))
    for side in (-1,1):
        q=q.cut(box(51,18,55,(x,y+side*30,-163)).edges('|Z').fillet(8))
    return q

@cached_shape
def frame_console(sign):
    # The three inner machined tabs lap onto the centre casting.
    side=[(377,231),(491,164),(505,185),(458,297),(443,408),
          (459,507),(427,574),(358,571),(324,517),(380,388)]
    pocket=[(404,247),(470,208),(428,302),(415,418),(430,495),
            (409,542),(362,530),(403,389)]
    q=frame_plate(side,-186,65,13).cut(frame_plate(pocket,-191,47,9))
    pads=[q,frame_plate([(386,307),(457,313),(429,378),(358,362)],-183,46,7)]
    cuts=[]
    for dx,y,r in ((477,193,11),(399,251,10),(402,310,9),(434,337,13),
                   (417,414,8),(378,482,9),(406,543,13)):
        pads.append(cyl(r+14,70,(FRAME_X+dx,y,-153)))
        cuts.append(frame_hole(dx,y,r))
    for dx,y in FRAME_LAPS:
        pads.extend([cyl(22,21,(FRAME_X+dx,y,-137.5)),
                     box(416-dx,32,18,(FRAME_X+(dx+416)/2,y,-139))
                     .edges('|Z').fillet(6)])
        cuts.append(frame_hole(dx,y,7))
    # Tapered rear bridge with an open triangular lightening pocket.
    pads.append(frame_plate([(219,548),(293,506),(402,474),(422,566),
                             (371,585),(233,584)],-147,18,10))
    cuts.append(frame_plate([(275,561),(337,528),(364,562)],-155,49,6))
    for x,y in ((477,193),(399,251),(402,310),(434,337),(417,414),
                (378,482),(406,543)):
        cuts.append(cyl(17,12,(FRAME_X+x,y,-187)))
    # Avoid the other casting under the lap surface.
    shape=q_join(pads).cut(q_join(cuts))
    shape=drivetrain.suspension.front_suspension.with_clevis(
        sys.modules[__name__],shape.cut(front_carrier()))
    return shape if sign==1 else shape.mirror('YZ',(FRAME_X,0,0))

def roll_path():
    # Parallel journal lands and the small offset alongside the flex section.
    pts=[(-486,272,-76),(-486,407,BAR_Z),(-423,BAR_Y,BAR_Z),
         (-265,BAR_Y,BAR_Z),(-195,465,-125),(-42,465,-125),
         (31,BAR_Y,BAR_Z),(423,BAR_Y,BAR_Z),(486,407,BAR_Z),(486,272,-76)]
    return [(FRAME_X+x,y,z) for x,y,z in pts]

@cached_shape
def roll_bar():
    return drivetrain.suspension.front_suspension.roll_bar(sys.modules[__name__])

def roll_arch(x,r,width):
    return (cyl(r,width,(x,BAR_Y,BAR_Z),'x')
            .union(box(width,2*r,28,(x,BAR_Y,BAR_Z-14))))

@cached_shape
def roll_bush(sign):
    x=FRAME_X+sign*BAR_DX
    return roll_arch(x,21,41).cut(cyl(BAR_R,50,(x,BAR_Y,BAR_Z),'x'))

@cached_shape
def roll_clamp(sign):
    x=FRAME_X+sign*BAR_DX
    foot=box(32,98,5,(x,BAR_Y,BAR_Z-25.5)).edges('|Z').fillet(9)
    q=roll_arch(x,25,32).union(foot).cut(roll_arch(x,21,36))
    for y in (BAR_Y-36,BAR_Y+36):
        q=q.cut(cyl(7,12,(x,y,BAR_Z-26)))
    return q

def frame_shapes():
    parts=dict(front_carrier=front_carrier(),frame_insert=frame_insert(),roll_bar=roll_bar())
    for side,sign in [('left',1),('right',-1)]:
        parts['frame_console_'+side]=frame_console(sign)
        parts['roll_bush_'+side]=roll_bush(sign)
        parts['roll_clamp_'+side]=roll_clamp(sign)
    return parts


def vehicle_shapes():
    parts=dict(**frame_shapes(),
               dpf_body=dpf_body(),exhaust_front=exhaust_front())
    for i,side in enumerate(('rear','centre','front')):
        parts['pipe_seat_'+side]=pipe_seat(i)
        parts['pipe_screw_'+side]=pipe_screw(i)
    return parts


def gearbox_shapes():
    return dict(q02_intermediate_plate=q_intermediate_plate(),
                q02_flywheel_shield=q_flywheel_shield(),
                q02_bell=q_bell(),q02_bleeder=q_bleeder(),q02_case=q_case(),q02_cover=q_cover(),
                q02_cap=q_axial(Q_END+45,Q_END+51,41.8,-52,-18).edges('>X').fillet(2),
                q02_flange=q_flange(),q02_mount=q_mount(),q02_selector=q_selector(),
                q02_angle=q_angle(),q02_right=q_right_drive(),q02_prop=q_prop_drive(),
                q02_support=q_angle_support())

def flywheel_shapes():
    return {'flywheel_primary':flywheel_primary(),'starter_ring':starter_ring(),
            'flywheel_secondary':flywheel_secondary(),'flywheel_bolt':flywheel_bolt()}

def flywheel_poses(deg):
    # Both masses move together. No torsional damper simulation.
    for k in ('flywheel_primary','starter_ring','flywheel_secondary'):
        yield k,k,-deg
    for i,phase in enumerate(FLYWHEEL_ANGLES,1):
        yield 'flywheel_bolt',f'flywheel_bolt_{i}',phase-deg

THRUST_KEYS=('thrust_front_upper','thrust_front_lower','thrust_rear_upper','thrust_rear_lower')


def block_fittings():
    return {**{k:thrust_half(i>=2,i%2==0) for i,k in enumerate(THRUST_KEYS)},
            'gearbox_dowel':gearbox_dowel(),'piston_jet':piston_jet(),
            'jet_ball':jet_ball(),'jet_spring':jet_spring(),
            'jet_pressure_valve':jet_pressure_valve(),'oil_gallery_plug':service_plug(False),
            'coolant_plug':service_plug(True),'front_sealing_flange':sealing_flange(False),'rear_sealing_flange':sealing_flange(True),
            'front_crank_seal':crank_seal(False),'rear_crank_seal':crank_seal(True),
            'engine_speed_sender':engine_speed_sender(),'core_plug':core_plug(),'head_dowel':head_dowel()}

def block_fitting_poses():
    for key in THRUST_KEYS:
        yield key,key,(0,0,0)
    yield 'coolant_plug','coolant_plug',DRAIN_SEAT
    for key in ('front_sealing_flange','rear_sealing_flange','front_crank_seal','rear_crank_seal','engine_speed_sender'):
        yield key,key,(0,0,0)
    for key,seats in [('core_plug',CORE_SEATS),('head_dowel',HEAD_DOWELS),
                      ('gearbox_dowel',GEARBOX_SEATS),('oil_gallery_plug',OIL_PLUG_SEATS),
                      ('piston_jet',JET_SEATS),('jet_pressure_valve',JET_SEATS),
                      ('jet_ball',JET_SEATS),('jet_spring',JET_SEATS)]:
        for i,pos in enumerate(seats,1):
            yield key,f'{key}_{i}',pos


# Estimated service positions in mm. Common tooling for the block,
# pan, gasket and removable hardware.
PAN_FIXINGS = [(x,-89) for x in (-181,-145,-96,-41,13,76,131)]
PAN_FIXINGS += [(x,89) for x in (-181,-144,-100,-38,14,69,122)]
PAN_FIXINGS += [(-193,-54),(-193,54),(193,-68),(193,-14),(193,17),(193,54)]
# Use the four blind seats on the machined land. The former upper
# fasteners were driven into the recessed oil windows instead.
FILTER_FIXINGS = [(63,23),(136,31),(62,94),(138,94)]

def pan_drillings(q, z, depth):
    return q.cut(cq.Compound.makeCompound([
        cyl(3.15,depth,(x,y,z)).val() for x,y in PAN_FIXINGS]))

# Estimated timing-side casting. Keep the three support bores out of
# cylinder 1, the water jacket drillings and the head bolt row.
SUPPORT_YZ = ((-13,193),(16,193),(0,218))
PUMP_BOLTS = tuple((18*math.cos(a),18*math.sin(a))
                   for a in (0,2*math.pi/3,4*math.pi/3))

def timing_registers(b):
    y,z=TIMING_SEATS[1]
    face=-HM['head_length']/2
    # End the pad before the rounded flank of the first vertical rib.
    boss=cyl(23.5,16.5,(face+8.25,y,z),'x').edges('<X').fillet(1)
    b=b.union(boss).cut(cyl(14.5,13,(face+5.5,y,z),'x'))
    b=b.cut(oil_ring(32,29.6,2,(face,y,z),'x'))
    for dy,dz in PUMP_BOLTS:
        b=b.cut(cyl(2.1,12,(face+5,y+dy,z+dz),'x'))
    b=b.union(box(15,51,46,(face+7.5,1.5,205)).edges('|X').fillet(9))
    for sy,sz in SUPPORT_YZ:
        b=b.cut(cyl(4.2,11,(face+4.5,sy,sz),'x'))
    return b

# Local flywheel-end frame from the BMM interface research (PR #30).
# X=0 is the modelled mating plane. Y,Z retain the crank-frame signs.
def end_point(depth, y, z):
    return END_FACE-depth, y, z


# Visual seats only. These are the three upper positions already present
# on the estimated 02Q shell, not measured BMM coordinates or thread IDs.
UPPER_SEATS=Q_EARS[:3]


def end_profile(outline, back, front, radius):
    q=(cq.Workplane('YZ',origin=end_point(back,0,0))
       .polyline(outline).close().extrude(back-front))
    return q.edges('|X').fillet(radius)


def gearbox_crown():
    """Asymmetric upper jacket closure, with a recessed centre and two wings."""
    # The foot overlaps the skirt above the rear sealing flange. The sides
    # taper inwards below the head joint, as seen from the gearbox.
    body=end_profile([(-82,82),(-82,105),(-58,157),(-57,225),
                      (56,225),(56,167),(73,120),(73,82)],18,9,6)
    body=body.union(box(12,94,140,end_point(19,0,154)).edges("|X").fillet(7))
    # Web behind the raised peripheral land, shallow enough to preserve
    # the back of the casting between the end barrel and the land.
    lip=end_profile([(-73,84),(-73,103),(-50,155),(-49,184),
                     (45,184),(64,112),(64,84)],12,2,8)
    hollow=end_profile([(-49,97),(-48,112),(-28,153),(-6,162),
                        (24,155),(41,111),(41,97)],10,-1,9)
    body=body.union(lip.cut(hollow.edges('<X').fillet(2)))
    # A longer triangular starter-side wing and a shorter, steeper
    # manifold-side return. Leave open spaces between the diagonal ribs.
    for outline in (
            [(-151,89),(-137,106),(-63,157),(-39,148),(-67,85),(-112,46)],
            [(51,96),(57,165),(124,153),(139,138),(123,39),(107,33)]):
        body=body.union(end_profile(outline,17,11,6))
    for a,b in (((-142,94),(-48,157)),((-142,94),(-112,54)),
                ((-142,94),(-56,99)),((-112,54),(-57,98)),
                ((126,140),(41,167)),((126,140),(112,40)),
                ((126,140),(54,97)),((112,40),(56,92)),
                ((-46,176),(-17,184)),((-17,184),(44,176))):
        rib=q_web(END_FACE-13,END_FACE-2,a,b,9)
        body=body.union(rib.edges('>X').fillet(1.6))
    for y,z in UPPER_SEATS:
        boss=cyl(15,20,end_point(10,y,z),'x').edges('<X').fillet(2)
        body=body.union(boss)
    return body


def jacket_flanks(b):
    """Photo-derived shoulders below the service posts, dimensions estimated."""
    # The prominent rib from the thermostat drops steeply to the fan of
    # webs at the accessory mount. Flatter cast pads back the other posts.
    # On the opposite side a stepped band carries the four cup surrounds.
    for side,outline,reach in (
        (-1,[(-171,144),(-171,220),(-154,220),(-137,199),
             (-137,159),(-120,137),(-154,128)],59),
        (-1,[(-74,196),(-53,219),(-22,219),(-5,204),(-27,169),
             (-38,169),(-38,198),(-53,198),(-53,168)],58),
        (-1,[(-33,177),(-9,209),(19,222),(30,210),(24,175),
             (15,153),(3,142),(-28,149)],55.5),
        (-1,[(58,180),(66,211),(89,220),(111,216),(112,190),
             (96,168),(61,168)],57),
        (-1,[(115,164),(115,186),(139,186),(139,211),(168,211),
             (168,144),(156,122),(140,157)],60),
        (1,[(-171,123),(-171,145),(-94,145),(-78,139),(58,139),
            (89,147),(165,147),(165,119),(113,119),(94,126),
            (34,126),(11,115),(-92,115),(-116,123)],55),
        (1,[(109,220),(167,220),(167,152),
            (154,152),(150,197),(104,197)],56.5),
    ):
        b=b.union(cast_cheek(side,outline,47,reach,5,1.8))

    # Wide drafted roots step back to the jacket above the skirt. Their
    # tops blend into the cast lands without reaching the hose seats.
    for side,x0,x1,top,reach in (
        (-1,-79,-59,166,68),(-1,-26,-7,158,59),(-1,12,27,141,57),
        (-1,150,165,153,63),(1,-161,-148,150,57),(1,-29,-16,132,56),
        (1,62,78,149,59),(1,103,117,146,57),
    ):
        profile=[(side*y,z) for y,z in ((46,81),(89,81),(89,88),
                 (reach+7,106),(reach,top),(46,top))]
        foot=(cq.Workplane('YZ',origin=(x0,0,0))
              .polyline(profile).close().extrude(x1-x0))
        b=b.union(foot.edges('|X').fillet(3).edges('|Z').fillet(2))
    return b


def jacket_contours(b):
    b=jacket_flanks(b)
    # The long side of the N14 block has four recessed fields separated
    # by cast columns. Their top edges turn inwards under the deck.
    for side in (-1,1):
        for x in XS:
            outline=[(x-37,200),(x-37,215),(x-29,225),(x+29,225),
                     (x+37,215),(x+37,200),(x+22,200),(x+17,211),
                     (x-17,211),(x-22,200)]
            crown=(cq.Workplane('XZ',origin=(0,side*56,0))
                   .polyline(outline).close().extrude(side*9))
            b=b.union(crown.edges('|Y').fillet(3))
        for x in MAIN_XS[1:-1]:
            # Broader at the head-bolt lands, with narrow waists below.
            foot=(cq.Workplane('XZ',origin=(x,side*59,0))
                  .polyline([(-7,157),(-7,197),(-15,225),(15,225),
                             (7,197),(7,157)]).close().extrude(side*12))
            b=b.union(foot.edges('|Y').fillet(3).edges('>Y' if side>0 else '<Y').fillet(1))
    # Raised annular cast edges leave the pressed cup datum at Y=50.
    for x,y,z in CORE_SEATS:
        rim=cyl(16.8,10,(x,y+1,z),'y').edges('>Y').fillet(1.5)
        b=b.union(rim)
    # Flared bases around the existing radiator and manifold posts.
    for side,posts in ((-1,RADIATOR_POSTS),(1,MANIFOLD_POSTS)):
        for x,z in posts:
            base=(cq.Workplane('XZ',origin=(x,side*60,z)).circle(8)
                  .workplane(offset=side*12).circle(14).loft())
            b=b.union(base)
    return b


RADIATOR_POSTS=((-152,198),(-67,197),(-20,177),(10,192),(148,165))
MANIFOLD_POSTS=((-71,182),(69,182),(-82,143),(82,143))


@cached_shape
def block(galleries=True):
    """Estimated bare BMM exterior on the existing crank and deck datums."""
    c=S['cast_block_model']
    length=c['deck_length']; width=c['deck_width']; bottom=c['barrel_bottom']
    deck=c['deck_thickness']; rail_z=c['rail_bottom']+c['rail_thickness']/2
    b=box(length,width,deck,(0,0,D-deck/2))
    # Four overlapping barrel envelopes, with continuous deck and longitudinal ribs.
    for x in XS:
        b=b.union(cyl(c['barrel_radius'],D-bottom,(x,0,(D+bottom)/2)))
    # Crankcase side walls and open sump flange.
    skirt_top=bottom+8
    skirt_h=skirt_top-c['rail_bottom']
    skirt=box(c['rail_length'],c['skirt_outer_width'],skirt_h,(0,0,(skirt_top+c['rail_bottom'])/2))
    # The pan still seats on continuous rails. Round the exposed crankcase
    # shoulders and four upright corners above that machined joint.
    skirt=skirt.edges('|Z').fillet(9).edges('>Z').fillet(4)
    skirt=skirt.cut(box(c['rail_length']-2*c['skirt_end_thickness'],c['skirt_inner_width'],skirt_h+2,(0,0,(skirt_top+c['rail_bottom'])/2)))
    # End covers register in stepped recesses machined after casting.
    skirt=cast_skirt(skirt)
    # Estimated hollow union on the manifold side of the crankcase.
    x,y,z=turbo_oil_points(False)[-1]
    skirt=skirt.union(cyl(12.5,17,(x,y-8.5,z),'y')).cut(turbo_block_return_void())
    skirt=skirt.cut(cyl(c['crank_end_aperture_radius'],c['rail_length']+2,axis='x'))
    # Bridges above the crank envelope connect barrels to the skirt.
    for side in [-1,1]:
        b=b.union(box(length,52,14,(0,side*64,bottom+5)))
        b=b.union(box(c['rail_length'],12,c['rail_thickness'],(0,side*(c['rail_width']/2-6),rail_z)))
        # Support the inboard silicone run around both end pairs of screws.
        # The original skirt ended 2 mm short of the pan's machined land.
        b=b.union(box(12,174,6,(side*(c['rail_length']/2-6),0,c['rail_bottom']+3)))
    b=pan_drillings(b.union(skirt),-98,10)
    # End and intermediate bearing webs, locally reinforced above the saddles.
    for x in MAIN_XS:
        b=b.union(main_saddle().translate((x,0,0)))
        b=b.union(box(M['saddle_width'],174,12,(x,0,bottom+4)))
        for side in [-1,1]:
            # Estimated R1 vertical rib section, retaining the original
            # width, depth and full height of the web reinforcement.
            rib=box(9,18,D-bottom,(x,side*49,(D+bottom)/2))
            b=b.union(rib.edges('|Z').fillet(1))
    # Horizontal cast ribs following the barrel envelopes.
    for z in c['rib_levels']:
        for x in XS:
            # Rounded outer lip reduces the sharp edge of each cast rib.
            # Radius is illustrative; preserve the full nominal rib extent
            # at mid-height and the underlying cylinder barrel envelope.
            rib=cyl(c['barrel_radius']+5,c['rib_thickness'],(x,0,z))
            rib=rib.edges('%CIRCLE').fillet(1)
            b=b.union(rib)
    # The barrel ribs terminate before the web reinforcement at Y=49.
    # Add estimated local transverse gussets at the three intermediate
    # webs, linking adjacent barrel ribs without extending beyond Y=54.
    # The rounded rectangular profile is a schematic junction, not an
    # OEM-measured casting or a structural fillet of the fused solid.
    for z in c['rib_levels']:
        for x in MAIN_XS[1:-1]:
            for side in (-1,1):
                bridge=box(44,12,c['rib_thickness'],(x,side*30,z))
                b=b.union(bridge.edges('|Z').fillet(2))
                # Link the transverse bridge to the existing vertical web.
                neck=box(9,14,c['rib_thickness'],(x,side*39,z))
                b=b.union(neck.edges('|Z').fillet(1))
    # Estimated shallow exterior casting reliefs; preserve deck sealing face.
    for x in XS:
        b=b.cut(casting_relief(x,width/2,D-10,44,4,2))
    # Shallow radiator-side deck casting reliefs below the sealing plane.
    # Retain the 14 mm deck envelope and all head bolt lands.
    for x in XS:
        tool=casting_relief(x,width/2,D-8,40,6,1.5)
        b=b.cut(cq.Workplane('XY').newObject([v.mirror('XZ',(0,0,0))
                                             for v in tool.vals()]))
    # Estimated R3 corner reliefs in the middle of the upper deck wall.
    # Keep the top and bottom 3 mm lands and the full head gasket plane.
    corner_height=deck-6
    envelope=box(length,width,corner_height,(0,0,D-deck/2))
    b=b.cut(envelope.cut(envelope.edges('|Z').fillet(3)))
    # A continuous outer jacket joins the visible cylinder barrels. Keep
    # the exposed horizontal lips, deck lands and gallery network.
    for side in (-1,1):
        height=D-deck-bottom
        jacket=box(344,8,height+2,(0,side*46,bottom+height/2))
        b=b.union(jacket.edges('|Z').fillet(3))
    # Sloping buttresses continue each main web into the wide skirt.
    # Stay below the first free section of the vertical ribs and inside
    # the filter and accessory seating planes.
    for side in (-1,1):
        for x in MAIN_XS:
            contour=[(side*y,z) for y,z in ((54,87),(86,87),(86,92),(73,95),(63,104),(58,123),(54,123))]
            gusset=cq.Workplane('YZ',origin=(x-3.5,0,0)).polyline(contour).close().extrude(7)
            b=b.union(gusset.edges('|X').fillet(1.5))
    # Broad drafted returns under the water jacket. End each panel
    # short of the main buttresses so the scalloped shoulders remain visible.
    for side in (-1,1):
        for x in XS:
            if side<0 and x>0:
                continue  # separate filter landing and return passage
            contour=[(side*y,z) for y,z in ((46,82),(91,82),(91,89),
                     (75,94),(60,101),(53,110),(49,122),(46,122))]
            panel=cq.Workplane('YZ',origin=(x-37,0,0)).polyline(contour).close().extrude(74)
            b=b.union(panel.edges('|X').fillet(1.4).edges('|Z').fillet(1))
    # Estimated cast bosses on the timing face, backed by the first web.
    # Use the solved belt centers, including the tensioner travel correction.
    centers=TIMING_SEATS
    for index,radius in ((1,22),(4,16)):
        y,z=centers[index]
        seat=cyl(radius,8.5,(-185.75,y,z),'x').edges('<X').fillet(1)
        sign=1 if y>0 else -1
        bridge=box(12,12,26,(-182,sign*49,z)).edges('|X').fillet(2)
        if index==1: b=b.union(bridge)
        b=b.union(seat)
        if index==4:
            b=b.cut(cyl(5.1,9,(-186.5,y,z),'x'))
    b=jacket_contours(b).union(gearbox_crown())
    b=timing_registers(b.union(filter_land()))
    for x,z in FILTER_FIXINGS:
        b=b.cut(cyl(3.7,9,(x,-91.5,z),'y'))
    # Finish bores after adding every reinforcement.
    for x in XS:
        b=b.cut(cyl(S['bore']/2,D-bottom+20,(x,0,(D+bottom)/2)))
    for x in MAIN_XS:
        for side in [-1,1]:
            b=b.cut(cyl(c['head_bolt_hole_diameter']/2,c['head_bolt_depth']+2,(x,side*c['head_bolt_lateral_offset'],D-c['head_bolt_depth']/2)))
    if galleries:
        for q in gallery_block_voids(): b=b.cut(q)
        b=b.cut(gallery_drain_void())
    b=service_registers(block_registers(jacket_detail(b)),galleries)
    return dipstick_register(b)


PM=S['piston_model']
PISTON_R=(S['bore']-S['piston_clearance'])/2

@cached_shape
def piston_ring(i):
    g=PM['grooves'][i]
    z=S['compression_height']-g['offset']
    outer=(S['bore']-PM['ring_bore_clearance'])/2
    inner=PISTON_R-g['depth']+PM['ring_back_clearance']
    h=g['width']-PM['ring_axial_clearance']
    ring=cyl(outer,h,(0,0,z)).cut(cyl(inner,h+2,(0,0,z)))
    # Installed split ring; the gap is illustrative, not a service limit.
    return ring.cut(box(outer+2,PM['ring_gap'],h+2,((outer+2)/2,0,z)))

@cached_shape
def piston_pin():
    """Hollow pin, retaining the original outer diameter and length."""
    length=S['pin_length']
    return cyl(S['pin_diameter']/2,length,axis='x').cut(
        cyl(PM['pin_joint']['bore_radius'],length+2,axis='x'))

def bush_radii():
    j=PM['pin_joint']
    inner=S['pin_diameter']/2+j['bush_radial_clearance']
    return inner,inner+j['bush_wall']

@cached_shape
def rod_bush():
    inner,outer=bush_radii()
    width=RM['small_end_width']
    return cyl(outer,width,(0,0,L),'x').cut(cyl(inner,width+2,(0,0,L),'x'))

@cached_shape
def pin_clip(side, groove=False):
    """Split round wire or matching full circular groove cutter, piston frame."""
    if side not in (-1,1):
        raise ValueError('clip side must be -1 or 1')
    j=PM['pin_joint']
    wire=j['clip_wire_radius']
    x=side*(S['pin_length']/2+wire+j['clip_end_clearance'])
    gap=0 if groove else j['clip_gap_deg']
    return (cq.Workplane('XY').center(x,j['clip_center_radius'])
            .circle(wire+(j['groove_clearance'] if groove else 0))
            .revolve(360-gap,(0,-j['clip_center_radius']),(1,-j['clip_center_radius']))
            .rotate((0,0,0),(1,0,0),gap/2))

def piston_cooling(body, bottom):
    # Estimated annular oilway behind the ring carrier. Two drilled feeds
    # open on the underside, one towards the stationary cooling jet.
    gallery=cyl(32.5,7,(0,0,32)).cut(cyl(25.5,9,(0,0,32))).edges('%Circle').fillet(1.2)
    body=body.cut(gallery)
    for y in (-27.4,27.4):
        body=body.cut(cyl(2.25,35,(9.5,y,15)))
        body=body.cut(cyl(3,5,(9.5,y,1)))
    # Open notch on the radiator skirt, between the pin relief and jet.
    notch=cyl(5,13,(8,-39,bottom+5),'y').union(box(10,13,7,(8,-39,bottom+1.5)))
    return body.cut(notch)

def piston_crown(body, rear_pair):
    # V13-1204, viewed with the flywheel at +X. Both pockets overlap
    # the central re-entrant bowl. Heights and diameters are estimated.
    top=S['compression_height']
    toward=-1 if rear_pair else 1
    for sign,r,depth in ((toward,18.3,1.25),(-toward,16.2,.95)):
        tool=cyl(r,depth+1,(sign*S['head_model']['valve_x_offset'],0,top+(1-depth)/2))
        body=body.cut(tool.edges('<Z').fillet(.35))
    return body


@cached_shape
def piston(rear_pair=False):
    r=PISTON_R; top=S['compression_height']; bottom=top-S['piston_height']
    # Crown relief and skirt envelope as a surface of revolution.
    p=(cq.Workplane('XZ').polyline([(0,bottom),(r-.4,bottom),
         (r,bottom+3),(r,top-1),(r-PM['crown_edge_relief'],top),(0,top)])
         .close().revolve(360,(0,0),(0,1)))
    # Re-entrant bowl, bounded by the catalogue diameter and depth.
    depth=S['bowl_depth']; br=S['bowl_diameter']/2
    bowl=(cq.Workplane('XZ').polyline([(0,top+1),(PM['bowl_throat_radius'],top+1),
         (PM['bowl_throat_radius'],top-PM['bowl_shoulder_depth']),
         (br,top-PM['bowl_max_radius_depth']),(br-1,top-depth+3),
         (PM['bowl_floor_radius'],top-depth),(0,top-depth+2)])
         .close().revolve(360,(0,0),(0,1)))
    p=p.cut(bowl)
    # Open underside and keep two pin bosses, with a central rod clearance.
    cavity_top=bottom+PM['skirt_cavity_height']
    cavity=cyl(r-PM['skirt_wall'],PM['skirt_cavity_height']+2,
               (0,0,(bottom+cavity_top)/2-1))
    p=p.cut(cavity)
    for sign in (-1,1):
        inner=PM['boss_inner_x']; outer=PM['boss_outer_x']
        boss=cyl(PM['boss_radius'],outer-inner,(sign*(inner+outer)/2,0,0),'x')
        p=p.union(boss.intersect(cyl(r,S['piston_height'],(0,0,top-S['piston_height']/2))))
    p=p.cut(box(2*PM['boss_inner_x'],42,43,(0,0,-1.5)))
    p=p.cut(cyl(S['pin_diameter']/2,100,axis='x'))
    for side in (-1,1):
        p=p.cut(pin_clip(side,groove=True))
    # Pin-axis skirt relief: leave the central thrust skirts at full height.
    # The counterweight swept radius reaches the lower skirt at BDC.
    relief=PM['counterweight_relief']
    h=relief['upper_z']-bottom+2
    span=r+2-relief['inner_x']
    for sign in (-1,1):
        p=p.cut(box(span,2*r+4,h,
                    (sign*(relief['inner_x']+span/2),0,relief['upper_z']-h/2)))
    for g in PM['grooves']:
        z=top-g['offset']; w=g['width']
        groove=cyl(r+.2,w,(0,0,z)).cut(cyl(r-g['depth'],w+2,(0,0,z)))
        p=p.cut(groove)
    return piston_crown(piston_cooling(p,bottom),rear_pair)

@cached_shape
def rod_big_end(upper):
    width=RM['big_end_width']; radius=RM['big_end_radius']
    q=cyl(radius,width,axis='x')
    for y in [-RM['bolt_offset'],RM['bolt_offset']]:
        q=q.union(box(width,2*RM['bolt_boss_radius'],24,(0,y,0)))
    q=q.cut(cyl(ROD_HOUSING/2,width+2,axis='x'))
    sign=1 if upper else -1
    q=q.intersect(box(width+2,100,radius,(0,0,sign*radius/2)))
    for y in [-RM['bolt_offset'],RM['bolt_offset']]:
        q=q.cut(cyl(RM['bolt_hole_diameter']/2,2*radius+2,(0,y,0)))
    return q

@cached_shape
def rod():
    q=rod_big_end(True).union(box(13,24,L-12,(0,0,(L+12)/2)))
    q=q.union(cyl(RM['small_end_radius'],RM['small_end_width'],(0,0,L),'x'))
    return q.cut(cyl(ROD_HOUSING/2,40,axis='x')).cut(cyl(bush_radii()[1],40,(0,0,L),'x'))

@cached_shape
def cap_bolt(kind, side):
    """Estimated flanged external-hex bolt in the local bearing frame."""
    if kind not in ('main','rod') or side not in (-1,1):
        raise ValueError('invalid cap bolt')
    support=M if kind=='main' else RM
    y=side*support['bolt_offset']
    seat=-M['cap_depth'] if kind=='main' else -12
    tip=22 if kind=='main' else 10
    r=support['bolt_hole_diameter']/2-0.5
    shank=cyl(r,tip-seat,(0,y,(tip+seat)/2))
    flange=cyl(1.6*r,0.4*r,(0,y,seat-0.2*r))
    head=(cq.Workplane('XY').polygon(6,3*r).extrude(r)
          .translate((0,y,seat-1.4*r)))
    return shank.union(flange).union(head)

@cached_shape
def rod_cap():
    q=rod_big_end(False)
    # Spotfaces terminate at the underside of the existing rod bolt bosses.
    for side in (-1,1):
        q=q.cut(cyl(5,RM['big_end_radius'],(0,side*RM['bolt_offset'],-12-RM['big_end_radius']/2)))
    return q

@cached_shape
def rod_shell(upper):
    ring=cyl(ROD_HOUSING/2,ROD_SHELL_WIDTH,axis='x').cut(cyl(ROD_SHELL_ID/2,ROD_SHELL_WIDTH+2,axis='x'))
    sign=1 if upper else -1
    return ring.intersect(box(ROD_SHELL_WIDTH+2,ROD_HOUSING+2,ROD_HOUSING/2,(0,0,sign*ROD_HOUSING/4)))

@cached_shape
def crank_web(sign):
    """Estimated forged cheek silhouette in the YZ plane."""
    c=S['crank_model']
    outline=[(y,sign*z) for y,z in c['web_profile']]
    return (cq.Workplane('YZ').polyline(outline).close()
            .extrude(c['web_width']).translate((-c['web_width']/2,0,0)))

@cached_shape
def crank():
    c=S['crank_model']
    main=S['main_journal_diameter']/2; jr=S['rod_journal_diameter']/2
    q=cyl(main,c['main_width'],(MAIN_XS[0],0,0),'x')
    for x in MAIN_XS[1:]:
        q=q.union(cyl(main,c['main_width'],(x,0,0),'x'))
    for i,x in enumerate(XS):
        sign=1 if i in (0,3) else -1
        z=sign*R
        q=q.union(cyl(jr,c['pin_width'],(x,0,z),'x'))
        for dx in [-c['web_offset'],c['web_offset']]:
            q=q.union(crank_web(sign).translate((x+dx,0,0)))
    # Slight axial overlap makes the nose and flange part of the same solid.
    nose_x=MAIN_XS[0]-c['main_width']/2-c['nose_length']/2+2
    q=q.union(cyl(c['nose_radius'],c['nose_length'],(nose_x,0,0),'x'))
    flange_x=MAIN_XS[-1]+c['main_width']/2+c['flange_width']/2-2
    q=q.union(cyl(c['flange_radius'],c['flange_width'],(flange_x,0,0),'x'))
    for y,z in flange_centres():
        q=q.cut(cyl(c['flange_hole_diameter']/2,c['flange_width']+2,
                    (flange_x,y,z),'x'))
    lm=S['lubrication_model']
    lo,hi=lm['oil_drive_crank_extension_x']
    q=q.union(cyl(lm['oil_drive_crank_extension_radius'],hi-lo,((lo+hi)/2,0,0),'x'))
    am=S['accessory_model']; lo,hi=am['damper_extension_x']
    q=q.union(cyl(am['damper_extension_radius'],hi-lo,((lo+hi)/2,0,0),'x'))
    q=q.cut(cyl(7.2,36,(am['damper_x']+17,0,0),'x'))
    # Illustrative radial oil outlets. Internal intersecting drillings are not reconstructed.
    for i,x in enumerate(XS):
        sign=1 if i in (0,3) else -1
        q=q.cut(cyl(c['oil_hole_diameter']/2,8,(x,0,sign*(R+jr-2))))
    return q

HM=S['head_model']
HEAD_Z=FRAME.head_z

# Estimated hardware fitted to the existing 12 mm through bores.
HEAD_SEAT=HEAD_Z+HM['head_height']
HEAD_WASHER_H=2.0

def head_fastener_positions():
    for i,x in enumerate(MAIN_XS,1):
        for side in (-1,1):
            yield 2*i-(side<0), (x,side*HM['bolt_offset'],0)

@cached_shape
def head_bolt_washer():
    return (cq.Workplane('XY').circle(9.5).circle(5.6).extrude(HEAD_WASHER_H)
            .edges('%Circle').chamfer(.16).translate((0,0,HEAD_SEAT)))

@cached_shape
def head_bolt():
    # Smooth shank, lead-in, flanged head and estimated twelve-point socket.
    base=HEAD_SEAT+HEAD_WASHER_H
    tip=D-25
    shank=cyl(5,base-tip,(0,0,(base+tip)/2)).edges('<Z').chamfer(.8)
    flange=cyl(8.8,1.6,(0,0,base+.8)).edges('>Z').chamfer(.35)
    cap=cyl(7.6,8,(0,0,base+5.6)).edges('>Z').chamfer(.55)
    socket=[((4.7 if j%2==0 else 3.8)*math.cos(j*math.pi/12),
             (4.7 if j%2==0 else 3.8)*math.sin(j*math.pi/12)) for j in range(24)]
    tool=cq.Workplane('XY').polyline(socket).close().extrude(7).translate((0,0,base+4))
    return shank.union(flange).union(cap).cut(tool)

@cached_shape
def head_gasket(galleries=True):
    h=HM['gasket_thickness']
    q=box(HM['head_length'],HM['head_width'],h,(0,0,D+h/2))
    for x in XS:
        q=q.cut(cyl(HM['gasket_bore']/2,h+2,(x,0,D+h/2)))
    for x in MAIN_XS:
        for y in (-HM['bolt_offset'],HM['bolt_offset']):
            q=q.cut(cyl(HM['bolt_hole_diameter']/2,h+2,(x,y,D+h/2)))
    for x,y,z in HEAD_DOWELS:
        q=q.cut(cyl(7.2,h+2,(x,y,z+h/2)))
    q=head_water_windows(q)
    return q.cut(gallery_drain_void()) if galleries else q

# Positive X points to the flywheel. Installation figure V13-1204.
def inlet_side(x):
    return 1 if x<0 else -1

def valve_stations(x):
    dx=inlet_side(x)*HM['valve_x_offset']
    return [('intake',dx),('exhaust',-dx)]

def valve_dims(kind):
    return VM[kind+'_diameter']/2,VM[kind+'_stem_diameter']/2

@cached_shape
def valve_insert(kind):
    r,_=valve_dims(kind)
    # 45 degree mating band. Local zero is the combustion face.
    return (cq.Workplane('XZ').polyline([
        (r+.35,.45),(r+.85,.45),(r+1, .6),(r+1,4.85),(r+.85,5),
        (r-2.25,5),(r-2.25,4.8),(r+.2,2.35),(r+.2,.6)])
        .close().revolve(360,(0,0),(0,1)))

@cached_shape
def valve_guide():
    return (cq.Workplane('XZ').polyline([
        (3.55,13),(4.15,13),(4.5,14),(4.5,21),(4,21.5),(4,25),
        (3.7,25),(3.55,24.85)]).close().revolve(360,(0,0),(0,1)))

@cached_shape
def stem_seal():
    return (cq.Workplane('XZ').polyline([
        (4,22),(4.53,22),(4.53,24.8),(4.28,25.1),(4.28,25.7),
        (4.5,25.8),(4.5,26.2),(4.1,26.5),(3.52,26.5),(3.52,25),(4,25)])
        .close().revolve(360,(0,0),(0,1)))

def plug_axis(q):
    # Estimated oblique bore on the accessible radiator face.
    return q.rotate((0,0,0),(1,0,0),66).translate((0,-20,.2))

@cached_shape
def glow_plug():
    profile=[(0,0),(1.35,0),(1.8,.65),(1.8,12),(2.3,12),(3.35,14),
             (3.35,33),(3.9,34),(3.9,51),(4.8,51),(4.8,53),
             (4,53),(4,61),(3.25,61),(3.25,65),(2,65),(2,70),
             (1.6,70),(1.6,71),(2,71),(2,73),(1.5,73.5),(0,73.5)]
    q=cq.Workplane('XZ').polyline(profile).close().revolve(360,(0,0),(0,1))
    drive=cq.Workplane('XY').polygon(6,11.55).extrude(7).edges('%LINE and |Z').fillet(.28)
    return plug_axis(q.union(drive.translate((0,0,53))))

def chamber_detail(q,x):
    for kind,dx in valve_stations(x):
        r,_=valve_dims(kind)
        for radius,lo,hi in ((r+1,-1,5),(r-2.25,4,12),(4.5,11,21)):
            q=q.cut(cyl(radius,hi-lo,(x+dx,0,HEAD_Z+(lo+hi)/2)))
    def bore(r,a,b):
        return plug_axis(cyl(r,b-a,(0,0,(a+b)/2))).translate((x,0,HEAD_Z))
    q=q.union(plug_axis(cyl(8.2,19,(0,0,44.5)).edges('>Z').fillet(1)).translate((x,0,HEAD_Z)))
    for radius,lo,hi in ((2.1,-8,12),(3.55,11,34),(4,33,51),(6,51,79)):
        q=q.cut(bore(radius,lo,hi))
    return q

@cached_shape
def cam_cap():
    q=box(16,68,13,(0,0,6.5)).edges('|Z').fillet(4)
    arch=cyl(21,16,axis='x').intersect(box(18,46,24,(0,0,12)))
    q=q.union(arch).cut(cyl(17,18,axis='x'))
    for y in (-27,27):
        q=q.cut(cyl(3.25,16,(0,y,7)))
    return q

@cached_shape
def cam_shell(upper):
    q=cyl(17,14,axis='x').cut(cyl(16.06,16,axis='x'))
    q=q.intersect(box(16,36,18,(0,0,9 if upper else -9)))
    if not upper:
        q=q.cut(cyl(16.42,1.6,axis='x')).cut(cyl(1.4,4,(0,0,-16)))
    return q

@cached_shape
def cam_cap_bolt():
    q=cyl(3,25,(0,0,.5)).edges('<Z').chamfer(.45)
    q=q.union(cyl(5.8,1,(0,0,13.5))).union(cyl(5,5,(0,0,16.5)).edges('>Z').chamfer(.45))
    return q.cut(cq.Workplane('XY').polygon(6,5.8).extrude(4).translate((0,0,16)))

@cached_shape
def cam_seal():
    return (cq.Workplane('XY').polyline([
        (-3,16.3),(-2.6,16.1),(-2,17.4),(1,17.4),(2,16.1),(3,16.45),
        (3,20),(-2.5,20),(-3,19.5)]).close().revolve(360,(0,0),(1,0)))

# Local mixing rail in the PD gallery. Service items 11/12, estimated
# drill locations and seal count. The pump's internal feed is not modeled.
RAIL_Y=17.5
RAIL_Z=HEAD_Z+27
RAIL_SEALS=(-154,176)

@cached_shape
def mixing_tube():
    q=cyl(3.2,351,(14.5,RAIL_Y,RAIL_Z),'x')
    q=q.cut(cyl(2.2,352,(15.5,RAIL_Y,RAIL_Z),'x'))
    for x in XS:
        q=q.cut(cyl(1.35,5,(x,RAIL_Y+3,RAIL_Z),'y'))
    for x in RAIL_SEALS:
        center=(x,RAIL_Y,RAIL_Z)
        q=q.cut(cyl(4,2,center,'x').cut(cyl(2.8,3,center,'x')))
    return q

@cached_shape
def rail_seal():
    return cyl(3.6,2,axis='x').cut(cyl(2.8,3,axis='x')).edges('%Circle').fillet(.28)

def cover_stations():
    return [(x,y,HEAD_SEAT) for x in (-150,-58,58,150) for y in (-59,59)]

@cached_shape
def cover_screw():
    q=cyl(2.45,57,(0,0,19.5)).edges('<Z').chamfer(.45)
    q=q.union(cyl(5.2,1,(0,0,48.5)))
    q=q.union(cyl(4.5,4,(0,0,51)).edges('>Z').fillet(.6))
    return q.cut(cq.Workplane('XY').polygon(6,5).extrude(4).translate((0,0,50)))

@cached_shape
def cover_gasket():
    # Follow the underside of the two cam tunnel arches.
    def envelope(d):
        q=box(379,131,1+d,(0,0,HEAD_SEAT+(d-1)/2))
        for x,r in ((-188,20),(188,17)):
            q=q.union(cyl(r+d,4,(x,0,CAM_Z),'x'))
        return q
    strip=box(379,131,11,(0,0,HEAD_SEAT+5)).cut(box(375,127,13,(0,0,HEAD_SEAT+5)))
    return strip.intersect(envelope(.9)).cut(envelope(0))

@cached_shape
def filler_seal():
    z=cover_roof_z()+AM['filler_neck_height']
    return (cq.Workplane('XY').circle(AM['filler_neck_outer_radius']-2)
            .circle(AM['filler_neck_inner_radius']+1).extrude(1.2)
            .edges('%Circle').fillet(.33).translate((*AM['filler_xy'],z)))

# Raised separator bowl and pressure regulator on the cover. The visible
# bodies and openings are modeled without a pressure or aerosol solver.
VENT_PADS=S['accessory_model']['vent_pads']

def regulator_port():
    # Split the horizontal passage at the flat joint to the hose socket.
    x,y,r=VENT_PADS['vent_regulator']
    return cyl(3.5,24,(x,y+r,cover_roof_z()+6),'y')

@cached_shape
def vent_module(key):
    x,y,r=VENT_PADS[key]
    regulator=key=='vent_regulator'
    # Hollow stepped skirt, rolled lip and shallow inset lid.
    profile=[(0,10),(r-6,10),(r-6,0),(r-2,0),(r-2,3),
             (r,4),(r,6),(r-1,7),(r-1,12),(r-3,14),(r-5,14),
             (r-6,12),(0,12)]
    q=cq.Workplane('XZ').polyline(profile).close().revolve(360,(0,0),(0,1))
    if regulator:
        # Rectangular extension over the diaphragm towards the outlet.
        q=q.union(box(29,19,13,(0,r-7.5,6.5)).edges('|Z').fillet(2))
        q=q.union(box(25,17,3,(0,r-7,12.5)).edges('>Z').fillet(1))
        # Reopen the diaphragm chamber through the root of the extension.
        q=q.cut(cyl(r-6,11,(0,0,4.5)))
        q=q.cut(cyl(3,1.5,(0,-15,12)))
    else:
        # The visible radial rib ends near the centre of the larger disc.
        q=q.union(box(4,r+2,3,(0,2-r/2,12.5)).edges('|Z').fillet(1.8))
    q=q.translate((x,y,cover_roof_z()))
    return q.cut(regulator_port()) if regulator else q

def head_water_windows(q):
    # Corresponding deck apertures. These shallow registrations stop
    # below the gas ports and do not imply a complete cooling circuit.
    cutters=[tool.translate((0,0,HM['gasket_thickness'])) for tool in deck_windows()]
    return q.cut(cq.Compound.makeCompound([tool.val() for tool in cutters]))

def head_upper_detail(q):
    for x,y,z in cover_stations():
        q=q.cut(cyl(2.55,12,(x,y,z-5)))
    rail=box(354,10,14,(13,RAIL_Y,HEAD_Z+26)).edges('>Z').fillet(2)
    q=q.union(rail).cut(cyl(3.6,355,(13.5,RAIL_Y,RAIL_Z),'x'))
    for x in XS:
        q=q.cut(cyl(1.35,8,(x,RAIL_Y+4,RAIL_Z),'y'))
    return head_water_windows(q)


def head_hardware():
    return dict(mixing_tube=mixing_tube(),rail_seal=rail_seal(),cover_screw=cover_screw(),
                cam_cap=cam_cap(),cam_shell_upper=cam_shell(True),
                cam_shell_lower=cam_shell(False),cam_seal=cam_seal(),cam_cap_bolt=cam_cap_bolt(),
                valve_guide=valve_guide(),stem_seal=stem_seal(),glow_plug=glow_plug(),
                seat_intake=valve_insert('intake'),seat_exhaust=valve_insert('exhaust'))

def head_hardware_poses():
    yield 'mixing_tube','mixing_tube',(0,0,0)
    for i,x in enumerate(RAIL_SEALS,1):
        yield 'rail_seal',f'rail_seal_{i}',(x,RAIL_Y,RAIL_Z)
    for i,pos in enumerate(cover_stations(),1):
        yield 'cover_screw',f'cover_screw_{i}',pos
    yield 'cam_seal','cam_seal',(-187,0,CAM_Z)
    for i,x in enumerate(MAIN_XS,1):
        for key in ('cam_cap','cam_shell_upper','cam_shell_lower'):
            yield key,f'{key}_{i}',(x,0,CAM_Z)
        for side in (-1,1):
            yield 'cam_cap_bolt',f'cam_cap_bolt_{i}_{side}',(x,side*27,CAM_Z)
    for i,x in enumerate(XS,1):
        yield 'glow_plug',f'glow_plug_{i}',(x,0,HEAD_Z)
        for kind,dx in valve_stations(x):
            for key in ('valve_guide','stem_seal','seat_'+kind):
                name=f'{key}_{i}' if key.startswith('seat_') else f'{key}_{kind}_{i}'
                yield key,name,(x+dx,0,HEAD_Z)


def head_end_castings(q):
    """Close the end webs up to the cover seat before boring the cam and rail."""
    for side in (-1,1):
        face=side*HM['head_length']/2
        q=q.union(box(7,112,82,(face-side*3.5,0,HEAD_Z+59)))
    # Blended support at the timing idler. Stay inside the original
    # axial seat, with a sloping foot running into the radiator wall.
    y,z=TIMING_SEATS[3]
    foot=(cq.Workplane('YZ',origin=(-190,y,z))
          .polyline([(-8,-10),(12,-24),(18,-24),(18,26),(-7,10)])
          .close().extrude(13).edges('|X').fillet(2))
    q=q.union(foot)
    # Flared casting behind each glow plug. chamber_detail drills the
    # inclined pilot and socket after these lands join the front wall.
    for x in XS:
        root=cq.Solid.makeCone(13,8.2,13,(0,0,40),(0,0,1))
        q=q.union(plug_axis(cq.Workplane(obj=root)).translate((x,0,HEAD_Z)))
    return q

def head_end_relief(q,timing):
    """Photo-estimated raised lands on the two end faces, in local Y,Z."""
    sign=-1 if timing else 1
    face=sign*HM['head_length']/2
    def pad(points,r):
        return (cq.Workplane('YZ',origin=(face-sign*4,0,HEAD_Z))
                .polyline(points).close().extrude(sign*6).edges('|X').fillet(r))
    def boss(y,z,r):
        return cyl(r,6,(face-sign,y,z),'x')
    field=box(4,119,91,(face-sign,0,HEAD_Z+49.5)).edges('|X').fillet(5)
    field=field.cut(boss(0,CAM_Z,26 if timing else 23))
    if timing:
        # Triangular ribs from seal carrier to idler and cover pillars.
        lands=[([(-63,24),(-10,65),(-15,74),(-63,36)],3),
               ([(15,69),(53,6),(62,10),(21,76)],2),
               ([(-51,88),(-42,77),(39,77),(49,86),(44,91),(-47,91)],2)]
        pilots=[(y,z,2.65) for y,z in GUARD_SCREWS if HEAD_Z<z<HEAD_SEAT]
    else:
        # Asymmetric pump flange with a narrower lower fuel-rail foot.
        lands=[([(-57,83),(-36,51),(21,43),(54,69),(43,83),(-15,88)],6),
               ([(-33,57),(-12,26),(23,18),(31,27),(24,55)],4),
               ([(-56,-2),(-56,15),(-44,21),(-16,21),(-6,14),(-6,-2)],4)]
        pilots=[(y,HEAD_Z+dz,r+(.2 if r==4 else .1))
                for y,dz,r,_ in TANDEM_FIXINGS.values()]
        pilots.extend((y,HEAD_Z+9,3.1) for y in (-48,-16))
        # Keep the pump drive and the mixing-tube drilling distinct.
        # Shallow spot faces stop in the web, ahead of the gallery.
        q=q.cut(cyl(6,3,(face,RAIL_Y,RAIL_Z),'x'))
        q=q.cut(oil_ring(41,37,2,(face,0,CAM_Z),'x'))
    for points,r in lands:
        field=field.cut(pad(points,r))
    for y,z,r in pilots:
        field=field.cut(boss(y,z,r+4))
        q=q.cut(cyl(r,8,(face-sign*3,y,z),'x'))
    return q.cut(field)

def head_front_relief(q):
    # Radiator view. The gasket rail overhangs four tapered shallow
    # bays. The central webs frame the plug row above the oil drilling.
    for x in XS:
        tool=(cq.Workplane('XZ',origin=(x,-64,HEAD_Z))
              .polyline([(-27,80),(-18,64),(15,64),(21,80)])
              .close().extrude(4).edges('|Y').fillet(5))
        q=q.cut(tool)
    for x in MAIN_XS[1:-1]:
        for side in (-1,1):
            tool=(cq.Workplane('XZ',origin=(x,-64.5,HEAD_Z))
                  .polyline([(side*3,36),(side*17,36),(side*27,58),(side*3,58)])
                  .close().extrude(3).edges('|Y').fillet(3))
            q=q.cut(tool)
    # Scallops under the plug row leave a continuous deck strip.
    for x in (-88,0,88):
        bay=(cq.Workplane('XZ',origin=(x,-63.5,HEAD_Z))
             .polyline([(-34,4),(34,4),(23,22),(-23,22)])
             .close().extrude(4).edges('|Y').fillet(4))
        q=q.cut(bay)
    # Circular closure at the gearbox end, with a narrow recessed rim.
    centre=(168,-66,HEAD_Z+73)
    q=q.cut(oil_ring(25,20,4,centre,'y'))
    q=q.cut(cyl(10.5,1.6,centre,'y'))
    for x,z in ((-160,85),(-122,54),(119,49),(177,44)):
        q=q.cut(cyl(4.6,3,(x,-66,HEAD_Z+z),'y'))
        q=q.cut(cyl(2.5,8,(x,-64,HEAD_Z+z),'y'))
    return q

@cached_shape
def cylinder_head(galleries=True,exhaust=True,intake=True):
    h=HM['head_height']; w=HM['head_width']; length=HM['head_length']
    q=box(length,w,20,(0,0,HEAD_Z+10))
    # Side walls, open cam chamber, and five transverse bearing webs.
    for side in (-1,1):
        q=q.union(box(length,12,h,(0,side*(w/2-6),HEAD_Z+h/2)))
    for x in MAIN_XS:
        q=q.union(box(16,w,h,(x,0,HEAD_Z+h/2)))
    # Cast backing for the rising +Y passages, below the cover rail.
    q=q.union(box(354,20,60,(0,47,HEAD_Z+46)).edges('|X').fillet(3))
    q=head_end_castings(q)
    for x in XS:
        q=chamber_detail(q,x)
        q=q.cut(head_injector_void(x))
    for x in MAIN_XS:
        for y in (-HM['bolt_offset'],HM['bolt_offset']):
            q=q.cut(cyl(HM['bolt_hole_diameter']/2,h+2,(x,y,HEAD_Z+h/2)))
    for x,y,z in HEAD_DOWELS:
        q=q.cut(cyl(7.05,10,(x,y,z+4)))
    q=head_manifold_face(head_upper_detail(q))
    # Round only the upper casting's four external vertical corners.
    # Keep 20 mm deck and top sealing lands intact. The tool is the
    # difference between rectangular and rounded envelopes, extended
    # into the interior of the head only at the extreme corners.
    corner_height=h-24
    # Preserve bottom deck and top 4 mm of the head.
    corner_z=HEAD_Z+20+corner_height/2
    envelope=box(length,w,corner_height,(0,0,corner_z))
    rounded=envelope.edges('|Z').fillet(4)
    q=q.cut(envelope.cut(rounded))
    for x in XS:
        q=q.cut(casting_relief(x,w/2,HEAD_Z+83,48,14,2))
    q=head_front_relief(q)
    for timing in (True,False):
        q=head_end_relief(q,timing)
    # The guide roller projects beyond the head wall. Its cast ear
    # overlaps the end web and accepts the stationary fastener pilot.
    y,z=TIMING_SEATS[3]
    face=-length/2
    ear=cyl(15,17,(face+8.5,y,z),'x').edges('%Circle').fillet(1)
    q=q.union(ear).cut(cyl(5.1,10,(face+4,y,z),'x'))
    # Split bearing saddles and removable bridges.
    for x in MAIN_XS:
        q=q.cut(box(16.2,68.2,16,(x,0,CAM_Z+8)))
        for y in (-27,27):
            q=q.cut(cyl(3.05,15,(x,y,CAM_Z-6)))
    q=q.cut(cyl(20,6.5,(-187.25,0,CAM_Z),'x'))
    q=q.cut(cyl(17,length+2,(0,HM['cam_axis_y'],HEAD_Z+HM['cam_axis_height']),'x'))
    if galleries:
        for void in gallery_head_voids(): q=q.cut(void)
        q=q.cut(gallery_drain_void())
    if exhaust:
        for void in exhaust_head_ports(): q=q.cut(void)
    if intake:
        for void in intake_head_ports(): q=q.cut(void)
        for x in intake_mount_xs(): q=q.cut(intake_mount_hole(x))
    # Water outlet beneath the tandem pump. Connect the existing
    # gasket aperture to the flange without entering the cam space.
    q=q.cut(cyl(5,12,(176,-32,HEAD_Z+5)))
    q=q.cut(cyl(5,17,(183,-32,HEAD_Z+9),'x'))
    # Estimated blind fixings on the upper casting. Stop well above the ports.
    for x in XS:
        q=q.cut(cyl(3.6,11,(x+24,40,HEAD_Z+72)))
    return head_casting_fields(q)


def head_casting_fields(q):
    # N14 radiator face. Each glow-plug casting fans out towards the
    # upper wall. End the cheeks above the oblique counterbores.
    for x in XS:
        cheek=(cq.Workplane('XZ',origin=(x,-65,HEAD_Z))
               .polyline([(-11,31),(10,31),(21,60),(-23,60)])
               .close().extrude(6).edges('|Y').fillet(5)
               .edges('<Y').fillet(3))
        q=q.union(cheek)
    # Continuous cast edge below the cover with rounded returns
    # at each end. Stop short of the machined end faces.
    lip=box(365,5,6,(0,-67,HEAD_Z+91)).edges('|X').fillet(2)
    q=q.union(lip.edges('|Y').fillet(1.5))
    # Depressions under the high intake lands. The pockets stop short
    # of the lower exhaust pads, the stud pilots and the deck strip.
    for x in intake_port_xs():
        half=11 if abs(x)>88 else 14
        recess=(cq.Workplane('XZ',origin=(x,65,HEAD_Z))
                .polyline([(-half,5),(half,5),(half-3,30),(-half+3,30)])
                .close().extrude(3).edges('|Y').fillet(3).edges('<Y').fillet(1))
        q=q.cut(recess)
    return q

VM=S['valvetrain_model']
CAM_Z=FRAME.cam_z

def event_lift(deg,i,kind):
    phase=(deg-VM['firing_offsets'][i])%720
    center={'intake':450,'exhaust':270,'pd':0}[kind]
    distance=abs((phase-center+360)%720-360)
    half=VM['valve_event_half_width'] if kind!='pd' else 45
    return (VM['valve_lift'] if kind!='pd' else VM['injector_lift'])*(1+math.cos(math.pi*distance/half))/2 if distance<half else 0

def valve_cam_profile():
    """Convex flat-follower conjugate in YZ; h is the support distance."""
    base=VM['valve_cam_base_radius']; lift=VM['valve_lift']
    half=math.radians(VM['valve_event_half_width']/2)
    points=[]
    for j in range(VM['cam_profile_segments']):
        t=2*math.pi*j/VM['cam_profile_segments']
        d=(t+math.pi)%(2*math.pi)-math.pi
        h=base; dh=0
        if abs(d)<half:
            h+=lift*(1+math.cos(math.pi*d/half))/2
            dh=-lift*math.pi/(2*half)*math.sin(math.pi*d/half)
        points.append((h*math.sin(t)+dh*math.cos(t),
                       -h*math.cos(t)+dh*math.sin(t)))
    return points

def valve_cam_wire():
    """Use the sampled working flank and an exact circular base arc."""
    base=VM['valve_cam_base_radius']; lift=VM['valve_lift']
    half=math.radians(VM['valve_event_half_width']/2)
    step=2*math.pi/VM['cam_profile_segments']
    angles=[-half]+[j*step for j in range(-VM['cam_profile_segments']//2,
                                          VM['cam_profile_segments']//2+1)
                    if -half<j*step<half]+[half]
    def point(t):
        h=base+lift*(1+math.cos(math.pi*t/half))/2
        dh=-lift*math.pi/(2*half)*math.sin(math.pi*t/half)
        return h*math.sin(t)+dh*math.cos(t),-h*math.cos(t)+dh*math.sin(t)
    points=[point(t) for t in angles]
    return (cq.Workplane('YZ').moveTo(*points[0]).polyline(points[1:])
            .threePointArc((0,base),points[0]).close())

@cached_shape
def camshaft():
    radius=VM['cam_base_radius']; w=VM['cam_width']
    td=S['timing_drive_model']
    # Axial pieces meet on planar faces instead of overlapping nearly
    # coincident cylindrical and polygonal surfaces.
    parts=[]
    for i,x in enumerate(XS):
        for kind,dx in valve_stations(x)+[('pd',0)]:
            center={'intake':450,'exhaust':270,'pd':0}[kind]
            # +X crank and cam rotation. Index the lobe to arrive at
            # the follower on the same working stroke as event_lift().
            phase=-(center+VM['firing_offsets'][i])/2
            if kind=='pd':
                e=VM['pd_eccentricity']; t=math.radians(phase)
                lobe=(cq.Workplane('YZ').circle(VM['pd_lobe_radius']).extrude(w)
                      .translate((x+dx-w/2,-e*math.sin(t),e*math.cos(t))))
            else:
                lobe=(valve_cam_wire().extrude(w).translate((-w/2,0,0))
                      .rotate((0,0,0),(1,0,0),phase).translate((x+dx,0,0)))
            parts.append((x+dx,lobe,kind))
    # Estimated microscopic shaft relief at PD shoulders only: no change
    # to the eccentric working cylinders or journal nominal diameter.
    relief=.001; land=.05
    def journal(a,b):
        return cq.Workplane('YZ').circle(radius).extrude(b-a).translate((a,0,0))
    def taper(a,r1,r2):
        return cq.Workplane('XY').newObject([cq.Solid.makeCone(
            r1,r2,land,cq.Vector(a,0,0),cq.Vector(1,0,0))])
    q=None
    start=-(HM['head_length']+16)/2
    # Current extension is coaxial, equal-radius and contiguous.
    extension_start=td['cam_extension_x']-td['cam_extension_length']/2
    if td['cam_extension_radius']==radius:
        start=min(start,extension_start)
    prev_pd=False
    for x,lobe,kind in sorted(parts,key=lambda item:item[0]):
        end=x-w/2; pd=kind=='pd'
        a=start+land if prev_pd else start
        b=end-land if pd else end
        pieces=[]
        if prev_pd: pieces.append(taper(start,radius-relief,radius))
        pieces.append(journal(a,b))
        if pd: pieces.append(taper(b,radius,radius-relief))
        for piece in pieces+[lobe]:
            q=piece if q is None else q.union(piece)
        start=x+w/2; prev_pd=pd
    q=q.union(journal(start,(HM['head_length']+16)/2))
    if td['cam_extension_radius']!=radius:
        q=q.union(cyl(td['cam_extension_radius'],td['cam_extension_length'],
                      (td['cam_extension_x'],0,0),'x'))
    return q.cut(cyl(5.2,24,(extension_start+11,0,0),'x'))

@cached_shape
def valve(kind='intake'):
    r,stem=valve_dims(kind)
    v=VM
    # Retain the model's compressed axial stack up to the tappet.
    q=(cq.Workplane('XZ').polyline([
        (0,.35),(r-4,.35),(r-2,0),(r-.2,0),(r,.2),(r,1.55),
        (r-1.45,3),(stem+4,3.8),(stem+1.1,5.6),(stem,8),
        (stem,3+v['stem_length']),(0,3+v['stem_length'])])
        .close().revolve(360,(0,0),(0,1)))
    z=3+v['stem_length']-v['spring_retainer_thickness']+v['keeper_groove_center']
    w=v['keeper_groove_width']
    groove=cyl(v['stem_radius']+1,w,(0,0,z)).cut(
        cyl(v['keeper_groove_radius'],w+2,(0,0,z)))
    return q.cut(groove)

@cached_shape
def tappet():
    return cyl(VM['tappet_radius'],VM['tappet_height'],(0,0,VM['tappet_height']/2))

def keeper_cone(clearance=0):
    v=VM
    return cq.Workplane('XY').newObject([cq.Solid.makeCone(
        v['keeper_lower_radius']+clearance,v['keeper_upper_radius']+clearance,
        v['spring_retainer_thickness'])])

@cached_shape
def valve_spring_retainer():
    """Estimated upper disc with a tapered split-keeper socket."""
    v=VM
    h=v['spring_retainer_thickness']
    # Two ground spring tracks with a shallow annular relief between.
    q=cyl(v['spring_retainer_radius'],h,(0,0,h/2)).edges('%Circle').chamfer(.16)
    relief=cyl(7.2,.4).cut(cyl(6.5,1))
    return q.cut(relief).cut(keeper_cone(v['keeper_radial_clearance']))

@cached_shape
def valve_keeper(sign):
    """One half of the tapered collet, with an internal locating rib."""
    v=VM
    h=v['spring_retainer_thickness']
    z=v['keeper_groove_center']
    w=v['keeper_rib_width']
    bore=v['stem_radius']+v['keeper_radial_clearance']
    q=keeper_cone().edges('%Circle').chamfer(.06).cut(cyl(v['keeper_groove_radius']+v['keeper_radial_clearance'],h+2,(0,0,h/2)))
    lo=z-w/2; hi=z+w/2
    q=q.cut(cyl(bore,lo+1,(0,0,(lo-1)/2)))
    q=q.cut(cyl(bore,h-hi+1,(0,0,(hi+h+1)/2)))
    half=box(12,24,h+2,(sign*(6+v['keeper_split_gap']/2),0,h/2))
    return q.intersect(half)

@cached_shape
def valve_spring_seat():
    """Estimated lower seat washer on the existing head deck."""
    v=VM
    h=v['spring_seat_thickness']
    q=cyl(v['spring_seat_radius'],h,(0,0,h/2)).cut(
        cyl(v['spring_seat_bore_radius'],h+2,(0,0,h/2)))
    q=q.edges('%Circle').chamfer(.13)
    return q.cut(cyl(7.2,.4,(0,0,h)).cut(cyl(6.5,1,(0,0,h))))

def spring_parameters(inner=False):
    v=VM
    prefix='inner_spring_' if inner else 'spring_'
    outer=v[prefix+'outer_radius']; bore=v[prefix+'inner_radius']
    return ((outer+bore)/2,(outer-bore)/2,v[prefix+'turns'],
            v['spring_end_clearance'], -1 if inner else 1)

def spring_pitch_law(t,rise,turns,wire):
    """Extend the wire into both seat planes before grinding."""
    grind=.45*wire
    pitch=(rise+2*grind)/turns
    if pitch<=2*wire:
        raise ValueError('spring coil bind')
    return t*pitch-grind,pitch

@cached_shape
def spring(height=None,inner=False):
    """Analytic round-wire helix; pitch varies with installed height."""
    v=VM
    height=v['spring_height'] if height is None else height
    radius,wire,turns,gap,hand=spring_parameters(inner)
    offset,pitch=spring_pitch_law(0,height-2*(wire+gap),turns,wire)
    path=cq.Wire.makeHelix(pitch,turns*pitch,radius,center=cq.Vector(0,0,wire+gap+offset),lefthand=hand<0)
    tangent=cq.Vector(0,hand*2*math.pi*radius,pitch)
    plane=cq.Plane(origin=(radius,0,wire+gap+offset),xDir=(1,0,0),normal=tangent)
    coil=cq.Workplane(plane).circle(wire).sweep(path,isFrenet=True)
    return coil.intersect(box(24,24,height-2*gap,(0,0,height/2)))

def spring_height_at(deg,i,kind):
    return VM['spring_height']-event_lift(deg,i,kind)

def spring_height_for_name(name,deg):
    _,kind,index=name.rsplit('_',2)
    return spring_height_at(deg,int(index)-1,kind)

def top_shape_at(shapes,k,name,deg):
    if k in ('valve_spring','valve_spring_inner'):
        return spring(spring_height_for_name(name,deg),inner=k=='valve_spring_inner')
    return shapes[k]

@cached_shape
def injector():
    # Separate nozzle, needle, valve and seal meshes fill these registers.
    q=cyl(VM['injector_radius'],34,(0,0,35)).edges('%Circle').chamfer(.5)
    for z in (21,27,33):
        q=q.cut(oil_ring(20,16,2.4,(0,0,z)))
    # Slender neck beneath the clamp, raised spring seat above it.
    q=q.union(cyl(8,24,(0,0,64))).union(cyl(9.75,2,(0,0,75)))
    q=q.union(cyl(8,5,(0,0,78.5))).union(cyl(9.25,2,(0,0,81)))
    q=q.cut(cyl(5.1,32,(0,0,67)))
    depth=VM['plunger_bore_depth']
    return q.cut(cyl(VM['plunger_bore_radius'],depth+1,(0,0,52-depth/2+.5)))

@cached_shape
def injector_plunger():
    # Captive ball pin and its seat move with the plunger. Keep the
    # existing contact height and a flat land for the spherical rocker shoe.
    length=VM['plunger_length']
    q=cyl(5,length-5,(0,0,(length-5)/2))
    q=q.union(cyl(7,2,(0,0,length-6)).edges('%Circle').fillet(.45))
    q=q.union(cyl(3.2,4,(0,0,length-3)))
    return q.union(cyl(5,3,(0,0,length-1.5)).edges('<Z').fillet(1.45))

def pd_linkage(deg,i):
    """External tangency between eccentric PD cam and rocker roller."""
    v=VM
    t=math.radians((deg-v['firing_offsets'][i])/2)
    e=v['pd_eccentricity']
    cy=-e*math.sin(t); cz=HM['cam_axis_height']+e*math.cos(t)
    dy=cy-v['rocker_axis_y']; dz=cz-v['rocker_axis_z']
    d=math.hypot(dy,dz)
    iy=v['rocker_input_y']; iz=v['rocker_input_z']
    arm=math.hypot(iy,iz)
    radius=v['pd_lobe_radius']+v['rocker_roller_radius']
    cos_delta=(d*d+arm*arm-radius*radius)/(2*d*arm)
    if not -1<=cos_delta<=1:
        raise ValueError('PD linkage cannot reach cam')
    angle=math.atan2(dz,dy)-math.acos(cos_delta)-math.atan2(iz,iy)
    angle=(angle+math.pi)%(2*math.pi)-math.pi
    def endpoint(y,z):
        return (v['rocker_axis_y']+y*math.cos(angle)-z*math.sin(angle),
                v['rocker_axis_z']+y*math.sin(angle)+z*math.cos(angle))
    return math.degrees(angle),endpoint(iy,iz),endpoint(v['rocker_output_y'],v['rocker_output_z'])

@cached_shape
def rocker():
    v=VM
    q=cyl(v['rocker_hub_radius'],13.4,axis='x')
    y,z=v['rocker_input_y'],v['rocker_input_z']
    length=math.hypot(y,z)
    for side in (-1,1):
        arm=box(2,length,4,(0,length/2,0)).rotate(
            (0,0,0),(1,0,0),math.degrees(math.atan2(z,y))).translate((side*5.7,0,0))
        q=q.union(arm).union(cyl(3,2,(side*5.7,y,z),'x'))
    q=q.union(cyl(2,13.4,(0,y,z),'x'))
    y,z=v['rocker_output_y'],v['rocker_output_z']
    length=math.hypot(y,z)
    q=q.union(box(8,length,4,(0,length/2,0)).rotate(
        (0,0,0),(1,0,0),math.degrees(math.atan2(z,y))))
    q=q.union(cyl(v['rocker_shoe_radius'],8,(0,y,z),'x'))
    # Captured adjuster and locknut share the lever transform in the viewer.
    screw=cyl(2.5,13,(0,y,z+6)).edges('>Z').chamfer(.4)
    screw=screw.cut(box(6,1,3,(0,y,z+12.5)))
    nut=cq.Workplane('XY').polygon(6,10).extrude(4).edges('>Z').chamfer(.5)
    q=q.union(screw).union(nut.translate((0,y,z+4)))
    return q.cut(cyl(v['rocker_bore_radius'],15,axis='x'))

@cached_shape
def rocker_roller():
    w=VM['rocker_roller_width']
    return cyl(VM['rocker_roller_radius'],w,axis='x').cut(cyl(2.05,w+2,axis='x'))

@cached_shape
def rocker_axis():
    return cyl(VM['rocker_pivot_radius'],HM['head_length'],axis='x')

def top_shapes():
    return {'camshaft':camshaft(),'valve':valve(),'exhaust_valve':valve('exhaust'),'tappet':tappet(),'valve_spring':spring(),'valve_spring_inner':spring(inner=True),'valve_spring_seat':valve_spring_seat(),'valve_spring_retainer':valve_spring_retainer(),
            'valve_keeper_pos':valve_keeper(1),'valve_keeper_neg':valve_keeper(-1),
            'injector':injector(),'injector_plunger':injector_plunger(),'rocker':rocker(),
            'rocker_roller':rocker_roller(),'rocker_axis':rocker_axis()}

def top_poses(deg):
    yield 'camshaft','camshaft',(0,0,CAM_Z),deg/2
    yield 'rocker_axis','rocker_axis',(0,VM['rocker_axis_y'],HEAD_Z+VM['rocker_axis_z']),0
    for i,x in enumerate(XS):
        for kind,dx in valve_stations(x):
            lift=event_lift(deg,i,kind)
            loc=(x+dx,0,HEAD_Z+VM['valve_closed_z']-lift)
            yield ('valve' if kind=='intake' else 'exhaust_valve'),f'valve_{kind}_{i+1}',loc,0
            yield 'tappet',f'tappet_{kind}_{i+1}',(x+dx,0,HEAD_Z+VM['tappet_closed_z']-lift),0
            yield 'valve_spring_seat',f'spring_seat_{kind}_{i+1}',(x+dx,0,HEAD_Z+VM['spring_seat_z']),0
            base=(x+dx,0,HEAD_Z+VM['spring_seat_z']+VM['spring_seat_thickness'])
            yield 'valve_spring',f'spring_{kind}_{i+1}',base,0
            yield 'valve_spring_inner',f'spring_inner_{kind}_{i+1}',base,0
            seat=(x+dx,0,HEAD_Z+VM['tappet_closed_z']-VM['spring_retainer_thickness']-lift)
            yield 'valve_spring_retainer',f'retainer_{kind}_{i+1}',seat,0
            for side in ('pos','neg'):
                yield f'valve_keeper_{side}',f'keeper_{side}_{kind}_{i+1}',seat,0
        y=VM['injector_y']
        yield 'injector',f'injector_{i+1}',(x,y,HEAD_Z),0
        angle,roller,shoe=pd_linkage(deg,i)
        top=shoe[1]-VM['rocker_shoe_radius']
        yield 'injector_plunger',f'plunger_{i+1}',(x,y,HEAD_Z+top-VM['plunger_length']),0
        yield 'rocker',f'rocker_{i+1}',(x,VM['rocker_axis_y'],HEAD_Z+VM['rocker_axis_z']),angle
        yield 'rocker_roller',f'rocker_roller_{i+1}',(x,roller[0],HEAD_Z+roller[1]),angle

TD=S['timing_drive_model']

def sprocket_profile(teeth):
    """Estimated periodic rounded tooth envelope, not a conjugate belt profile."""
    pitch=TD['pitch']
    radius=teeth*pitch/(2*math.pi)
    root=radius-TD['profile_root_depth']
    tip=radius+TD['profile_tip_offset']
    n=TD['profile_samples_per_tooth']
    points=[]
    for j in range(teeth*n):
        phase=(j%n)/n
        # Smooth cosine flanks with broad crown and root regions.
        f=(1+math.cos(2*math.pi*phase))/2
        rr=root+(tip-root)*f
        a=2*math.pi*j/(teeth*n)
        points.append((rr*math.cos(a),rr*math.sin(a)))
    return points

def pulley_face_recess(q, width, inner, outer, depth):
    """Estimated turned front-face relief, inside the original wheel envelope.
    Retain bore, rear mounting face and belt-contact rim. Sloping walls
    approximate a machined transition without fragile edge selection.
    """
    if outer-inner <= 2:
        return q
    x=-width/2
    bevel=min(.7,(outer-inner)/4,depth/2)
    profile=[(x-1,inner),(x,inner),(x+depth,inner+bevel),
             (x+depth,outer-bevel),(x,outer),(x-1,outer)]
    cutter=cq.Workplane('XY').polyline(profile).close().revolve(360,(0,0),(1,0))
    return q.cut(cutter)

@cached_shape
def timing_sprocket(teeth,bore):
    width=TD['sprocket_face_width']
    q=cq.Workplane('YZ').polyline(sprocket_profile(teeth)).close().extrude(width).translate((-width/2,0,0))
    q=q.cut(cyl(bore,width+2,axis='x'))
    root=teeth*TD['pitch']/(2*math.pi)-TD['profile_root_depth']
    if teeth==TD['cam_teeth']:
        # Three blind threaded seats, estimated socket depth.
        hub=bore+5
        q=pulley_face_recess(q,width,hub+7,root*.79,2.2)
        for i in range(3):
            a=2*math.pi*i/3
            r=hub+2
            y,z=r*math.cos(a),r*math.sin(a)
            q=q.cut(cyl(3.2,12,(-width/2+5,y,z),'x'))
            # Estimated concentric fastener seating relief, not an OEM bolt pattern.
            # Keep the outer annular relief separate and retain the blind floor.
            q=q.cut(cyl(4.5,1.6,(-width/2,y,z),'x'))
        return q
    return pulley_face_recess(q,width,bore+2,root*.82,1.5)

def timing_layout():
    return layout(TD,CAM_Z)

# Castings depend on solved coordinates, independent of moving belt topology.
TIMING_SEATS=tuple(timing_layout()[1])

@cached_shape
def roller_inner_sleeve(bore, width, wall):
    """Estimated stationary bearing inner sleeve, not rolling elements."""
    x=width/2
    bevel=min(.35,wall/4)
    # Turned sleeve with front inner and outer lead-in chamfers.
    profile=[(-x,bore+bevel),(-x+bevel,bore),(x,bore),
             (x,bore+wall),(-x+bevel,bore+wall),(-x,bore+wall-bevel)]
    return cq.Workplane('XY').polyline(profile).close().revolve(360,(0,0),(1,0))

@cached_shape
def timing_roller(radius):
    width=TD['sprocket_face_width']
    r=radius-TD['roller_radial_clearance']
    bore=TD['roller_bore_radius']
    q=cyl(r,width,axis='x').cut(cyl(bore+1.5+.05,width+2,axis='x'))
    q=pulley_face_recess(q,width,bore+2,r*.79,2.0)
    # Concentric crimp and dust shield grooves, outside the inner sleeve.
    for radius in (11.6,r*.79-1.6):
        q=q.cut(oil_ring(2*radius+1,2*radius-1,1,(-width/2+2,0,0),'x'))
    # Shallow rear bearing-seat relief, away from the belt-running rim.
    return pulley_face_recess(q.rotate((0,0,0),(0,1,0),180),width,bore+2,r*.70,1.0).rotate((0,0,0),(0,1,0),180)

@cached_shape
def timing_pump():
    """Toothed pulley with rear hub and through bore for the rotor."""
    w=TD['sprocket_face_width']
    h=TD['pump_hub_length']
    bore=TD['pump_bore_radius']
    q=timing_sprocket(TD['pump_teeth'],bore)
    radius=TD['pump_hub_radius']
    # Estimated turned rear hub with a 0.8 mm outer lead-in chamfer.
    # Preserve the bore and the full axial mating plane inside the chamfer.
    x=w/2+h
    profile=[(w/2-1,bore),(w/2-1,radius),(x-.8,radius),
             (x,radius-.8),(x,bore)]
    hub=cq.Workplane('XY').polyline(profile).close().revolve(360,(0,0),(1,0))
    return q.union(hub)

def belt_wire(path,offset,x):
    """Exact circular and straight offset edges, not a faceted approximation."""
    def point(segment,distance):
        p,_,normal=segment.sample(distance)
        return cq.Vector(x,p[0]+offset*normal[0],p[1]+offset*normal[1])
    edges=[]
    for segment in path.segments:
        if isinstance(segment,Arc):
            n=max(1,math.ceil(abs(segment.sweep)/(math.pi/2)))
            for i in range(n):
                a=segment.length*i/n
                b=segment.length*(i+1)/n
                edges.append(cq.Edge.makeThreePointArc(point(segment,a),
                    point(segment,(a+b)/2),point(segment,b)))
        else:
            edges.append(cq.Edge.makeLine(point(segment,0),point(segment,segment.length)))
    return cq.Wire.assembleEdges(edges)

def toothed_inner_wire(path,deg,x):
    """Continuous material-space profile, with exact root arcs/lines."""
    def point(s):
        p,_,normal=path.sample_at_s(s)
        offset=tooth_offset(TD,s,deg)
        return cq.Vector(x,p[0]+offset*normal[0],p[1]+offset*normal[1])
    breaks=tooth_breakpoints(path,TD,deg)
    half=TD['backing_thickness']/2
    edges=[]
    segments=iter(path.segments)
    segment=next(segments)
    end=segment.length
    for a,b in zip(breaks,breaks[1:]):
        mid=(a+b)/2
        while mid>end:
            segment=next(segments)
            end+=segment.length
        # The unmodified inner surface keeps the exact circular geometry.
        # Only the raised cosine tooth flanks are approximated by chords.
        if isinstance(segment,Arc) and tooth_offset(TD,mid,deg)<=half+1e-10:
            edges.append(cq.Edge.makeThreePointArc(point(a),point(mid),point(b)))
        else:
            edges.append(cq.Edge.makeLine(point(a),point(b)))
    return cq.Wire.assembleEdges(edges)

def timing_belt(deg=0,*,backing_only=False):
    path,_=timing_layout()
    half=TD['backing_thickness']/2
    width=TD['belt_width']
    outer=belt_wire(path,-half,-width/2)
    inner=(belt_wire(path,half,-width/2) if backing_only
           else toothed_inner_wire(path,deg,-width/2))
    solid=cq.Solid.extrudeLinear(outer,[inner],cq.Vector(width,0,0))
    q=cq.Workplane('XY').newObject([solid])
    if not solid.isValid() or len(solid.Solids())!=1:
        raise ValueError(f'invalid timing belt solid at {deg} degrees')
    return q

@cached_shape
def timing_fastener(tensioner):
    """One estimated stationary fastening set per roller, local X axis."""
    w=TD['sprocket_face_width']/2
    seat=-HM['head_length']/2-TD['belt_x']
    # Turned pilot, shoulder, rear spacer, and front washer seat against
    # the sleeve only. The outer race has independent angular motion.
    q=cyl(TD['roller_bore_radius']-.05,2*w,axis='x')
    q=q.union(cyl(9.4,seat-w,((w+seat)/2,0,0),'x'))
    q=q.union(cyl(5,6,(seat+3,0,0),'x'))
    q=q.union(cyl(9.4,2,(-w-1,0,0),'x'))
    if tensioner:
        disk=cyl(18,4,(-w-4,1.4,0),'x').edges('%Circle').fillet(.6)
        for dz in (-12,12):
            disk=disk.cut(cyl(1.7,6,(-w-4,1.4,dz),'x'))
        disk=disk.cut(cq.Workplane('YZ').polygon(6,6.93).extrude(6).translate((-w-7,14,0)))
        pointer=cq.Workplane('YZ').polyline([(10,9),(10,14),(25,10)]).close().extrude(1.5)
        q=q.union(disk.union(pointer.translate((-w-5,0,0))))
        for u in range(3):
            q=q.cut(box(1,.65,3,(-w-6,-4+u*2,16)))
        nut=cq.Workplane('YZ').polygon(6,18).extrude(5).translate((-w-11,0,0))
        q=q.union(nut).union(cyl(5,3,(-w-11.2,0,0),'x').edges('<X').chamfer(.5))
    else:
        head=cyl(9,7,(-w-5.5,0,0),'x').edges('<X').fillet(.8)
        tool=cq.Workplane('YZ').polygon(6,9.24).extrude(6).translate((-w-10,0,0))
        q=q.union(head).cut(tool)
    return q

@cached_shape
def timing_pump_body():
    """Estimated fixed flange and bearing support behind the toothed hub."""
    w=TD['sprocket_face_width']/2
    face=w+TD['pump_hub_length']+.3
    seat=-HM['head_length']/2-TD['belt_x']
    q=cyl(20,seat-face,((face+seat)/2,0,0),'x').edges('<X').fillet(.6)
    q=q.cut(cyl(8,seat-face+2,((face+seat)/2,0,0),'x'))
    for angle in (0,120,240):
        y,z=18*math.cos(math.radians(angle)),18*math.sin(math.radians(angle))
        q=q.union(cyl(4.8,seat-face,(.5*(seat+face),y,z),'x'))
        q=q.cut(cyl(2.1,seat-face+2,(.5*(seat+face),y,z),'x'))
        q=q.cut(cyl(4.1,4,(seat-4,y,z),'x'))
    # Scallops between the three mounting ears and machined seal land.
    for a in (60,180,300):
        scallop=cyl(14,seat-face+2,((seat+face)/2,31,0),'x')
        q=q.cut(scallop.rotate((0,0,0),(1,0,0),a))
    return q.cut(oil_ring(30,26,.8,(face,0,0),'x'))

# Molded timing guards and service parts. Estimated external dimensions (mm).
# Cover geometry is in engine coordinates, x increasing toward the block.
GUARD_SEAMS=(96,236)
CLIPS=((93,96),(-72,96),(83,236),(-90,236))
GUARD_SCREWS=((0,151),(48,176),(15,254),(-22,251))
GUARD_FRONT=-248

def timing_outline(x, depth, inset=0):
    d=inset
    # Crown follows the cam wheel. The dogleg on the radiator side
    # includes the idler, leaving room below for the alternator.
    pts=[(-51+d,-48+d),(51-d,-48+d),(51-d,9),(105-d,116),
         (105-d,157),(80-d,310),(80-d,CAM_Z)]
    sketch=cq.Workplane('YZ',origin=(x,0,0)).polyline(pts)
    sketch=sketch.threePointArc((0,CAM_Z+80-d),(-80+d,CAM_Z))
    for yz in [(-105+d,286),(-105+d,252),(-88+d,162),(-88+d,129),
               (-51+d,44)]:
        sketch=sketch.lineTo(*yz)
    return sketch.close().extrude(depth).edges('|X').fillet(9-d)

def support_passage():
    return box(90,56,49,(-218,1.5,205)).edges('|X').fillet(10)

@cached_shape
def timing_shell():
    q=timing_outline(GUARD_FRONT,52).edges('<X').fillet(5)
    q=q.cut(timing_outline(GUARD_FRONT+3,53,3).edges('<X').fillet(2))
    # Set back the lower rim from the crank sealing flange. Open a
    # channel below the crank for the independent pump chain.
    q=q.cut(box(12,240,154,(-194,0,12)))
    q=q.cut(box(53,78,30,(-217,0,-46)).edges('|X').fillet(6))
    q=q.cut(cyl(21,9,(-247,0,0),'x'))
    q=q.union(oil_ring(52,42,3,(-249,0,0),'x'))
    q=q.cut(support_passage()).cut(cyl(13,3,(-245,0,CAM_Z),'x'))
    # Recessed circular cam inspection panel and raised molding rim.
    ring=oil_ring(128,119,3.5,(-249,0,CAM_Z),'x').edges('<X').fillet(1)
    q=q.union(ring).union(cyl(42,3,(-249,0,CAM_Z),'x').edges('<X').fillet(2))
    for y,z in GUARD_SCREWS:
        q=q.union(cyl(8,5,(-247,y,z),'x').edges('<X').fillet(1))
        q=q.cut(cyl(2.65,8,(-247,y,z),'x'))
    # Raised external webs. Remain inside the outline where panels narrow.
    for y,z,h in ((-58,159,88),(58,158,86),(-32,50,57),(32,50,57)):
        rib=box(3,4,h,(-249,y,z)).edges('|X').fillet(1.8)
        q=q.union(rib.edges('<X').fillet(1))
    return q

@cached_shape
def guard_piece(index):
    lo=(-55,96.25,236.25)[index]
    hi=(95.75,235.75,410)[index]
    q=timing_shell().intersect(box(100,230,hi-lo,(-220,0,(hi+lo)/2)))
    for y,z in CLIPS:
        if lo-1<z<hi+1:
            dz=5 if lo>z else -5
            q=q.union(box(4,12,7,(-249,y,z+dz)).edges('|X').fillet(1))
    return q

@cached_shape
def guard_clip():
    # Spring steel strap wraps the two molded lugs.
    q=box(5,9,20).edges('|Y').fillet(1.4)
    return q.cut(box(5,11,17,(1,0,0)))

@cached_shape
def rear_guard():
    q=timing_outline(-193,2).intersect(box(6,230,322,(-192,0,253)))
    q=q.cut(support_passage())
    for index,r in ((1,24),(2,20),(3,11),(4,11)):
        q=q.cut(cyl(r,5,(-192,*TIMING_SEATS[index]),'x'))
    for y,z in GUARD_SCREWS:
        q=q.union(cyl(5,12,(-196,y,z),'x'))
        q=q.cut(cyl(2.65,14,(-196,y,z),'x'))
    return q.cut(cyl(7,4,(-192,45,354),'x'))

@cached_shape
def guard_grommet():
    q=oil_ring(14,7,2,(0,0,0),'x')
    # The head-facing lip fits the 1 mm gap behind the rear shield.
    for x,width in ((-1.7,1.4),(1.35,.7)):
        q=q.union(oil_ring(19,7,width,(x,0,0),'x').edges('%Circle').fillet(width*.32))
    return q

@cached_shape
def timing_support():
    # Three long bolts reach the register through the hollow support.
    q=box(66,51,45,(-223,1.5,205)).edges('|X').fillet(9)
    q=q.cut(box(71,20,12,(-223,1.5,204)).edges('|X').fillet(5))
    for y,z in SUPPORT_YZ:
        q=q.union(cyl(9,7,(-258,y,z),'x'))
        q=q.cut(cyl(4.2,76,(-226,y,z),'x'))
    # Twin machined mounting eyes and a web under the vehicle-side lip.
    pad=box(34,83,16,(-288,1.5,221)).edges('|Z').fillet(10)
    web=box(38,11,17,(-273,1.5,200)).edges("|Y").fillet(2).union(box(20,11,14,(-283,1.5,212)))
    q=q.union(web).union(pad)
    for y in (-24,27):
        q=q.cut(cyl(6,19,(-287,y,221)))
        q=q.cut(cyl(10,4,(-287,y,229)))
    return q

def timing_bolt(r,length):
    return oil_screw(r,length).rotate((0,0,0),(0,1,0),90)

@cached_shape
def cam_driver():
    # Central spigot registers against the shaft end. Three lands
    # support the face screws and expose the annular gear relief.
    q=oil_ring(32,10.6,14,(-230,0,0),'x')
    for y,z in cam_fixings():
        arm=box(5,23,14,(-234.5,17,0)).edges('|X').fillet(6)
        q=q.union(arm.rotate((0,0,0),(1,0,0),math.degrees(math.atan2(z,y))))
        q=q.cut(cyl(3.2,7,(-234.5,y,z),'x'))
    return q.cut(cyl(5.3,16,(-230,0,0),'x'))

def cam_fixings():
    r=TD['cam_bore_radius']+7
    return [(r*math.cos(a),r*math.sin(a)) for a in (0,2*math.pi/3,4*math.pi/3)]

@cached_shape
def hall_rotor():
    q=oil_ring(89,32.2,1.8,(-198.6,0,0),'x')
    # VW SSP 209, fig. 209_54: seven pickup teeth. Angular offsets
    # estimated for illustration, not an engine management timing map.
    for a in (0,90,180,270):
        slot=box(4,12,18,(-198.6,32,0)).edges('|X').fillet(5)
        q=q.cut(slot.rotate((0,0,0),(1,0,0),a+45))
    for a in (0,90,108,180,207,270,306):
        arc=9
        tooth=cq.Workplane('XY').polyline([(-199.5,43),(-199.5,52),(-197.7,52),(-197.7,43)]).close()
        q=q.union(tooth.revolve(arc,(0,0),(1,0)).rotate((0,0,0),(1,0,0),a))
    return q

@cached_shape
def pump_rotor():
    # Shaft and swept-back vanes share the water wheel phase.
    q=cyl(4.8,43,(-205,0,0),"x").union(cyl(8.05,6,(-223.5,0,0),"x"))
    q=q.union(cyl(13.5,2,(-188,0,0),'x')).union(cyl(6,10,(-184,0,0),'x'))
    for i in range(7):
        vane=(cq.Workplane('YZ',origin=(-187.5,0,0)).moveTo(4,0)
              .threePointArc((9,-.7),(12,-4)).lineTo(12.8,-3.2)
              .threePointArc((9,.8),(4,1.3)).close().extrude(8))
        q=q.union(vane.rotate((0,0,0),(1,0,0),i*360/7))
    return q

@cached_shape
def pump_bearing():
    race=oil_ring(16,9.8,29,(-205.5,0,0),'x')
    for x in (-220,-191):
        race=race.cut(oil_ring(14.6,11.4,2,(x,0,0),'x'))
    return race

def guard_shapes():
    return dict(timing_upper=guard_piece(2),timing_middle=guard_piece(1),
                timing_lower=guard_piece(0),timing_back=rear_guard(),
                guard_clip=guard_clip(),guard_screw=timing_bolt(2.5,56),
                guard_grommet=guard_grommet(),timing_support=timing_support(),
                support_bolt=timing_bolt(4,80),
                water_bearing=pump_bearing(),
                water_seal=oil_ring(16,9.8,1,(-190.5,0,0),'x').edges('>X').chamfer(.25),
                pump_o_ring=oil_ring(31.8,29.8,1,(-189.5,0,0),'x'),
                water_bolt=timing_bolt(2,11))

def guard_poses():
    for k in ('timing_upper','timing_middle','timing_lower','timing_back','timing_support'):
        yield k,k,(0,0,0)
    for i,(y,z) in enumerate(CLIPS,1):
        yield 'guard_clip',f'guard_clip_{i}',(-250.5,y,z)
    for i,(y,z) in enumerate(GUARD_SCREWS,1):
        yield 'guard_screw',f'guard_screw_{i}',(-249.5,y,z)
    yield 'guard_grommet','guard_grommet',(-192,45,354)
    for i,(y,z) in enumerate(SUPPORT_YZ,1):
        yield 'support_bolt',f'support_bolt_{i}',(-261.5,y,z)
    for k in ('water_bearing','water_seal','pump_o_ring'):
        yield k,k,(0,*TIMING_SEATS[1])
    y,z=TIMING_SEATS[1]
    for i,(dy,dz) in enumerate(PUMP_BOLTS,1):
        yield 'water_bolt',f'water_bolt_{i}',(-192,y+dy,z+dz)

def timing_service_shapes():
    return dict(cam_driver=cam_driver(),cam_screw=timing_bolt(3,15),
                crank_center=timing_bolt(7,44),cam_center=timing_bolt(5,28),
                hall_rotor=hall_rotor(),pump_rotor=pump_rotor())

def timing_service_motion():
    # Initial position, local phase, speed relative to crank. Offset
    # screws orbit the cam axis together with the slotted driver.
    motion=wheel_kinematics(timing_layout()[0],TD)
    phase,ratio=motion['timing_cam_sprocket']
    for k,x in [('cam_driver',0),('cam_center',-237),('hall_rotor',0)]:
        yield k,k,(x,0,CAM_Z),phase,ratio
    for i,(y,z) in enumerate(cam_fixings(),1):
        yield 'cam_screw',f'cam_screw_{i}',(-237,y,CAM_Z+z),phase,ratio
    yield 'crank_center','crank_center',(AM['damper_x']-AM['damper_width']/2,0,0),0,-1
    yield 'pump_rotor','pump_rotor',(0,*TIMING_SEATS[1]),*motion['timing_water_pump']

def timing_service_poses(deg):
    for key,name,(x,y,z),phase,ratio in timing_service_motion():
        angle=phase+deg*ratio
        if key=='cam_screw':
            a=math.radians(angle)
            y,z=y*math.cos(a)-(z-CAM_Z)*math.sin(a),CAM_Z+y*math.sin(a)+(z-CAM_Z)*math.cos(a)
        yield key,name,(x,y,z),angle


def timing_shapes():
    return {'timing_crank_sprocket':timing_sprocket(TD['crank_teeth'],TD['crank_bore_radius']),
            'timing_cam_sprocket':timing_sprocket(TD['cam_teeth'],TD['cam_bore_radius']),
            'timing_tensioner':timing_roller(TD['tensioner_radius']),
            'timing_idler':timing_roller(TD['idler_radius']),
            'timing_tensioner_inner_sleeve':roller_inner_sleeve(TD['roller_bore_radius'],TD['sprocket_face_width'],1.5),
            'timing_idler_inner_sleeve':roller_inner_sleeve(TD['roller_bore_radius'],TD['sprocket_face_width'],1.5),
            'timing_tensioner_stud':timing_fastener(True),
            'timing_idler_bolt':timing_fastener(False),
            'timing_pump_body':timing_pump_body(),
            'timing_water_pump':timing_pump(),
            'timing_belt':timing_belt()}

def timing_poses(deg):
    x=TD['belt_x']
    path,centers=timing_layout()
    motion=wheel_kinematics(path,TD)
    for k,i in [('timing_crank_sprocket',0),('timing_cam_sprocket',2),
                ('timing_tensioner',4),('timing_idler',3),('timing_water_pump',1)]:
        phase,ratio=motion[k]
        yield k,k,(x,*centers[i]),phase+ratio*deg
    for name,i in [('timing_tensioner_inner_sleeve',4),('timing_idler_inner_sleeve',3),
                   ('timing_tensioner_stud',4),('timing_idler_bolt',3),('timing_pump_body',1)]:
        yield name,name,(x,*centers[i]),0
    yield 'timing_belt','timing_belt',(x,0,0),0

LM=S['lubrication_model']

def sump_top():
    return S['cast_block_model']['rail_bottom']-LM['gasket_thickness']

def pan_blank(inner):
    """Outside or casting core. X+ opens onto the lower 02Q ears."""
    s=LM['sump_wall'] if inner else 0
    floor=LM['sump_bottom']+(LM['sump_floor'] if inner else 0)
    lip=sump_top()-LM['sump_flange_thickness']
    x=END_FACE-s
    w=87-s
    a=178-s
    b=85-s
    c=104-s
    # Two deep returns flank the drain. All other sockets break into
    # shallow flutes or lie outside the reservoir in the end flanges.
    r=11+s
    q=(cq.Workplane('XY',origin=(0,0,floor))
       .polyline([(-x,-34),(-182+s,-53),(-182+s,-71),(-166,-w),(154,-w),
                  (a,-61),(a,59),(154,b),(48-s,b),(48-s,c),(14+r,c),(14+r,81)])
       .threePointArc((14,81-r),(14-r,81)).lineTo(14-r,c).lineTo(-38+r,c).lineTo(-38+r,81)
       .threePointArc((-38,81-r),(-38-r,81)).lineTo(-38-r,c)
       .polyline([(-78+s,c),(-78+s,b),(-166,b),(-182+s,71),(-182+s,53),(-x,34)],includeCurrent=True)
       .close().extrude(lip-floor))
    flutes=[cyl(9+s,lip-floor+2,(u,v,(lip+floor)/2)).val()
            for u,v in PAN_FIXINGS if v==-89 or u in (-144,-100,69,122)]
    q=q.cut(cq.Compound.makeCompound(flutes)).edges('|Z').fillet(3.4 if inner else 5.6)
    # The radiator-side shelf turns down through two tangent R10 arcs.
    # Move the inner floor with it to keep a hollow pan under the tray.
    dy=math.sqrt(10**2-4**2)
    relief=(cq.Workplane('YZ',origin=(-211,0,floor)).moveTo(-120,-1)
            .lineTo(-120,12).lineTo(-47,12).threePointArc((-43,2+dy),(-39,8))
            .lineTo(-36,4).threePointArc((-32,10-dy),(-28,0)).lineTo(-28,-1).close().extrude(422))
    return q.cut(relief).edges('<Z').fillet(4 if inner else 7)


def sender_pocket(radius,roof,fillet):
    # Open toward the loom, on the manifold side.
    x,y,_=LM['sender_xyz']
    z=LM['sump_bottom']-2
    return (cq.Workplane('XY',origin=(x,y,z)).moveTo(-radius,100).lineTo(-radius,0)
            .threePointArc((0,-radius),(radius,0)).lineTo(radius,100).close()
            .extrude(roof-z).edges('>Z').fillet(fillet))


def pan_flange(core):
    c=S['cast_block_model']
    length,width=c['rail_length'],c['rail_width']
    h,border=LM['sump_flange_thickness'],LM['sump_flange_border']
    z=sump_top()-h/2
    band=box(length,width,h,(0,0,z)).edges('|Z').fillet(12).edges('<Z').fillet(.8)
    # Continue the cored profile up into the flange. A rectangular
    # opening alone would break through the two receding end walls.
    opening=box(length-2*border,width-2*border,h+2,(0,0,z))
    opening=opening.intersect(core.translate((0,0,h+1)))
    for x in TRAY_TABS:
        for side in (-1,1):
            opening=opening.cut(box(14,9,h+2,(x,side*83,z)).edges('|Z').fillet(3))
    # A shallow scallop continues the inclined blade clearance below
    # the block. Stop inboard of the sealant and the adjacent M6 hole.
    band=band.cut(opening).cut(dip_section(3.5,84,98))
    return pan_drillings(band,z,h+2)


def pan_ribs(q):
    lip=sump_top()-LM['sump_flange_thickness']
    # Drafted fins run out into the front wall. Central webs are shorter.
    for x,end in ((-158,-148),(-124,-180),(-83,-160),(25,-151),(65,-175),(102,-155),(114,-172)):
        rib=(cq.Workplane('YZ',origin=(x-1.8,0,0))
             .polyline([(-86,lip),(-94,lip),(-89,end),(-86,end-5)])
             .close().extrude(3.6).edges('|X').fillet(1.1))
        q=q.union(rib)
    # Support the lower 02Q bosses with thin ribs, leaving the vertical
    # sockets between them open. Two horizontal blind seats, N34-11723.
    for y,z in PAN_BELL_SEATS:
        start=159 if y>0 else 176
        q=q.union(q_axial(start,END_FACE,10,y,z).edges('<X').fillet(2))
        for sign in (-1,1):
            wall=q_web(start,END_FACE-1,(y+sign*7,z),(y+sign*9,lip+1),3)
            q=q.union(wall)
        q=q.cut(q_axial(END_FACE-11,END_FACE+1,5.15,y,z))
    # The front return has a cored gusset below the corner. Keep
    # the third corner undrilled on this two-fastener installation.
    return_pad=(cq.Workplane('XZ',origin=(0,-83,0))
                .polyline([(149,lip),(END_FACE,lip),(END_FACE,-165),
                           (185,-165),(173,-138),(149,-127)])
                .close().extrude(10).edges('|Y').fillet(4))
    window=(cq.Workplane('XZ',origin=(0,-80,0))
            .polyline([(161,-115),(193,-115),(193,-151),(182,-131),(161,-123)])
            .close().extrude(17).edges('|Y').fillet(2))
    q=q.union(return_pad.cut(window))
    # Timing end has a cast boss and short cast stays.
    q=q.union(q_axial(-END_FACE,-188,9.5,32,-177))
    for side in (-1,1):
        gusset=(cq.Workplane('XZ',origin=(0,side*69+2,0))
                .polyline([(-196,lip+1),(-179,lip+1),(-179,-169),(-186,-169)])
                .close().extrude(4).edges('|Y').fillet(1.25))
        q=q.union(gusset)
    for y in (-4,7):
        q=q.union(box(6,3,61,(180,y,lip-30)).edges('|Z').fillet(1))
    return q


@cached_shape
def oil_sump():
    # Close the tops of the three rear projections below the seal.
    shoulder=(cq.Workplane('YZ',origin=(-90,0,0))
              .polyline([(84,-106),(112,-106),(112,-124),(93,-116)])
              .close().extrude(150))
    core=pan_blank(True).cut(shoulder)
    x,y,z=LM['sender_xyz']
    # Back up the recessed pad inside the casting before cutting the
    # connector channel. Keep each screw blind on its own domed post.
    q=pan_blank(False).cut(core.cut(sender_pocket(45,z+6,5)))
    q=q.union(pan_flange(core))
    q=pan_ribs(q)
    for bx,by in SENSOR_FEET:
        post=cyl(6,27,(bx,by,z+13.5)).edges('>Z').fillet(4)
        q=q.union(post)
    q=q.cut(sender_pocket(41.5,z,2.5)).cut(cyl(20,14,(x,y,z+4)))
    for bx,by in SENSOR_FEET:
        q=q.cut(cyl(3.15,25,(bx,by,z+11.5)))
    # Two small lands pick up the service clips on the rear wall.
    for height in CLIP_HEIGHTS:
        pad=box(20,6,17,(x,86,height)).edges('|Y').fillet(3)
        q=q.union(pad)
    # Side drain is carried by the centre finger. Its bore opens to
    # the wet side of the wall, with the washer recessed at the face.
    x,y,z=LM['drain_xyz']
    h=LM['drain_stem_length']
    q=q.union(cyl(12,h,(x,y-h/2,z),'y').edges('<Y').fillet(2))
    bore=(LM['drain_stem_diameter']+LM['drain_diametral_clearance'])/2
    q=q.cut(cyl(bore,h+2,(x,y-h/2,z),'y')).cut(cyl(10.2,2,(x,y,z),'y'))
    _,py,pz=pump_centers()[0]
    wall=LM['sump_wall']
    return q.cut(cyl(LM['oil_drive_pump_wall_bore_radius'],wall+2,(-END_FACE+wall/2,py,pz),'x'))

@cached_shape
def oil_sump_gasket():
    c=S['cast_block_model']
    # S17-0124 shows a continuous silicone bead inboard of the fasteners.
    # The workshop's 2–3 mm refers to application. This compressed section
    # and the small menisci retain the existing estimated 1 mm joint.
    h=LM['gasket_thickness']
    z=c['rail_bottom']-h/2
    def bead_boundary(inset):
        x=c['rail_length']-12-2*inset
        y=c['rail_width']-12-2*inset
        q=box(x,y,h,(0,0,z)).edges('|Z').fillet(4-inset)
        tools=[cyl(3.45+inset,h+2,(x0,y0,z)).val() for x0,y0 in PAN_FIXINGS]
        return q.cut(cq.Compound.makeCompound(tools)).edges('|Z').fillet(2+inset)
    bead=bead_boundary(0).cut(bead_boundary(2.4))
    return bead.edges('not |Z').fillet(.28)

@cached_shape
def oil_drain_plug():
    x,y,z=LM['drain_xyz']
    h=LM['drain_stem_length']
    head=LM['drain_head_thickness']
    stem=cyl(LM['drain_stem_diameter']/2,h,(x,y-h/2,z),'y').edges('<Y').chamfer(.75)
    seat=cyl(11.5,1.5,(x,y+.75,z),'y')
    hexhead=(cq.Workplane('XZ',origin=(x,y+head,z)).polygon(6,LM['drain_head_diameter'])
             .extrude(head-1).edges('>Y').chamfer(.6))
    return stem.union(seat).union(hexhead)


def pickup_centerline():
    """Tangent vertical leg, quarter-circle bend, horizontal outlet."""
    x,y=LM['pickup_strainer_xy']
    z=LM['pickup_inlet_z']
    r=LM['pickup_bend_radius']
    ox,oy,oz=LM['pickup_outlet_xyz']
    turn_z=oz-r
    # The validated packaging has the inlet exactly at the bend start;
    # allow a straight inlet leg if the seed is changed later.
    assert abs(oy-y)<1e-9 and turn_z>=z and ox<x-r
    start=cq.Vector(x,y,z)
    a=cq.Vector(x,y,turn_z)
    mid=cq.Vector(x-r+r/math.sqrt(2),y,turn_z+r/math.sqrt(2))
    b=cq.Vector(x-r,y,oz)
    end=cq.Vector(ox,oy,oz)
    edges=[]
    if turn_z-z>1e-7:
        edges.append(cq.Edge.makeLine(start,a))
    edges.extend([cq.Edge.makeThreePointArc(a,mid,b),cq.Edge.makeLine(b,end)])
    return cq.Wire.assembleEdges(edges)

def pickup_sweep(radius):
    x,y=LM['pickup_strainer_xy']
    z=LM['pickup_inlet_z']
    return cq.Workplane('XY',origin=(x,y,z)).circle(radius).sweep(
        pickup_centerline(),isFrenet=False)

@cached_shape
def oil_pickup_tube():
    # Swept concentric annulus: open at both end faces.
    x,y=LM['pickup_strainer_xy']
    z=LM['pickup_inlet_z']
    return (cq.Workplane('XY',origin=(x,y,z))
            .circle(LM['pickup_tube_od']/2).circle(LM['pickup_tube_id']/2)
            .sweep(pickup_centerline(),isFrenet=False))

def strainer_holes():
    pitch=LM['pickup_perforation_pitch']
    limit=LM['pickup_perforation_max_radius']
    n=int(limit/pitch)
    return [(i*pitch,j*pitch) for i in range(-n,n+1)
            for j in range(-n,n+1) if math.hypot(i*pitch,j*pitch)<=limit]

@cached_shape
def oil_pickup_strainer():
    x,y=LM['pickup_strainer_xy']
    z=LM['pickup_strainer_bottom']
    h=LM['pickup_strainer_height']
    r=LM['pickup_strainer_diameter']/2
    wall=LM['pickup_strainer_wall']
    # Hollow cup with solid rim and roof; tube seats against the roof
    # around the central suction port.
    q=cyl(r,h,(x,y,z+h/2))
    q=q.cut(cyl(r-wall,h-2*wall,(x,y,z+h/2)))
    q=q.cut(cyl(LM['pickup_tube_id']/2,wall+2,(x,y,z+h-wall/2)))
    for dx,dy in strainer_holes():
        q=q.cut(cyl(LM['pickup_perforation_diameter']/2,wall+2,
                    (x+dx,y+dy,z+wall/2)))
    return q

def pump_centers():
    x=LM['pump_gear_x']
    z=LM['pump_center'][2]
    r=LM['pump_gear_pitch_radius']
    return ((x,-r,z),(x,r,z))

def pump_front():
    return LM['pump_center'][0]-LM['pump_dimensions'][0]/2

def pump_chamber_void():
    front=pump_front()
    depth=LM['pump_chamber_depth']
    q=None
    for _,y,z in pump_centers():
        chamber=cyl(LM['pump_chamber_radius'],depth+1,(front+(depth-1)/2,y,z),'x')
        q=chamber if q is None else q.union(chamber)
    return q

def pump_suction_void():
    # Opens into the upper side of the two intersecting chamber bores.
    x,y,z=LM['pickup_outlet_xyz']
    start=LM['pump_gear_x']
    return cyl(LM['pump_suction_diameter']/2,x-start+1,(start+(x-start+1)/2,y,z),'x')

def pump_discharge_void():
    # Separate lower port; future discharge gallery remains provisional.
    x=LM['pump_gear_x']
    z=LM['pump_center'][2]
    bottom=z-LM['pump_dimensions'][2]/2
    end=z-5
    return cyl(LM['pump_discharge_diameter']/2,end-bottom+1,(x,0,(bottom+end-1)/2))

@cached_shape
def oil_pump_housing():
    q=box(*LM['pump_dimensions'],LM['pump_center'])
    q=q.cut(pump_chamber_void()).cut(pump_suction_void()).cut(pump_discharge_void())
    front=pump_front()
    for _,y,z in pump_centers():
        q=q.cut(cyl(LM['pump_shaft_bore_radius'],18,(front+9,y,z),'x'))
    q=pump_registers(q)
    for y in (-16,16):
        q=q.cut(cyl(2.7,44,(-163,y,-135)))
    q=q.cut(cyl(5.6,20,(-144,19,-143),'y'))
    # Preserve inner and outer metal lands under the 14/18 mm tube end.
    q=q.cut(oil_ring(17.4,15.4,2.5,LM['pickup_outlet_xyz'],'x'))
    return q

@cached_shape
def oil_pump_cover():
    _,w,h=LM['pump_dimensions']
    t=LM['pump_cover_thickness']
    front=pump_front()
    z=LM['pump_center'][2]
    q=box(t,w,h,(front-t/2,0,z))
    for _,y,z in pump_centers():
        q=q.cut(cyl(LM['pump_shaft_bore_radius'],t+2,(front-t/2,y,z),'x'))
    return pump_registers(q)

@cached_shape
def oil_pump_gear(drive=False):
    # Narrow clearance-fit radial lobes, NOT involute/conjugate teeth.
    n=LM['pump_gear_teeth']
    samples=LM['pump_gear_samples_per_tooth']
    period=2*math.pi/n
    points=[]
    for j in range(n*samples):
        a=j*2*math.pi/(n*samples)
        u=(a+period/2)%period-period/2
        half=LM['pump_tooth_half_angle']
        f=(1+math.cos(math.pi*u/half))/2 if abs(u)<half else 0
        r=LM['pump_gear_root_radius']+(LM['pump_gear_tip_radius']-LM['pump_gear_root_radius'])*f
        points.append((r*math.cos(a),r*math.sin(a)))
    w=LM['pump_gear_width']
    q=cq.Workplane('YZ').polyline(points).close().extrude(w).translate((-w/2,0,0))
    lo=LM['pump_shaft_x_min']-LM['pump_gear_x']
    if drive:
        lo=LM['oil_drive_pump_extension_x'][0]-LM['pump_gear_x']
    hi=LM['pump_shaft_x_max']-LM['pump_gear_x']
    q=q.union(cyl(LM['pump_shaft_radius'],hi-lo,((hi+lo)/2,0,0),'x'))
    if drive:
        q=q.cut(cyl(2.1,11,(lo+4.5,0,0),'x'))
    return q

def oil_drive_radius():
    return LM['oil_drive_crank_teeth']*LM['oil_drive_pitch']/(2*math.pi)

def oil_drive_layout():
    """Exact tangent/arc chain envelope, adjusted to integer pitch length."""
    _,py,pz=pump_centers()[0]
    r=oil_drive_radius()
    radii=(r,r,-LM['oil_drive_shoe_pitch_radius'])
    target=LM['oil_drive_links']*LM['oil_drive_pitch']
    def at(y):
        centers=((0,0),(py,pz),(y,LM['oil_drive_shoe_z']))
        return solve_path(centers,radii),centers
    lo,hi=LM['oil_drive_shoe_y_bracket']
    assert at(lo)[0].length>=target>=at(hi)[0].length
    for _ in range(50):
        mid=(lo+hi)/2
        path,centers=at(mid)
        if abs(path.length-target)<1e-9:
            return path,centers
        if path.length>target: lo=mid
        else: hi=mid
    raise ValueError('oil chain length did not converge')

@cached_shape
def oil_drive_sprocket(bore):
    n=LM['oil_drive_crank_teeth']
    r=oil_drive_radius()
    points=[]
    for j in range(n*16):
        a=2*math.pi*j/(n*16)
        rr=r+LM['oil_drive_root_offset']+(LM['oil_drive_tip_offset']-LM['oil_drive_root_offset'])*(1+math.cos(n*a))/2
        points.append((rr*math.cos(a),rr*math.sin(a)))
    w=LM['oil_drive_width']
    return cq.Workplane('YZ').polyline(points).close().extrude(w).translate((-w/2,0,0)).cut(cyl(bore,w+2,axis='x'))

def oil_drive_chain():
    path,_=oil_drive_layout()
    w=LM['oil_drive_width']
    half=LM['oil_drive_thickness']/2
    outer=belt_wire(path,-half,-w/2)
    inner=belt_wire(path,half,-w/2)
    solid=cq.Solid.extrudeLinear(outer,[inner],cq.Vector(w,0,0))
    return cq.Workplane('XY').newObject([solid]).translate((LM['oil_drive_x'],0,0))

def oil_drive_chain_tensioner():
    _,centers=oil_drive_layout()
    r=LM['oil_drive_shoe_pitch_radius']-LM['oil_drive_thickness']/2-LM['oil_drive_shoe_clearance']
    # Fixed shoe with estimated end plate and support on the lower skirt.
    x=LM['oil_drive_x']
    y,z=centers[2]
    w=LM['oil_drive_width']
    q=cyl(r,w+2,(x,y,z),'x')
    # Keep the guide surface and chain clearance intact. The dogleg sits
    # behind the chain and reaches the solid land below the crank opening.
    foot=-S['cast_block_model']['rail_length']/2
    q=q.union(cyl(6,8,(x+7,y,z),'x'))
    q=q.union(box(7,12,34,(x+10,y,-79)).edges('|X').fillet(5))
    q=q.union(cyl(6,foot-x-10,((x+10+foot)/2,y,-91),'x'))
    q=q.union(cyl(5,3,(x-w/2-2,y,z),'x'))
    return q.cut(cq.Workplane('YZ').polygon(6,5).extrude(6).translate((x-w/2-3.5,y,z)))

def oil_drive_phases():
    path,_=oil_drive_layout()
    p=LM['oil_drive_pitch']
    r=oil_drive_radius()
    distance=0
    phases=[]
    for i,segment in enumerate(path.segments):
        if i in (0,2):
            phases.append(math.degrees((segment.start_angle-distance/r-math.pi/LM['oil_drive_crank_teeth'])%(p/r)))
        distance+=segment.length
    return phases

def pump_shapes():
    return {'pump_sprocket_bolt':oil_screw(2,9).rotate((0,0,0),(0,1,0),90),
            'oil_pump_drive_gear':oil_pump_gear(True),
            'oil_pump_driven_gear':oil_pump_gear(),
            'oil_drive_crank_sprocket':oil_drive_sprocket(LM['oil_drive_crank_extension_radius']+.05),
            'oil_drive_pump_sprocket':oil_drive_sprocket(LM['pump_shaft_radius']+.05)}

def pump_poses(deg):
    a,b=pump_centers()
    yield 'oil_pump_drive_gear','oil_pump_drive_gear',a,-deg
    yield 'oil_pump_driven_gear','oil_pump_driven_gear',b,deg+180/LM['pump_gear_teeth']
    phases=oil_drive_phases()
    x=LM['oil_drive_x']
    yield 'oil_drive_crank_sprocket','oil_drive_crank_sprocket',(x,0,0),phases[0]-deg
    yield 'oil_drive_pump_sprocket','oil_drive_pump_sprocket',(x,a[1],a[2]),phases[1]-deg
    yield 'pump_sprocket_bolt','pump_sprocket_bolt',(LM['oil_drive_pump_extension_x'][0],a[1],a[2]),-deg

def filter_feed_void():
    x,y=LM['filter_xy']
    z=LM['filter_bottom']
    # Dirty feed below the cartridge; preserve the narrow annular gap.
    return cyl(LM['filter_port_radius'],abs(y+95)+1,(x+LM['filter_feed_x_offset'],(y-95)/2,z),'y')

def filter_return_drills():
    x,y=LM['filter_xy']
    x+=LM['filter_return_x_offset']
    level=LM['filter_bottom']
    r=LM['filter_port_radius']
    # Independent intersecting drill tools avoid a fragile equal-radius
    # perpendicular-cylinder fuse before subtracting from the casting.
    a=cyl(r,abs(y+95)+1,(x,(y-95)/2,level),'y')
    top=LM['filter_element_bottom']+6
    # Estimated drill overrun. Ending exactly at the cross-bore tangent
    # left an unorientable cylindrical face after a STEP round trip.
    low=level-r-1
    b=cyl(r+.2,top-low,(x,y,(low+top)/2))  # Avoid tangency with transverse drilling.
    return a,b


def filter_return_void():
    a,b=filter_return_drills()
    return a.union(b)

@cached_shape
def filter_holder_gasket():
    # S17-0162 item 2. Single pressed web with asymmetric clipped corners,
    # four fixing holes and separated windows. Adapted to the model's ports.
    outline=[(57,98),(143,98),(143,27),(121,15),(90,11),(57,19)]
    q=(cq.Workplane('XZ',origin=(0,-94.5,0)).polyline(outline)
       .close().extrude(.5).edges('|Y').fillet(3))
    for x,z in FILTER_FIXINGS:
        q=q.cut(cyl(3.75,2,(x,-95,z),'y'))
    for x,z,w,h in ((79,80,35,20),(121,80,35,20),(119,54,21,17),(86,54,24,13)):
        q=q.cut(box(w,2,h,(x,-95,z)).edges('|Y').fillet(4))
    for key in ('filter_feed_x_offset','filter_return_x_offset'):
        x=LM['filter_xy'][0]+LM[key]
        q=q.cut(cyl(6.5,2,(x,-95,LM['filter_bottom']),'y'))
    return q


# Local oil cooler interface in the estimated saddle below the canister.
COOLER_CENTER=(100,-134)
COOLER_PORTS=((86,-132),(114,-132))


@cached_shape
def oil_filter_adapter():
    """Integrated reusable canister and side mounting foot."""
    x,y=LM['filter_xy']
    z=LM['filter_bottom']
    r=LM['filter_housing_radius']
    h=LM['filter_housing_height']
    w=LM['filter_wall']
    # Keep the clean return below the element in a thick base.
    q=cyl(r,h,(x,y,z+h/2))
    # Estimated rounded mounting-foot corners; retain the block-side
    # planar contact core and cut both oil passages after the union.
    foot=box(62,35,46,(x,-112.5,40)).edges('|Y').fillet(2)
    q=q.union(foot)
    # Cast saddle between the block, canister and cooler. Keep both
    # galleries open and leave a tunnel around the turbo feed elbow.
    q=q.union(box(87,11,79,(100,-102.5,59.5)).edges('|Y').fillet(9))
    # Machined edges of the mounting face and cross ribs over its windows.
    for sx in (61.5,138.5):
        q=q.union(box(10,9,62,(sx,-99.5,60)).edges('|Y').fillet(3))
    for sz in (38,66,94):
        q=q.union(box(78,10,5,(100,-100,sz)).edges('|Y').fillet(2))
    q=q.union(box(6,10,60,(100,-100,65)).edges('|Y').fillet(2))
    q=q.union(box(54,22,76,(100,-122,1)).edges('|Z').fillet(6))
    q=q.union(box(68,36,7,(100,-129,-33.5)).edges('|Z').fillet(8))
    for x0,z0 in FILTER_FIXINGS:
        q=q.union(cyl(8,15,(x0,-102.5,z0),'y'))
        q=q.cut(cyl(3.7,17,(x0,-102.5,z0),'y'))
        q=q.cut(cyl(7.2,8,(x0,-114,z0),'y'))
    for z0 in (28,108,161,175):
        q=q.union(cyl(42,5,(x,y,z0)).edges('%Circle').fillet(1))
    for a in range(0,360,60):
        rib=box(5,6,138,(40,0,99)).edges('|Z').fillet(2)
        q=q.union(rib.rotate((0,0,0),(0,0,1),a).translate((x,y,0)))
    q=q.union(cyl(11,17,(56.5,y,55),'x'))
    q=q.cut(cyl(5.1,21,(57,y,55),'x'))
    q=q.cut(oil_ring(83,78,2.4,(x,y,z+h)))
    # One circular seating land encloses both oil ports. Keep a separate
    # blind boss for the through plug, clear of the turbo feed pipe.
    q=q.union(cyl(25,7,(*COOLER_CENTER,-33.5)).edges('>Z').fillet(1))
    q=q.union(cyl(8,19,(*COOLER_CENTER,-27)))
    q=q.cut(oil_ring(46.4,37.5,3,(*COOLER_CENTER,-37)))
    q=q.cut(cyl(6,20,(*COOLER_CENTER,-28)))
    for x0,y0 in COOLER_PORTS:
        q=q.union(cyl(7.5,54,(x0,y0,-4)))
        q=q.cut(cyl(4.5,60,(x0,y0,-8)))
    # Dirty side via the retaining valve and the cooler. The return rises
    # separately to a shallow distribution pocket below the pleats.
    q=q.cut(cyl(3.5,12,(81,-132,22),'x'))
    q=q.cut(cyl(4.5,15,(114,-132,25)))
    q=q.cut(cyl(8,4,(118,-129,31)))
    q=q.cut(cyl(r-w,h-6+1,(x,y,z+6+(h-6+1)/2)))
    # Socket for the filter cap's lower O-ring and perforated standpipe.
    q=q.union(cyl(13,16,(x,y,z+12)).edges('>Z').fillet(1))
    q=q.cut(cyl(10.15,18,(x,y,z+13)))
    # Take clean oil from the center drilling through a bottom connection.
    q=q.union(cyl(9,15,(x,y,z-5)))
    q=q.cut(cyl(TM['turbo_oil_feed_id']/2,17,(x,y,z-6)))
    q=q.cut(filter_feed_void())
    for drill in filter_return_drills():
        q=q.cut(drill)
    return q

@cached_shape
def oil_filter():
    """Single connected pleated cartridge envelope; no porous-media CFD."""
    x,y=LM['filter_xy']
    z=LM['filter_element_bottom']
    h=LM['filter_element_height']
    r=LM['filter_element_od']/2
    ri=LM['filter_element_id']/2
    n=LM['filter_pleats']
    points=[]
    for j in range(n*2):
        a=math.pi*j/n
        rr=r if j%2==0 else r-LM['filter_pleat_depth']
        points.append((rr*math.cos(a),rr*math.sin(a)))
    q=cq.Workplane('XY').polyline(points).close().extrude(h).translate((x,y,z))
    return q.cut(cyl(ri,h+2,(x,y,z+h/2)))

# Oil service hardware. Shapes with several occurrences are built once.
SENSOR_FEET=[(LM['sender_xyz'][0]+31*math.cos(a),LM['sender_xyz'][1]+31*math.sin(a))
             for a in (-math.pi/2,math.pi/6,5*math.pi/6)]
CLIP_HEIGHTS=(-122,-154)
TRAY_TABS=(-122,95)

def oil_ring(od,id_,h,loc,axis='z'):
    return cyl(od/2,h,loc,axis).cut(cyl(id_/2,h+1,loc,axis))

def oil_screw(r,length):
    # Seating face at zero, shank along +Z.
    h=r*1.55
    shank=cyl(r,length,(0,0,length/2)).edges('>Z').chamfer(.4)
    flange=cyl(2*r,1,(0,0,-.5))
    head=cyl(1.65*r,h,(0,0,-h/2-.8)).edges('<Z').fillet(.5)
    socket=cq.Workplane('XY').polygon(6,r*1.8).extrude(h*.8).translate((0,0,-h-1))
    return shank.union(flange).union(head).cut(socket)

@cached_shape
def oil_level_sender():
    """G266 with three ears, ribbed base and a rear-facing connector."""
    x,y,z=LM['sender_xyz']
    plate=(cq.Workplane('XY',origin=(x,y,z-5))
           .polyline([(-34,21),(-31,-24),(-6,-38),(6,-38),(31,-24),
                      (34,21),(16,28),(-16,28)])
           .close().extrude(5).edges('|Z').fillet(8).edges('<Z').fillet(1))
    # The compressed 038 103 196 sits in a rebate in the sensor flange.
    q=plate.cut(cyl(24.7,4,(x,y,z-1))).union(cyl(20.2,4,(x,y,z-2)))
    for u,v in SENSOR_FEET:
        q=q.cut(cyl(3.2,8,(u,v,z-3)))
    cover=box(49,39,5,(x,y-3,z-7.5)).edges('|Z').fillet(4).edges('<Z').fillet(1.5)
    q=q.union(cover)
    for dy in (-19,-15.5,-12,-8.5,-5):
        fin=box(45,1.6,2.5,(x,y+dy,z-11)).edges('|X and <Z').fillet(.7)
        q=q.union(fin)
    # The socket shell extends down the open side of the recessed pad.
    socket=box(23,43,12,(x,y+32,z-10.5)).edges('|Y').fillet(3)
    socket=socket.cut(box(19,22,8,(x,y+46,z-10.5)).edges('|Y').fillet(2))
    q=q.union(socket)
    for dx in (-5,0,5):
        q=q.union(box(1,14,1.2,(x+dx,y+41,z-10.5)))
    q=q.union(cyl(17,10,(x,y,z+5))).union(cyl(10,44,(x,y,z+31)).edges('>Z').fillet(2))
    for dz in (16,23,30,37,44):
        q=q.cut(box(22,9,3,(x,y,z+dz)))
    for u,v in SENSOR_FEET:
        q=q.cut(cyl(6.8,15,(u,v,z-12.5)))
    return q.cut(cyl(6,43,(x,y,z+32)))


# 03G 103 634 AF. The bore, tube, seal and blade share one tilted axis.
# Dimensions are estimated except the replacement stick length (incl. grip).
DIP_TOP_XY = (-136, -176)
DIP_LENGTH = 616
DIP_TIP_Z = -164


def dip_axis():
    direction = cq.Vector(0, .38, -1).normalized()
    return cq.Vector(4, -110.2, -20), direction


def dip_section(radius, start, end, inner=0):
    """Signed distances along the bore, zero on the machined seat."""
    face, direction = dip_axis()
    plane = cq.Plane(origin=face + direction * start, normal=direction)
    section = cq.Workplane(plane).circle(radius)
    if inner:
        section = section.circle(inner)
    return section.extrude(end - start)


def dipstick_register(body):
    casting = body.union(dip_section(11, 0, 54))
    # The sleeve stops in the counterbore. Only the blade enters the pan.
    drill = dip_section(6.15, -3, 44).union(dip_section(2.7, 43, 98))
    return casting.cut(drill)


def dip_end(z):
    face, direction = dip_axis()
    return face + direction * ((z - face.z) / direction.z)


def dip_route(top_z, end):
    # Tangent bends in front of G83 and the lower radiator hose.
    return formed_hose([(*DIP_TOP_XY, top_z), (*DIP_TOP_XY, 254),
                        (-38, -176, 175), dip_end(0).toTuple(),
                        end.toTuple()], 54)


def dip_height():
    # Vary just the straight upper run, measuring along the neutral axis.
    reference = 410
    length = dip_route(reference, dip_end(DIP_TIP_Z)).Length()
    return reference + DIP_LENGTH - length


def dip_path(radius, top_z, end):
    return (cq.Workplane('XY', origin=(*DIP_TOP_XY, top_z)).circle(radius)
            .sweep(dip_route(top_z, end), isFrenet=False))


def dip_tab():
    # Estimated attachment to the existing radiator-side boss at X4/Z52.
    eye = cyl(7.8, 5, (4, -109, 52), 'y')
    web = (cq.Workplane('XY', origin=(0, 0, 47))
           .polyline([(-2.3, -107), (2, -107), (-6.8, -135), (-11.6, -135)])
           .close().extrude(10).edges('|Z').fillet(.8))
    rib = (cq.Workplane('XY', origin=(0, 0, 51))
           .polyline([(-2, -108), (-6, -110), (-13, -134), (-9, -134)])
           .close().extrude(2))
    return eye.union(web).union(rib).cut(cyl(3.4, 9, (4, -110, 52), 'y'))


@cached_shape
def dip_guide():
    face, direction = dip_axis()
    z = dip_height() - 95
    shell = dip_path(6, z, face + direction * 40)
    shell = shell.union(dip_section(10, -4.5, -1)).union(dip_tab())
    shell = shell.union(cyl(8, 8, (*DIP_TOP_XY, z-4)))
    return shell.cut(dip_path(4, z+1, face + direction * 41))


@cached_shape
def dip_funnel():
    # Show the formed upper neck separately for catalog inspection.
    z = dip_height() - 95
    q = cyl(8, 48, (*DIP_TOP_XY, z+24))
    for dz in (2, 7, 37, 43):
        q = q.union(cyl(10, 3, (*DIP_TOP_XY, z+dz)).edges('%Circle').fillet(1))
    return q.cut(cyl(4, 52, (*DIP_TOP_XY, z+24)))


@cached_shape
def oil_dipstick():
    z = dip_height()
    q = dip_path(1.6, z-45, dip_end(DIP_TIP_Z))
    grip = cyl(9, 13, (*DIP_TOP_XY, z-40.5)).edges('>Z').fillet(2)
    loop = cq.Solid.makeTorus(16, 4, (*DIP_TOP_XY, z-20), (0, 1, 0))
    return q.union(grip).union(loop)


@cached_shape
def oil_baffle():
    q=box(318,144,2,(-3,0,-111)).edges('|Z').fillet(12)
    for x in (-120,-50,20,83,133):
        for y in (-44,44):
            q=q.cut(box(43,17,5,(x,y,-111)).edges('|Z').fillet(8))
    for y in (-68,62):
        q=q.union(box(303,3,5,(0,y,-109)))
    for x in (-38,14):
        q=q.cut(cyl(15,10,(x,81,-110)))
    for y in (-16,16):
        q=q.union(cyl(6,8,(-163,y,-110))).cut(cyl(2.7,10,(-163,y,-110)))
    for x in TRAY_TABS:
        for sign in (-1,1):
            q=q.union(box(10,11,4,(x,sign*75,-111)))
    return q

def pump_registers(q):
    for y in (-21,21):
        q=q.cut(cyl(3.1,9,(-189,y,-149),'x'))
    return q

@cached_shape
def oil_relief():
    q=oil_ring(11,6,18,(-144,19,-143),'y')
    q=q.union(cq.Workplane('XZ',origin=(-144,32,-143)).polygon(6,15).extrude(4))
    return q.cut(cyl(2,16,(-144,14,-143),'x'))

@cached_shape
def tension_spring():
    # Helical wire on the shoe pivot, behind the chain plane.
    path=cq.Wire.makeHelix(3,18,7.25)
    coil=cq.Workplane('XZ').center(7.25,0).circle(1).sweep(path,isFrenet=True)
    for z in (0,18):
        coil=coil.union(oil_ring(16.6,12,1.4,(0,0,z)))
    return coil.rotate((0,0,0),(0,1,0),90)

def sender_clip(upper):
    # Two vertical cable saddles against the rear lands above the socket.
    z=CLIP_HEIGHTS[0 if upper else 1]
    x=LM['sender_xyz'][0]
    tab=box(16,2,16,(x,90,z)).edges('|Y').fillet(2)
    eye=oil_ring(13,9,9,(x,96,z))
    return tab.union(eye).cut(box(6,7,13,(x,103,z)))


@cached_shape
def oil_filter_cap():
    x,y=LM['filter_xy']
    z=LM['filter_bottom']+LM['filter_housing_height']
    q=cyl(40,10,(x,y,z+5)).edges('>Z').fillet(5)
    q=q.union(cyl(42,3,(x,y,z+1.5)).edges('%Circle').fillet(.6))
    q=q.union(cq.Workplane('XY').polygon(6,36).extrude(9).edges('>Z').chamfer(1.3).translate((x,y,z+9)))
    for i in range(16):
        a=i*math.pi/8
        q=q.union(cyl(2.3,6,(x+39*math.cos(a),y+39*math.sin(a),z+5)).edges('>Z').fillet(1))
    # Raised annular moulding around the hex and recessed tool face.
    q=q.union(oil_ring(62,55,2.5,(x,y,z+10.4)).edges('>Z').fillet(.9))
    q=q.cut(cyl(11,2,(x,y,z+18)))
    # The second O-ring in S17-0162 sits on a stem inside the cartridge.
    # Retain a through bore with radial ports above the lower socket.
    tip=LM['filter_bottom']+6
    stem=cyl(10,z-tip+1,(x,y,(tip+z+1)/2)).edges('<Z').chamfer(.8)
    stem=stem.cut(cyl(6.5,z-tip+1,(x,y,(tip+z-1)/2)))
    stem=stem.cut(oil_ring(21,16,2.6,(x,y,37)))
    for i,level in enumerate(range(54,168,16)):
        stem=stem.cut(cyl(4,23,(x,y,level),'xy'[i%2]))
    return q.union(stem).cut(oil_ring(83,78,2.4,(x,y,z)))

@cached_shape
def plate_cooler():
    # Stamped plate envelope with rolled edges and two coolant necks.
    q=box(81,78,40,(100,-153,-57)).edges('|Z').fillet(11)
    for i in range(11):
        plate=box(86,83,1.9,(100,-153,-75.5+3.6*i)).edges('|Z').fillet(13)
        q=q.union(plate.edges('not |Z').fillet(.7))
    for x in (77,123):
        q=q.union(cyl(8,21,(x,-170,-27)))
        q=q.union(cyl(9,3,(x,-170,-21)).edges('%Circle').fillet(.8))
        q=q.cut(cyl(6,45,(x,-170,-36)))
    # A transverse coolant passage joins the necks. The two oil drillings
    # meet on a different side of the pack, bypassing the central plug.
    q=q.cut(cyl(6,46,(100,-170,-52),'x'))
    q=q.union(cyl(25,5,(*COOLER_CENTER,-39.5)))
    q=q.union(cyl(22,4,(*COOLER_CENTER,-75)))
    for x,y in COOLER_PORTS:
        q=q.cut(cyl(4.5,32,(x,y,-52)))
        q=q.cut(cyl(4,17,(x,-140,-62),'y'))
    q=q.cut(cyl(4,28,(100,-148,-62),'x'))
    for i in range(8):
        lug=box(2.5,3,2,(20.5,0,-37)).edges('|Z').fillet(.6)
        q=q.union(lug.rotate((0,0,0),(0,0,1),i*45).translate((*COOLER_CENTER,0)))
    q=q.cut(oil_ring(37,31,2,(*COOLER_CENTER,-77)))
    return q.cut(cyl(6,42,(*COOLER_CENTER,-57)))


@cached_shape
def cooler_face_gasket():
    # S17-0163. Recesses in the relieved inner circumference fit
    # around the retaining tabs. Positive clearance for the oil ducts.
    q=oil_ring(46,40,1.5,(0,0,0))
    for i in range(8):
        notch=box(3.2,3.4,3,(20.4,0,0)).edges('|Z').fillet(.6)
        q=q.cut(notch.rotate((0,0,0),(0,0,1),i*45))
    return q


@cached_shape
def oil_cooler_plug():
    # Flanged retaining bolt with external hex, integral stem and lower seat.
    q=cyl(5.8,54,(0,0,27)).edges('>Z').chamfer(.6)
    q=q.union(cyl(20,3,(0,0,-1.5)).edges('<Z').fillet(1.2))
    head=cq.Workplane('XY').polygon(6,26).extrude(9).edges('<Z').chamfer(1)
    return q.union(head.translate((0,0,-11)))

@cached_shape
def pressure_switch():
    q=oil_ring(10,3,11,(51.5,-145,55),'x')
    q=q.union(cq.Workplane('YZ',origin=(37,-145,55)).polygon(6,20).extrude(10))
    q=q.union(cyl(8,12,(32,-145,55),'x'))
    q=q.union(box(15,13,11,(21,-145,55)).edges('|X').fillet(3))
    q=q.cut(box(13,10,8,(19,-145,55)).edges('|X').fillet(2))
    return q.union(box(9,4,1,(22,-145,55)))

@cached_shape
def filter_check_valve():
    q=oil_ring(9.8,6,15,(76,-124,25),'y')
    q=q.union(cyl(3.4,3,(76,-128,25),'y'))
    return q.cut(cyl(2,12,(76,-120,25),'x'))

@cached_shape
def pan_bell_screw():
    # Nominal M10 x 50 from the 02Q flange table. Head details estimated.
    stem=q_axial(-50,0,5).edges('<X').chamfer(.7)
    flange=q_axial(0,2,10.5).edges('>X').fillet(.6)
    head=cq.Workplane('YZ',origin=(1,0,0)).polygon(6,18.5).extrude(8)
    return stem.union(flange).union(head.edges('>X').chamfer(.9))


def oil_hardware():
    return dict(
        drain_washer=oil_ring(20,14.2,1,LM['drain_xyz'],'y').translate((0,-.5,0)),
        pump_relief=oil_relief(), pickup_seal=oil_ring(17.4,15.4,1.25,LM['pickup_outlet_xyz'],'x').translate((-.625,0,0)),
        pump_screw=oil_screw(2.5,49), pan_screw=oil_screw(3,15),
        pan_bell_screw=pan_bell_screw(),
        windage_tray=oil_baffle(), plate_cooler=plate_cooler(),
        cooler_seal=cooler_face_gasket(),
        cooler_plug_seal=oil_ring(36.8,31.2,1,(0,0,0)),
        cap_stem_seal=oil_ring(20.3,16,2.4,(0,0,0)).edges('%Circle').fillet(.65),
        cap_seal=oil_ring(82.8,78.2,2.4,(100,-145,178)),
        holder_seal=filter_holder_gasket(),
        oil_dipstick=oil_dipstick(), dip_guide=dip_guide(),
        dip_seal=dip_section(8.9, -1, 0, 6.1),
        pressure_switch=pressure_switch(), level_sender=oil_level_sender(),
        sender_seal=oil_ring(49,41,3,LM['sender_xyz']).translate((0,0,-1.5)),
        pump_dowel=oil_ring(6,3,8,(0,0,0),'x'),
        tension_spring=tension_spring(), dip_funnel=dip_funnel(),
        upper_clip=sender_clip(True),lower_clip=sender_clip(False),
        filter_check=filter_check_valve(),switch_seal=oil_ring(16,10.1,1,(47.5,-145,55),'x'),
        cooler_plug=oil_cooler_plug(),holder_screw=oil_screw(3.5,22).rotate((0,0,0),(1,0,0),-90),
        sender_screw=oil_screw(3,28))

def oil_hardware_poses():
    for k in ('drain_washer','pump_relief','pickup_seal','windage_tray','plate_cooler',
              'cap_seal','oil_dipstick','dip_guide','dip_seal','pressure_switch',
              'level_sender','sender_seal','dip_funnel','upper_clip','lower_clip',
              'filter_check','switch_seal'):
        yield k,k,(0,0,0)
    yield 'tension_spring','tension_spring',(-221,oil_drive_layout()[1][2][0],-91)
    yield 'cooler_plug','cooler_plug',(*COOLER_CENTER,-77)
    yield 'cooler_plug_seal','cooler_plug_seal',(*COOLER_CENTER,-76.5)
    yield 'cooler_seal','cooler_seal',(*COOLER_CENTER,-36.25)
    yield 'cap_stem_seal','cap_stem_seal',(*LM['filter_xy'],37)
    yield 'holder_seal','holder_seal',(0,0,0)
    for i,sign in enumerate((-1,1),1):
        yield 'pump_screw',f'pump_screw_{i}',(-163,sign*16,-156)
        yield 'pump_dowel',f'pump_dowel_{i}',(-189,sign*21,-149)
    for i,(x,y) in enumerate(PAN_FIXINGS,1):
        yield 'pan_screw',f'pan_screw_{i}',(x,y,sump_top()-LM['sump_flange_thickness'])
    for i,(y,z) in enumerate(PAN_BELL_SEATS,1):
        yield 'pan_bell_screw',f'pan_bell_screw_{i}',(END_FACE+PAN_BELL_DEPTH,y,z)
    for i,(x,z) in enumerate(FILTER_FIXINGS,1):
        yield 'holder_screw',f'holder_screw_{i}',(x,-110,z)
    for i,(x,y) in enumerate(SENSOR_FEET,1):
        yield 'sender_screw',f'sender_screw_{i}',(x,y,LM['sender_xyz'][2]-5)

def lubrication_shapes():
    """Fixed physical solids in engine coordinates."""
    return {'oil_sump':oil_sump(),'oil_sump_gasket':oil_sump_gasket(),
            'oil_drain_plug':oil_drain_plug(),
            'oil_pickup_tube':oil_pickup_tube(),
            'oil_pickup_strainer':oil_pickup_strainer(),
            'oil_pump_housing':oil_pump_housing(),'oil_pump_cover':oil_pump_cover(),
            'oil_drive_chain':oil_drive_chain(),'oil_drive_chain_tensioner':oil_drive_chain_tensioner(),
            'oil_filter_adapter':oil_filter_adapter(),'oil_filter':oil_filter(),'oil_filter_cap':oil_filter_cap()}

def oil_flow_graph():
    """Directed illustrative graph; physical means a local modeled void only."""
    lm=LM
    nodes={}
    edges=[]
    def edge(a,b,points,kind,physical=False):
        if a in nodes: assert nodes[a]==list(points[0])
        if b in nodes: assert nodes[b]==list(points[-1])
        nodes[a]=list(points[0]);nodes[b]=list(points[-1])
        edges.append(dict(source=a,target=b,points=points,kind=kind,physical=physical))
    y=lm['gallery_block_y']; x=lm['filter_xy'][0]; fx=x+lm['filter_feed_x_offset']
    z=lm['filter_bottom']; dz=lm['gallery_dirty_z']; cz=lm['gallery_clean_z']; start=lm['gallery_x_min']
    hy=-abs(lm['gallery_head_y']); hz=HEAD_Z+lm['gallery_head_z_offset']; he=lm['gallery_head_x_extent']
    dx,dy=lm['gallery_drain_xy']
    sump=(*lm['pickup_strainer_xy'],lm['pickup_strainer_bottom']-5)
    pickup=(*lm['pickup_strainer_xy'],lm['pickup_inlet_z'])
    outlet=tuple(lm['pickup_outlet_xyz'])
    discharge=(lm['pump_gear_x'],0,lm['pump_center'][2]-lm['pump_dimensions'][2]/2)
    edge('sump','pickup',[sump,pickup],'suction',True)
    # Use samples of the actual swept tube centerline.
    wire=pickup_centerline()
    pts=[wire.positionAt(i/32).toTuple() for i in range(33)]
    pts[0]=pickup;pts[-1]=outlet
    edge('pickup','pump_in',pts,'suction',True)
    edge('pump_in','pump_out',[outlet,(-183.8,0,-124),discharge],'pressure')
    edge('pump_out','dirty_start',[discharge,(start,y,-105),(start,y,dz)],'pressure')
    edge('dirty_start','filter_in',[(start,y,dz),(fx,y,dz),(fx,y,z),(fx,-95,z)],'pressure',True)
    edge('filter_in','filter_dirty',[(fx,-95,z),(fx,-145,z)],'pressure',True)
    edge('filter_dirty','filter_clean',[(fx,-145,z),(x+36,-145,60),(x,-145,60)],'pressure')
    edge('filter_clean','filter_out',[(x,-145,60),(x,-145,z),(x,-95,z)],'pressure')
    feed=turbo_oil_wire(True)
    drain=turbo_oil_wire(False)
    for source,target,wire,forward,kind in (
            ('filter_clean','turbo_in',feed,False,'pressure'),
            ('turbo_out','turbo_block',drain,True,'return')):
        pts=[wire.positionAt(i/160).toTuple() for i in range(161)]
        if not forward: pts=[(x,-145,60),*reversed(pts)]
        edge(source,target,pts,kind,True)
    edge('turbo_in','turbo_out',[nodes['turbo_in'],nodes['turbo_out']],'return')
    edge('turbo_block','sump',[nodes['turbo_block'],sump],'return')
    edge('filter_out','main_start',[(x,-95,z),(x,y,z),(x,y,cz),(start,y,cz)],'pressure',True)
    nozzle=jet_path()
    for i,(jx,jy,jz) in enumerate(JET_SEATS,1):
        samples=[(nozzle.positionAt(t/16)+cq.Vector(jx,jy,jz)).toTuple() for t in range(17)]
        edge('main_start',f'jet_out_{i}',[(start,y,cz),(jx,y,cz),(jx,y,83),
             (jx,jy,83),(jx,jy+1.1,jz+3.5),(jx,jy+1.94,jz+3),
             (jx,jy+1.99,jz+1.65),(jx,jy+1.99,jz-3),*samples],'pressure',True)
        edge(f'jet_out_{i}','sump',[samples[-1],(jx,-30,87),(jx,-48,-90),sump],'return')
    edge('main_start','head_start',[(start,y,cz),(-160,y,110),(-he,hy,hz)],'pressure')
    edge('head_start','head_end',[(-he,hy,hz),(he,hy,hz)],'pressure',True)
    for i,bx in enumerate(MAIN_XS):
        bearing=(bx,0,HOUSING/2)
        edge('main_start',f'main_{i}',[(start,y,cz),(bx,y,cz),bearing],'pressure')
        edge(f'main_{i}','sump',[bearing,(bx,0,-110),sump],'return')
    for i,bx in enumerate(XS):
        port=(bx,-53,hz)
        # Branches from the longitudinal head gallery are physical locally;
        # the route from the common graph node includes the gallery itself.
        edge('head_start',f'head_port_{i}',[(-he,hy,hz),(bx,hy,hz),port],'pressure',True)
        edge(f'head_port_{i}','drain_top',[port,(dx,dy,HEAD_Z+21)],'return')
    edge('head_end','drain_top',[(he,hy,hz),(dx,dy,HEAD_Z+21)],'return')
    edge('drain_top','drain_bottom',[(dx,dy,HEAD_Z+21),(dx,dy,D-S['cast_block_model']['deck_thickness']-1)],'return',True)
    edge('drain_bottom','sump',[(dx,dy,D-S['cast_block_model']['deck_thickness']-1),(dx,dy,-110),sump],'return')
    return dict(nodes=nodes,edges=edges,status='illustrative; physical local voids and conceptual links, not hydraulic simulation')

TM=S['turbo_manifolds_model']

def exhaust_port_xs():
    return [x-inlet_side(x)*TM['exhaust_port_x_offset'] for x in XS]

def collector_z():
    return HEAD_Z+10

def exhaust_port_z():
    return HEAD_Z+TM['exhaust_port_z_offset']

def mouth_wire(intake,x,y,wall=0):
    w,h=TM['intake_mouth' if intake else 'exhaust_mouth']
    z=intake_port_z() if intake else exhaust_port_z()
    plane=cq.Workplane('XZ',origin=(x,y,z))
    if not intake:
        return plane.ellipse(w/2+wall,h/2+wall).val()
    wire=plane.rect(w+2*wall,h+2*wall).val()
    return wire.fillet2D(10+wall,wire.Vertices())

def passage(wires):
    return cq.Workplane(obj=cq.Solid.makeLoft(wires,ruled=True))

def head_manifold_face(q):
    # Recess the casting around the machined lands. Keep both sealing
    # footprints at Y=66 and leave the deck and upper rail uninterrupted.
    relief=box(364,3,72,(0,66,HEAD_Z+39)).edges('|Y').fillet(5)
    for intake in (True,False):
        land=_rear_side(port_flange(intake,5)).translate((0,-3.5,0))
        relief=relief.cut(land)
    # Estimated blind stud pilots on the intervening webs. Stop ahead
    # of the vertical head-bolt drillings and outside both port rows.
    for side in (-1,1):
        for dx,dz in ((45,55),(133,55),(85,13),(131,13)):
            x,z=side*dx,HEAD_Z+dz
            relief=relief.cut(cyl(8,5,(x,66,z),'y'))
            q=q.cut(cyl(3.5,9,(x,62.5,z),'y'))
    return q.cut(relief)

def port_flange(intake,t,gasket=False):
    # Narrow bridges between individual pads clear the opposite row.
    y=-66-t/2 if gasket else -67-t/2
    xs=intake_port_xs() if intake else exhaust_port_xs()
    z=intake_port_z() if intake else exhaust_port_z()
    w,h=TM['intake_mouth' if intake else 'exhaust_mouth']
    q=box(xs[-1]-xs[0],t,16 if intake else 10,(0,y,z))
    for x in xs:
        pad=box(w+6,t,h+6,(x,y,z)).edges('|Y').fillet(11)
        q=q.union(pad)
        if gasket:
            q=q.cut(passage([mouth_wire(intake,x,y+d) for d in (-t,t)]))
    return q

def exhaust_stud_xs():
    # Existing lower blind pilots on the head, in the crank frame.
    return (-131,-85,85,131)


def exhaust_stud_lands(q,gasket=False):
    t=TM['exhaust_gasket_thickness' if gasket else 'exhaust_flange_thickness']
    y=-66-t/2 if gasket else -67-t/2
    for x in exhaust_stud_xs():
        pad=cyl(7.5,t,(x,y,HEAD_Z+13),'y')
        root=box(14,t,14,(x,y,HEAD_Z+20))
        q=q.union(pad).union(root).cut(cyl(3.4,t+2,(x,y,HEAD_Z+13),'y'))
    return q


def exhaust_runner_points(x):
    # Retain the collector stations while moving the flange ends outboard.
    sign=1 if x<0 else -1
    return [(x,-67,exhaust_port_z()),(x,-71,exhaust_port_z()),
            (x+sign*16,-91,collector_z()),(x+sign*20,-102,collector_z()),
            (x+sign*28,TM['collector_y'],collector_z())]

def exhaust_runner(x,radius):
    pts=exhaust_runner_points(x)
    wall=0 if radius==TM['runner_inner_radius'] else 3
    return passage([mouth_wire(False,x,y,wall) for _,y,_ in pts[:2]]+
                   [cq.Workplane('XZ',origin=p).circle(radius).val() for p in pts[2:]])

def _legacy_turbine_center():
    return (0,TM['turbine_y'],HEAD_Z+TM['turbine_z_offset'])

def turbine_center():
    x,y,z=_legacy_turbine_center()
    return x,-y,z

def mul_direction(radius,angle_deg):
    a=math.radians(angle_deg)
    return radius*math.cos(a),radius*math.sin(a)

def turbine_neck(inner=False):
    center=_legacy_turbine_center()
    offset=TM['turbine_neck_offset']
    q=box(*TM['turbine_neck_inner' if inner else 'turbine_neck_outer'],
          tuple(a+b for a,b in zip(center,offset)))
    # Estimated R2 corner radii along the outer neck's gas-flow axis.
    # Leave the internal passage unchanged; the nominal wall is 4/5 mm.
    return q if inner else q.edges('|Y').fillet(2)

def exhaust_gas_voids():
    z=collector_z()
    cy=TM['collector_y']
    center=_legacy_turbine_center()
    # Planar collector cavity avoids intersecting long coaxial cylindrical faces.
    return ([exhaust_runner(x,TM['runner_inner_radius']) for x in exhaust_port_xs()]+
            [box(*TM['collector_inner'],(0,cy,z)).union(turbine_neck(True)),
             cyl(TM['turbine_cavity_radius'],TM['turbine_cavity_length'],center,'x'),
             cyl(TM['turbine_outlet_radius'],8,(-18,center[1],center[2]),'x')])

def exhaust_runner_cast_transition(x):
    # Preserve the original collector reinforcement 7 mm outside each cylinder.
    x-=math.copysign(TM['exhaust_port_x_offset']-7,x)
    sign=1 if x<0 else -1
    r=TM['runner_bend_radius']
    a=math.radians(TM['runner_bend_angle_deg'])
    wires=[]
    for y,extra in TM['runner_cast_transition_sections']:
        d=-67-y
        if d<=r*math.sin(a):
            angle=math.asin(d/r)
            px=x+sign*r*(1-math.cos(angle))
        else:
            angle=a
            px=x+sign*(r*(1-math.cos(a))+(d-r*math.sin(a))*math.tan(a))
        plane=cq.Plane(origin=(px,y,collector_z()),normal=(sign*math.sin(angle),-math.cos(angle),0),xDir=(math.cos(angle),sign*math.sin(angle),0))
        wires.append(cq.Workplane(plane).circle(TM['runner_outer_radius']+extra).val())
    return cq.Workplane('XY').newObject([cq.Solid.makeLoft(wires,False)])

def exhaust_collector_casting_blank():
    # Rounded cast log profile; preserve the flat axial end faces and cavity.
    return box(*TM['collector_outer'],(0,TM['collector_y'],collector_z())).edges('|X').fillet(TM['collector_cast_corner_radius'])

@cached_shape
def _legacy_exhaust_manifold_turbine_housing():
    z=collector_z()
    f=TM['exhaust_flange_thickness']
    q=exhaust_stud_lands(port_flange(False,f))
    collector=exhaust_collector_casting_blank()
    # Taper the firewall side into the turbine neck. Stay above the
    # support pad and inside the return pipe at the outer runner.
    y=TM['collector_y']
    for sign in (-1,1):
        axis=cq.Vector(sign,0,0)
        flare=cq.Solid.makeCone(25,17,132,cq.Vector(0,y-5,z),axis)
        collector=collector.union(cq.Workplane(obj=flare))
        for station in (55,112):
            x=sign*station
            boss=cyl(6,13,(x,y-23,z+6),'y').edges('<Y').fillet(1)
            collector=collector.union(boss).cut(cyl(3,9,(x,y-26,z+6),'y'))
    for x in exhaust_port_xs():
        q=q.union(exhaust_runner(x,TM['runner_outer_radius'])).union(exhaust_runner_cast_transition(x))
    # Splayed cast shoulders at the four hot runner roots.
    for x in exhaust_port_xs():
        root=cq.Solid.makeCone(15,21,24,(x,y+34,z),(0,-1,0))
        # Machine the end planes flush with the EGR take-off.
        envelope=box(TM['collector_outer'][0],60,60,(0,y+20,z))
        q=q.union(cq.Workplane(obj=root).intersect(envelope))
    # Bell the tangential entry into the hot scroll. The original neck
    # remains the wall around the rectangular passage through the casting.
    bell=cq.Solid.makeCone(22,16,43,(0,y-10,z-3),(0,-1,-.25))
    q=q.union(collector).union(turbine_neck()).union(cq.Workplane(obj=bell))
    # Estimated stepped outlet flange: retain the original outlet face and
    # CHRA interface, relieve the exterior of the outlet-side housing only.
    housing=cyl(TM['turbine_outer_radius'],TM['turbine_axial_length'],_legacy_turbine_center(),'x')
    # Estimated R1 external axial rim fillets before the outlet relief
    # and gas cavity cuts. Preserve the outlet and CHRA seating cores.
    housing=housing.edges('%CIRCLE').fillet(1)
    x,y,tz=_legacy_turbine_center()
    relief_x=x-TM['turbine_axial_length']/2+TM['turbine_outlet_flange_width']+TM['turbine_outlet_relief_width']/2
    relief=cyl(TM['turbine_outer_radius']+1,TM['turbine_outlet_relief_width'],(relief_x,y,tz),'x').cut(
        cyl(TM['turbine_outlet_relief_radius'],TM['turbine_outlet_relief_width']+2,(relief_x,y,tz),'x'))
    # Eccentric scroll swells towards the tangential inlet. Keep the
    # machined axial rims, VNT cavity and outlet centre unchanged.
    scroll=cq.Solid.makeTorus(38,12,(x+5,y-3,tz+4),(1,0,0))
    housing=housing.cut(relief).union(cq.Workplane(obj=scroll))
    lip=oil_ring(56,40,6,(x-22,y,tz),'x').edges('<X').chamfer(1)
    housing=housing.union(lip)
    for a in (25,115,205,295):
        dy,dz=mul_direction(36,a)
        boss=cyl(6,9,(x-20,y+dy,tz+dz),'x').edges('<X').fillet(1)
        housing=housing.union(boss).cut(cyl(3.2,9,(x-21,y+dy,tz+dz),'x'))
    q=q.union(housing)
    for void in exhaust_gas_voids(): q=q.cut(void)
    # Machine the nut pockets after casting the runners onto the flange.
    # Keep the outer pair short so their bores stay outside the exhaust gas.
    for x in exhaust_stud_xs():
        q=q.cut(cyl(5.8,5.5,(x,-73.75,HEAD_Z+13),'y'))
        q=q.cut(cyl(3.4,12,(x,-72,HEAD_Z+13),'y'))
    # G235 uses the first collector boss upstream of the turbine.
    q=q.cut(cyl(3,18,(-55,TM['collector_y']-22,collector_z()+6),'y'))
    # Former roof takeoff is closed; EGR now feeds through the cooler.
    # P5a: dedicated cooler-feed takeoff through the negative-X collector
    # end wall. Preserve the original local EGR link until rerouting.
    q=q.cut(_legacy_egr_collector_takeoff())
    # CHRA shaft opening through the previously closed positive-X end.
    _,y,z=_legacy_turbine_center()
    return q.cut(cyl(TM['turbo_shaft_bore_radius'],6,(18,y,z),'x'))

@cached_shape
def _legacy_exhaust_manifold_gasket():
    return exhaust_stud_lands(port_flange(False,TM['exhaust_gasket_thickness'],True),True)

def exhaust_shapes():
    return {'exhaust_manifold_turbine_housing':exhaust_manifold_turbine_housing(),
            'exhaust_manifold_gasket':exhaust_manifold_gasket()}

def turbo_world(q):
    return _rear_side(q).translate(turbine_center())

@cached_shape
def turbo_center_housing():
    x=TM['turbo_center_x']; h=TM['turbo_center_length']
    q=cyl(TM['turbo_center_radius'],h,(x,0,0),'x')
    q=q.cut(cyl(TM['turbo_shaft_bore_radius'],h+2,(x,0,0),'x'))
    # Estimated journals and end seals, leaving the radial oil drilling clear.
    for sign in (-1,1):
        q=q.cut(cyl(7,12,(x+sign*12,0,0),'x'))
    # Integral flat-faced oil connection bosses; preserve axial bearing bore.
    q=q.union(cyl(5,5,(x,0,27.5))).union(cyl(10,7,(x,0,-28.5)))
    q=q.cut(cyl(2.5,31,(x,0,15.5))).cut(cyl(4,33,(x,0,-16.5)))
    return turbo_world(q)

# 3C0 145 828 K. Estimated photo landmarks in the engine frame. The male
# end engages the compressor, the opposite cuff overlaps the rigid pipe.
def outlet_landmarks():
    _,y,z=turbine_center()
    x=TM['turbo_compressor_x']
    face=(x+30,y+22,z-TM['turbo_discharge_drop'])
    knee=(x+74,y,face[2]-42)
    pipe=cq.Vector(*knee)+riser_direction()*38
    return face,knee,pipe.toTuple()

def riser_direction():
    # Re-clock the short cuff towards the transmission. Keep the original
    # compressor face and tangent. All cuff hardware follows the new axis.
    return cq.Vector(1,.08,.18).normalized()

def riser_fit(q):
    origin=cq.Vector(*outlet_landmarks()[2])
    down=cq.Vector(0,0,-1)
    d=riser_direction()
    return q.rotate(origin,origin+down.cross(d),math.degrees(down.getAngle(d)))

def outlet_axis():
    face,knee,_=outlet_landmarks()
    return (cq.Vector(*knee)-cq.Vector(*face)).normalized()

def outlet_frame(q):
    # Local X follows discharge. The clip, groove and seal share this datum.
    face=outlet_landmarks()[0]
    d=outlet_axis()
    plane=cq.Plane(origin=face,xDir=d,normal=d.cross(cq.Vector(0,1,0)))
    return cq.Workplane(obj=q.val().moved(plane.location))

def discharge_points():
    face=outlet_landmarks()[0]
    _,y,z=turbine_center()
    return [(TM['turbo_compressor_x'],y,z),
            (cq.Vector(*face)-outlet_axis()*45).toTuple(),face]

def local_discharge(radius):
    # Convert the installed path back to the pre-reflection scroll frame.
    _,ty,tz=turbine_center()
    return service_sweep([(x,ty-y,z-tz) for x,y,z in discharge_points()],radius,30)

def compressor_discharge():
    # Casting wall around the swept passage.
    return local_discharge(TM['turbo_discharge_neck_radius'])

def compressor_voids():
    lo,hi=TM['turbo_compressor_cavity_x']
    x=TM['turbo_compressor_x']
    return [cyl(TM['turbo_compressor_cavity_radius'],hi-lo,((lo+hi)/2,0,0),'x'),
            cyl(TM['turbo_compressor_inlet_radius'],8,(98,0,0),'x'),
            cyl(TM['turbo_shaft_bore_radius'],6,(57,0,0),'x'),
            local_discharge(TM['turbo_compressor_outlet_radius'])]

@cached_shape
def turbo_compressor_housing():
    x=TM['turbo_compressor_x']
    q=cyl(TM['turbo_compressor_radius'],TM['turbo_compressor_length'],(x,0,0),'x').edges('%CIRCLE').fillet(1)
    # Cast volute with an offset crown and a recessed inlet flange.
    # Growing volute section around the wheel, terminating in the discharge.
    stations=[]
    for i in range(13):
        a=math.radians(-77+28*i)
        c,s=math.cos(a),math.sin(a)
        plane=cq.Plane(origin=(x+3,-4+39*c,4+39*s),xDir=(1,0,0),normal=(0,-s,c))
        stations.append(cq.Workplane(plane).circle(8+i*.65).val())
    q=q.union(cq.Workplane(obj=cq.Solid.makeLoft(stations)))
    plate=box(6,36,10,(x+21,0,41)).edges('|X').fillet(2)
    q=q.union(plate)
    q=q.cut(oil_ring(82,55,6,(x+22,0,0),'x'))
    for a in range(0,360,60):
        dy,dz=mul_direction(34,a)
        pad=cyl(5.5,5,(x+20,dy,dz),'x').edges('>X').fillet(.8)
        q=q.union(pad).cut(cyl(2.6,4,(x+21,dy,dz),'x'))
    q=q.union(compressor_discharge())
    for void in compressor_voids(): q=q.cut(void)
    # Counterbore for the push-fit ferrule and cast clip windows.
    housing=turbo_world(q).cut(outlet_frame(cyl(24,19,(-7.5,0,0),'x')))
    land=outlet_frame(oil_ring(54,38,5,(-19.5,0,0),'x'))
    return housing.union(land).union(charge_socket('rear'))

def turbo_wheel(x,r,n):
    """Estimated swept-back planar blades integral with backplate/hub."""
    w=TM['turbo_wheel_width']
    q=cyl(r-1,2,(x-w/2+1,0,0),'x').union(cyl(8,w,(x,0,0),'x'))
    for i in range(n):
        a=2*math.pi*i/n
        points=[]
        for rr,off in [(7,0),(r*.6,.10),(r,.26),(r,.34),(r*.6,.19),(7,.13)]:
            points.append((rr*math.cos(a+off),rr*math.sin(a+off)))
        blade=cq.Workplane('YZ').polyline(points).close().extrude(w-1).translate((x-w/2+1,0,0))
        q=q.union(blade)
    return q

@cached_shape
def turbo_rotor():
    lo,hi=TM['turbo_shaft_x']
    q=cyl(TM['turbo_shaft_radius'],hi-lo,((lo+hi)/2,0,0),'x')
    for prefix in ('turbine','compressor'):
        q=q.union(turbo_wheel(TM['turbo_'+prefix+'_wheel_x'],
                             TM['turbo_'+prefix+'_wheel_radius'],
                             TM['turbo_'+prefix+'_blades']))
    return q

def turbo_swept_envelope():
    """Conservative full revolution of both blade disks and shaft, local X."""
    lo,hi=TM['turbo_shaft_x']
    q=cyl(TM['turbo_shaft_radius'],hi-lo,((lo+hi)/2,0,0),'x')
    for prefix in ('turbine','compressor'):
        q=q.union(cyl(TM['turbo_'+prefix+'_wheel_radius'],TM['turbo_wheel_width'],
                      (TM['turbo_'+prefix+'_wheel_x'],0,0),'x'))
    return q

@cached_shape
def turbo_vnt_ring():
    # Fixed nozzle-ring envelope with schematic inward vane tabs.
    x=TM['turbo_vnt_x'];w=TM['turbo_vnt_width']
    q=cyl(TM['turbo_vnt_outer_radius'],w,(x,0,0),'x').cut(
        cyl(TM['turbo_vnt_inner_radius'],w+2,(x,0,0),'x'))
    return turbo_world(q)

@cached_shape
def turbo_vacuum_actuator():
    # Estimated upper VNT capsule and folded saddle. Local -Y faces
    # the firewall. The foot registers on the CHRA between both scrolls.
    x=TM['turbo_center_x']
    r,h=TM['turbo_actuator_radius'],TM['turbo_actuator_length']
    top=TM['turbo_actuator_top_offset']
    base=top-h
    u=x+TM['turbo_actuator_rod_x_offset']
    v=-TM['turbo_actuator_outboard']
    q=cyl(r,h,(u,v,top-h/2)).edges('%Circle').fillet(7)
    q=q.union(cyl(r+2,4,(u,v,top-h*.55)).edges('%Circle').fillet(1))
    for level in (base+8,top-8):
        q=q.union(cyl(r+.8,2,(u,v,level)).edges('%Circle').fillet(.8))
    q=q.union(cyl(6,8,(u,v,base-3)))
    q=q.union(cyl(3.5,9,(u,v,top+4)))
    q=q.cut(cyl(1.8,10,(u,v,top+5)))
    for rad in (12,18):
        q=q.union(oil_ring(2*rad,2*rad-4,2,(u,v,top+.4)).edges('>Z').fillet(.8))
    # Cant the diaphragm towards the turbine. The stem pivots at the lever.
    q=q.rotate((u,v,0),(u,v+1,0),-10)
    foot=box(26,17,18,(x,-30,0)).edges('|Y').fillet(3)
    foot=foot.cut(cyl(TM['turbo_center_radius'],32,(x,0,0),'x'))
    web=box(4,20,74,(x+8,v+3,37)).edges('|X').fillet(3)
    for z in (22,47):
        web=web.cut(cyl(5,8,(x+8,v+3,z),'x'))
    shelf=box(39,20,4,(x-8,v+3,72)).edges('|Z').fillet(3)
    shelf=shelf.cut(cyl(9,10,(u-12,v,72)))
    return turbo_world(q.union(foot).union(web).union(shelf))


@cached_shape
def turbo_linkage():
    u=TM['turbo_center_x']+TM['turbo_actuator_rod_x_offset']
    v=-TM['turbo_actuator_outboard']
    end=TM['turbo_actuator_top_offset']-TM['turbo_actuator_length']-7
    rod=cyl(3,end-2,(u,v,(end+2)/2)).union(cyl(5,7,(u,v,19)))
    rod=rod.rotate((u,v,0),(u,v+1,0),-10)
    lever=box(11,14,9,(u,-45.5,0)).edges('|Y').fillet(2)
    lever=lever.union(cyl(5,14,(u,v,0),'x'))
    return turbo_world(lever.union(rod))


def shield_sector(left,right,radius,thickness,start,sweep):
    # Folded sheet around the turbine axis, in physical +Y coordinates.
    profile=[(left,radius),(right,radius),(right,radius+thickness),(left,radius+thickness)]
    q=cq.Workplane('XY').polyline(profile).close().revolve(sweep,(0,0),(1,0))
    return q.rotate((0,0,0),(1,0,0),start).translate(turbine_center())


@cached_shape
def turbo_heat_shield(upper):
    angle=1 if upper else -63
    q=shield_sector(-17,13,56,1.5,angle,62)
    for x in (-16,9):
        q=q.union(shield_sector(x,x+3,57,2.5,angle+2,58))
    return q


@cached_shape
def shield_support():
    # Strap bears on the smooth central band, then steps over the edge bead.
    land=shield_sector(-7,6,57.5,5,-11,22)
    arm=shield_sector(4,42,60,2.5,-7,14)
    x,y,z=turbine_center()
    foot=box(4,23,12,(x+40,y+50,z)).edges('|Y').fillet(1)
    return land.union(arm).union(foot)


def turbo_fixed_shapes():
    return {'turbo_center_housing':turbo_center_housing(),
            'turbo_compressor_housing':turbo_compressor_housing(),
            'turbo_vnt_ring':turbo_vnt_ring(),
            'turbo_vacuum_actuator':turbo_vacuum_actuator()}

def turbo_pose(phase=0):
    return turbine_center(),phase%360

def turbo_advance(phase,elapsed_seconds,rpm):
    """Independent illustrative rotor clock, not a crank ratio."""
    return (phase+elapsed_seconds*rpm*6)%360

def intake_port_xs():
    return [x-inlet_side(x)*TM['intake_port_x_offset'] for x in XS]

def intake_mount_xs():
    # Estimated intermediate flange lands between the four intake runners.
    ports=intake_port_xs()
    return [(a+b)/2 for a,b in zip(ports,ports[1:])]

def intake_mount_hole(x):
    # Blind hole in the 12 mm head wall: nominal 5 mm engagement.
    return cyl(3.2,16,(x,69,intake_port_z()),'y')

@cached_shape
def intake_mount_bolt(index):
    x=intake_mount_xs()[index]
    z=intake_port_z()
    shank=cyl(3,16,(x,69,z),'y')
    flange=cyl(5.5,1.5,(x,77.75,z),'y')
    head=(cq.Workplane('XY').polygon(6,10).extrude(3)
          .translate((0,0,-1.5)).rotate((0,0,0),(1,0,0),90)
          .translate((x,80,z)))
    return shank.union(flange).union(head)

def intake_port_z():
    return HEAD_Z+TM['intake_port_z_offset']

def intake_plenum_center():
    x,y,z=TM['intake_plenum_center']
    return (x,y,HEAD_Z+z)

def intake_runner(x,radius):
    wall=0 if radius==TM['intake_runner_inner'] else 3
    return passage([mouth_wire(True,x,y,wall) for y in (-67,-71)]+
                   [cq.Workplane('XZ',origin=(x,y,HEAD_Z+z)).circle(radius).val()
                    for y,z in ((-99,61),(-125,65))])

def intake_flap_axis():
    _,y,z=intake_plenum_center()
    return y,z

def intake_flap_port():
    y,z=intake_flap_axis()
    return cyl(TM['intake_flap_bore'],8,(-153,y,z),'x')

def _legacy_egr_collector_takeoff():
    # End-wall bore meets the rectangular collector cavity. No external
    # projection or new body until the connecting pipe is routed.
    half=TM['collector_outer'][0]/2
    return cyl(TM['egr_inner'],12,(-half+4,TM['collector_y'],collector_z()),'x')

def egr_collector_takeoff_origin():
    return (-TM['collector_outer'][0]/2,-TM['collector_y'],collector_z())

def exhaust_egr_port():
    x=TM['egr_x']
    return cyl(TM['egr_inner'],8,(x,-120,collector_z()+19))

def intake_egr_port():
    x=TM['egr_x']
    return cyl(TM['egr_inner'],10,(x,TM['egr_route_y'],HEAD_Z+45))

def intake_voids():
    return [intake_runner(x,TM['intake_runner_inner']) for x in intake_port_xs()]+[
        box(*TM['intake_plenum_inner'],intake_plenum_center()).edges('|X').fillet(12),intake_flap_port(),intake_egr_port()]

@cached_shape
def intake_cast_shell():
    # Matched R16 / R12 outer and inner corners maintain a 4 mm wall.
    _,y,z=intake_plenum_center()
    length,width,height=TM['intake_plenum_outer']
    q=box(length,width,height,(0,y,z)).edges('|X').fillet(16)
    # The four runner shoulders climb over the roof of the plenum.
    # Offset the broad end upward to keep the EGR land flat underneath.
    for x in intake_port_xs():
        sections=[]
        for station,rise,r in ((-76,intake_port_z()-z+3,12),
                               (-99,-2,17),(-121,5,23),(-139,6,22)):
            plane=cq.Plane(origin=(x,station,z+rise),xDir=(1,0,0),normal=(0,-1,0))
            sections.append(cq.Workplane(plane).circle(r).val())
        hood=cq.Workplane(obj=cq.Solid.makeLoft(sections))
        q=q.union(hood.edges('<Y').fillet(6))
        # Crown rib follows the inclined upper surface.
        rib=cq.Workplane(obj=cq.Solid.makeCylinder(2.3,math.hypot(38,26),(x,-84,z+2),(0,-38,26)))
        q=q.union(rib)
    q=q.union(box(length-6,4,4,(0,y-width/2,z)).edges('|X').fillet(1.6))
    # Raised webs blend each intake branch into the outboard casting seam.
    for x in intake_port_xs():
        web=box(5,14,22,(x,y-width/2+4,z+11)).edges('|X').fillet(3)
        q=q.union(web)
    # Cast flat for identification, flanked by blind shield mounts.
    pad=box(54,6,17,(0,y-width/2,z)).edges('|Y').fillet(4)
    q=q.union(pad)
    for x in (-102,-57,57,102):
        socket=cyl(6,11,(x,y-width/2-2,z),'y').edges('<Y').fillet(1)
        q=q.union(socket).cut(cyl(3,7,(x,y-width/2-5,z),'y'))
    seat=cyl(17,8,(TM['egr_x'],TM['egr_route_y'],z-height/2+4))
    q=q.union(seat)
    # Round mouth at the shutoff valve. The port is drilled after union.
    return q.union(cyl(27,7,(-length/2+3.5,y,z),'x').edges('>X').fillet(2))

@cached_shape
def _legacy_intake_manifold():
    q=port_flange(True,TM['intake_flange'][1])
    for x in intake_port_xs(): q=q.union(intake_runner(x,TM['intake_runner_outer']))
    q=q.union(intake_cast_shell())
    for void in intake_voids(): q=q.cut(void)
    for x in intake_mount_xs():
        q=q.union(cyl(7,4,(x,-75,intake_port_z()),'y'))
        q=q.cut(_rear_side(intake_mount_hole(x)))
    return q

@cached_shape
def _legacy_intake_manifold_gasket():
    q=port_flange(True,1,True)
    for x in intake_mount_xs(): q=q.cut(_rear_side(intake_mount_hole(x)))
    return q

@cached_shape
def _legacy_intake_flap_housing():
    x=TM['intake_flap_x']; y,z=intake_flap_axis()
    h=TM['intake_flap_length']
    r=TM['intake_flap_radius']
    q=cyl(r-3,h,(x,y,z),'x')
    for side in (-1,1):
        face=x+side*(h/2-3)
        q=q.union(cyl(r,6,(face,y,z),'x').edges('%Circle').fillet(.8))
        for a in (45,135,225,315):
            dy,dz=mul_direction(r,a)
            q=q.union(cyl(5,6,(face,y+dy,z+dz),'x'))
            q=q.cut(cyl(2.6,8,(face,y+dy,z+dz),'x'))
    q=q.union(box(24,22,22,(x,y,z+34)).edges('|Z').fillet(4))
    q=q.union(box(27,25,4,(x,y,z+44)).edges('|Z').fillet(5))
    q=q.cut(cyl(TM['intake_flap_bore'],h+2,(x,y,z),'x'))
    q=q.cut(cyl(TM['intake_flap_shaft_radius']+.2,61,(x,y,z)))
    q=q.cut(oil_ring(49,43,3,(x+h/2,y,z),'x'))
    return q

@cached_shape
def v157_motor():
    x=TM['intake_flap_x']
    y,z=intake_flap_axis()
    q=box(32,37,9,(x,y-5,z+50.5)).edges('|Z').fillet(7)
    q=q.union(cyl(12,4,(x,y-7,z+56)).edges('>Z').fillet(1))
    # Side gear case, raised rim, fasteners and open electrical socket.
    for w,d,h,dy in [(30,13,56,33.5),(32,2,58,39),(29,3,55,41)]:
        q=q.union(box(w,d,h,(x,y-dy,z+17)).edges('|Y').chamfer(7))
    q=q.union(box(23,10,9,(x,y-24,z+50.5)).edges('|Z').fillet(2))
    for dx in (-10,10):
        for dz in (-2,36):
            q=q.union(cyl(2.7,3,(x+dx,y-43,z+dz),'y'))
            q=q.cut(cyl(1.2,2,(x+dx,y-44,z+dz),'y'))
    plug=box(17,16,10,(x,y-35,z+50)).edges('|Y').fillet(2)
    q=q.union(plug.cut(box(13,12,6,(x,y-39,z+50))))
    for dx in (-4,0,4):
        q=q.union(box(1,7,1.5,(x+dx,y-36,z+50)))
    return _rear_side(q)

@cached_shape
def _legacy_intake_flap_disc():
    x=TM['intake_flap_x'];y,z=intake_flap_axis()
    # Open position: plane XZ, shaft vertical; no crank synchronization.
    q=cyl(TM['intake_disc_radius'],TM['intake_disc_thickness'],(x,y,z),'y')
    return q.union(cyl(TM['intake_flap_shaft_radius'],60,(x,y,z)))

def egr_centerline():
    # Short provisional rear-side link between collector roof and plenum floor.
    x=TM['egr_x'];y=TM['egr_route_y']
    a=cq.Vector(x,y,collector_z()+TM['collector_outer'][2]/2)
    b=cq.Vector(x,y,intake_plenum_center()[2]-TM['intake_plenum_outer'][2]/2)
    return cq.Wire.assembleEdges([cq.Edge.makeLine(a,b)])

def egr_lumen(radius):
    x=TM['egr_x'];y=TM['egr_route_y']
    a=collector_z()+TM['collector_outer'][2]/2
    b=intake_plenum_center()[2]-TM['intake_plenum_outer'][2]/2
    return cyl(radius,b-a,(x,y,(a+b)/2))

@cached_shape
def _legacy_egr_valve_and_pipe():
    q=egr_lumen(TM['egr_outer'])
    a=collector_z()+TM['collector_outer'][2]/2
    b=intake_plenum_center()[2]-TM['intake_plenum_outer'][2]/2
    # Rounded existing mid-body collar, not a modeled N18 actuator.
    # The local axial passage and both end interfaces remain unchanged.
    collar=cyl(16,8,(TM['egr_x'],TM['egr_route_y'],(a+b)/2))
    q=q.union(collar.edges('%CIRCLE').fillet(1))
    # Estimated 0.5 mm turned lead-in chamfers at both pipe ends.
    # Keep a full annular seating land and do not extend the short EGR link.
    r=TM['egr_outer'];ch=.5
    for end,sign in ((a,1),(b,-1)):
        profile=[(r-ch,0),(r+1,0),(r+1,sign*ch),(r,sign*ch)]
        cutter=cq.Workplane('XZ').polyline(profile).close().revolve(360,(0,0),(0,1))
        q=q.cut(cutter.translate((TM['egr_x'],TM['egr_route_y'],end)))
    # BMM uses an electrically driven conical poppet. Prepare a concentric
    # chamber and tapered seat within the existing short-link envelope.
    # Dimensions are estimated; the actual actuator packaging is unresolved.
    x,y=TM['egr_x'],TM['egr_route_y']
    mid=(a+b)/2
    ri=TM['egr_inner'];rc=TM['egr_chamber_radius']
    half=TM['egr_chamber_half_height']
    taper=TM['egr_seat_taper_height']
    profile=[(0,-half-taper),(ri,-half-taper),(rc,-half),
             (rc,half),(ri,half+taper),(0,half+taper)]
    chamber=cq.Workplane('XZ').polyline(profile).close().revolve(360,(0,0),(0,1))
    q=q.cut(chamber.translate((x,y,mid)))
    # Two opposed machined flats on the collar, away from the end lands.
    for side in (-1,1):
        q=q.cut(box(34,4,10,(x,y+side*16.5,mid)))
    q=q.cut(egr_lumen(ri))
    # The former lower inlet seats against the now-closed collector roof.
    # A lateral reduced-bore inlet feeds the chamber above that plane.
    side_z=a+TM['egr_return_inlet_height']
    offset=TM['egr_return_boss_end_offset']
    # Legacy -Y maps to physical +Y. Face away from the intake flap.
    q=q.union(cyl(TM['egr_return_outer'],offset-8,(x,y-(offset+8)/2,side_z),'y'))
    # Counterbore transitions to a low port under the poppet seat.
    q=q.cut(cyl(TM['egr_return_inner'],offset-13,
        (x,y-(offset+13)/2,side_z),'y'))
    q=q.cut(cyl(2.4,11,(x,y-9,a+3),'y'))
    # Restore all internal voids after the boss union; the union must not
    # refill the conical chamber or the axial passage.
    q=q.cut(chamber.translate((x,y,mid))).cut(egr_lumen(ri))
    for end,sign in ((a,1),(b,-1)):
        profile=[(r-ch,0),(r+1,0),(r+1,sign*ch),(r,sign*ch)]
        cutter=cq.Workplane('XZ').polyline(profile).close().revolve(360,(0,0),(0,1))
        q=q.cut(cutter.translate((x,y,end)))
    return q

@cached_shape
def egr_poppet():
    """Estimated conical tappet and integral stem, nominal open position."""
    p=egr_centerline().positionAt(.5)
    # Local profile fits the prepared chamber even at +/- 0.5 mm travel.
    # Extend the stem to the output crank in the mixer.
    profile=[(0,-1.2),(5.8,-1.2),(8.4,0),(8.4,.5),
             (2,.5),(2,4),(0,4)]
    q=cq.Workplane('XZ').polyline(profile).close().revolve(360,(0,0),(0,1))
    stem=q.translate((p.x,-p.y,p.z))
    v=intake_plenum_center()[2]
    stem=stem.union(cyl(1.5,v-p.z-3,(p.x,-p.y,(v+p.z+3)/2)))
    fork=box(10,4,6,(p.x+4,-p.y,v)).edges('|Y').fillet(1)
    return stem.union(fork).cut(box(4,6,2,(p.x+6,-p.y,v)))

def egr_cooler_center():
    x,y,dz=TM['egr_cooler_center']
    return x,y,HEAD_Z+dz

def egr_cooler_tube_axes():
    x,y,z=egr_cooler_center()
    return [(y+dy,z+dz,ro,ri) for dy,dz,ro,ri in TM['egr_cooler_tubes']]

@cached_shape
def egr_cooler():
    """Estimated shell-and-tube cooler with isolated gas and coolant cavities."""
    x,y,z=egr_cooler_center()
    l,r=TM['egr_cooler_length'],TM['egr_cooler_radius']
    # Coolant jacket leaves 10 mm headers at each end. End plates separate gas headers.
    q=cyl(r,l,(x,y,z),'x').cut(cyl(r-2,l-20,(x,y,z),'x'))
    for ty,tz,ro,ri in egr_cooler_tube_axes():
        q=q.union(cyl(ro,l-18,(x,ty,tz),'x'))
    for side in (-1,1):
        extension=TM['egr_gas_spigot_length']
        # Stamp the header before boring through the outlet reducer.
        cap=cq.Solid.makeCone(r-1,10,4,(x+side*l/2,y,z),(side,0,0))
        q=q.union(cq.Workplane(obj=cap))
        if side == 1:
            # Estimated integral reducer, matching the small return pipe.
            face=x+l/2
            axis=cq.Vector(1,0,0)
            q=q.union(cq.Workplane(obj=cq.Solid.makeCone(
                TM['egr_outer'],TM['egr_return_outer'],extension,cq.Vector(face,y,z),axis)))
        else:
            q=q.union(cyl(TM['egr_outer'],extension+2,
                (x+side*(l/2+(extension-2)/2),y,z),'x'))
        q=q.cut(cyl(r-4,5,(x+side*(l/2-4.5),y,z),'x'))
        if side == 1:
            q=q.cut(cyl(TM['egr_inner'],4,(face-2,y,z),'x'))
            q=q.cut(cq.Workplane(obj=cq.Solid.makeCone(
                TM['egr_inner'],TM['egr_return_inner'],extension,
                cq.Vector(face,y,z),axis)))
        else:
            q=q.cut(cyl(TM['egr_inner'],extension+5,
                (x+side*(l/2+(extension-3)/2),y,z),'x'))
    for ty,tz,ro,ri in egr_cooler_tube_axes():
        q=q.cut(cyl(ri,l-9,(x,ty,tz),'x'))
    for side in (-1,1):
        bead=oil_ring(2*r+4,2*r-2,4,(x+side*(l/2-2.5),y,z),'x')
        q=q.union(bead.edges('%Circle').fillet(.8))
    # Integral flat-ended coolant spigots extend out of the curved shell.
    for side in (-1,1):
        px=x+side*25
        extension=TM['egr_coolant_spigot_length']
        q=q.union(cyl(5,extension+4,(px,y+r+(extension-4)/2,z),'y'))
        q=q.cut(cyl(3,extension+8,(px,y+r+(extension-8)/2,z),'y'))
    # Integral guide sleeve joins the upper bypass tube to the outer jacket.
    # Drill only after fusing the sleeve, leaving an annular coolant barrier.
    bx,by,bz=egr_bypass_pivot()
    lo,hi=egr_bypass_guide_limits()
    q=q.union(cyl(TM['egr_bypass_guide_radius'],hi-lo,(bx,by,(lo+hi)/2),'z'))
    q=q.cut(cyl(TM['egr_bypass_guide_bore'],hi-lo+2,(bx,by,(lo+hi)/2),'z'))
    return q

def egr_coolant_points(side):
    x,y,z=egr_cooler_center()
    start=y+TM['egr_cooler_radius']+TM['egr_coolant_spigot_length']
    # The cooler outlet feeds the cabin heater (S19-0302, items 2 and 3).
    px=x+side*25
    if side>0:
        return [(px,start,z),(px,start+32,z)]
    low=z-36+side*4
    return [(px,start,z),(px,start+18,z),(px,start+18,low),(px,142,low)]

def egr_coolant_sweep(side,radius):
    pts=egr_coolant_points(side)
    a,b=map(cq.Vector,pts[:2])
    return cq.Workplane(cq.Plane(origin=a,normal=b-a)).circle(radius).sweep(
        rounded_oil_route(pts,TM['egr_coolant_bend']),isFrenet=False)

@cached_shape
def egr_coolant_hose(side):
    q=egr_coolant_sweep(side,TM['egr_coolant_od']/2)
    for pos,offset in ((0,5),(-1,-6 if side>0 else 6)):
        x,y,z=egr_coolant_points(side)[pos]
        q=q.union(cyl(6.3,5,(x,y+offset,z),'y').edges('%Circle').fillet(.6))
    return q.cut(egr_coolant_sweep(side,TM['egr_coolant_id']/2))

def jacket_pipe_points(side):
    x,y,z=egr_coolant_points(side)[-1]
    if side>0:
        # Return to the jacket after the heater. Separate from the EGR outlet.
        y,z=142,z-32
    a,b,c=jacket_takeoff(side)
    return [(x,y,z),(x,120,z),(x,95,122),(x,83,136),(a,83,c),(a,b,c)]

def service_sweep(points,radius,bend):
    path=formed_hose(points,bend)
    plane=cq.Plane(origin=points[0],normal=cq.Vector(*points[1])-cq.Vector(*points[0]))
    return cq.Workplane(plane).circle(radius).sweep(path,isFrenet=False)

@cached_shape
def jacket_pipe(side):
    pts=jacket_pipe_points(side)
    q=service_sweep(pts,5,10)
    for p,d in ((pts[0],-5),(pts[-1],5)):
        x,y,z=p
        q=q.union(cyl(6.5,5,(x,y+d,z),'y').edges('%Circle').fillet(.75))
    return q.cut(service_sweep(pts,3,10))

def egr_feed_points():
    start=egr_collector_takeoff_origin()
    x,y,z=egr_cooler_center()
    end=(x-TM['egr_cooler_length']/2-TM['egr_gas_spigot_length'],y,z)
    # Route outboard of the collector and cooler, approaching both axial
    # mating planes tangentially. Estimated packaging, not an OEM route.
    turn=min(start[0],end[0])-TM['egr_feed_outboard_offset']
    return [start,(turn,start[1],start[2]),(turn,y,start[2]),
            (turn,y,z),end]

def egr_feed_wire():
    return rounded_oil_route(egr_feed_points(),TM['egr_feed_bend'])

def egr_feed_sweep(radius):
    a,b=map(cq.Vector,egr_feed_points()[:2])
    return cq.Workplane(cq.Plane(origin=a,normal=b-a)).circle(radius).sweep(
        egr_feed_wire(),isFrenet=False)

@cached_shape
def egr_feed_pipe():
    q=egr_feed_sweep(TM['egr_outer'])
    start,_,upper,lower,end=egr_feed_points()
    # Rolled bellows on the straight vertical leg, clear of both bends.
    x,y,z=lower
    mid=(z+upper[2])/2
    for i in range(-3,4):
        fold=cyl(14,3,(x,y,mid+i*4)).edges('%Circle').fillet(1.35)
        q=q.union(fold)
    for px,py,pz in (start,end):
        q=q.union(cyl(15,5,(px-5,py,pz),'x').edges('%Circle').fillet(1))
    q=q.cut(egr_feed_sweep(TM['egr_inner']))
    for side in (0,-1):
        q=q.cut(egr_gasket_blank(side))
    return q

def egr_return_points():
    x,y,z=egr_cooler_center()
    start=(x+TM['egr_cooler_length']/2+TM['egr_gas_spigot_length'],y,z)
    p=egr_centerline().positionAt(0)
    end=(p.x,-p.y+TM['egr_return_boss_end_offset'],p.z+TM['egr_return_inlet_height'])
    # The longer core sits below the oil drain bend, allowing the
    # return to rise directly inboard of the compressor inlet.
    rise_y=TM['egr_return_rise_y']
    # Cross above the scroll to the timing-side mixing port.
    riser=130
    return [start,(81,y,z),(riser,rise_y,z),(riser,rise_y,end[2]),
            (end[0],rise_y,end[2]),end]

def egr_return_wire():
    return formed_hose(egr_return_points(),TM['egr_return_bend'])

def egr_return_sweep(radius):
    a,b=map(cq.Vector,egr_return_points()[:2])
    return cq.Workplane(cq.Plane(origin=a,normal=b-a)).circle(radius).sweep(
        egr_return_wire(),isFrenet=False)

@cached_shape
def egr_return_pipe():
    r=TM['egr_return_outer']
    q=egr_return_sweep(r)
    start,_,low,high,_,end=egr_return_points()
    x,y,z=low
    # Formed expansion section below the intake duct.
    for i in range(7):
        fold=cyl(r+2,3,(x,y,z+29+4*i)).edges('%Circle').fillet(1.35)
        q=q.union(fold)
    q=q.union(cyl(r+2,4,(start[0]+4,*start[1:]),'x').edges('%Circle').fillet(.8))
    return q.cut(egr_return_sweep(TM['egr_return_inner'])).cut(egr_gasket_blank(1))

def egr_gasket_dimensions(side):
    # Estimated 1 mm flat sealing rings occupying the existing pipe envelope.
    if side == 0:
        x,y,z=egr_feed_points()[0]
        return (x-.5,y,z),TM['egr_outer'],TM['egr_inner']
    if side == -1:
        x,y,z=egr_feed_points()[-1]
        return (x-.5,y,z),TM['egr_outer'],TM['egr_inner']
    if side == 1:
        x,y,z=egr_return_points()[0]
        return (x+.5,y,z),TM['egr_return_outer'],TM['egr_return_inner']
    raise ValueError(side)

def egr_gasket_blank(side):
    center,ro,ri=egr_gasket_dimensions(side)
    return cyl(ro,1,center,'x')

@cached_shape
def egr_pipe_gasket(side):
    center,ro,ri=egr_gasket_dimensions(side)
    return egr_gasket_blank(side).cut(cyl(ri,3,center,'x'))

def egr_bypass_pivot():
    x,y,z=egr_cooler_center()
    ty,tz,_,_=egr_cooler_tube_axes()[-1]
    return (x,ty,tz)

def egr_bypass_guide_limits():
    _,_,z=egr_cooler_center()
    _,_,bz=egr_bypass_pivot()
    # Begin inside the bypass tube wall, not in the adjacent gas tube.
    return bz+4.8,z+TM['egr_cooler_radius']+TM['egr_bypass_guide_extension']

@cached_shape
def egr_bypass_flap():
    # Nominal open disk lies in the axial XZ plane. Shaft extends
    # through the isolated guide to a future external lever interface.
    x,y,z=egr_bypass_pivot()
    r=TM['egr_bypass_disc_radius']
    _,hi=egr_bypass_guide_limits()
    top=hi+TM['egr_bypass_shaft_extension']
    bottom=z-r
    q=cyl(r,.6,(x,y,z),'y')
    return q.union(cyl(.7,top-bottom,(x,y,(top+bottom)/2),'z'))

def egr_bypass_lever_center():
    x,y,_=egr_bypass_pivot()
    _,hi=egr_bypass_guide_limits()
    return x,y,hi+TM['egr_bypass_shaft_extension']/2

@cached_shape
def egr_bypass_lever():
    """Estimated external lever with shaft bore and distal linkage eye."""
    x,y,z=egr_bypass_lever_center()
    length=TM['egr_bypass_lever_length']
    t=TM['egr_bypass_lever_thickness']
    q=cyl(2.4,t,(x,y,z))
    q=q.union(box(length,3,t,(x+length/2,y,z)))
    q=q.union(cyl(2.5,t,(x+length,y,z)))
    return q.cut(cyl(.7,t+2,(x,y,z))).cut(cyl(1,t+2,(x+length,y,z)))

def egr_bypass_actuator_center():
    x,y,z=egr_bypass_lever_center()
    return x+TM['egr_bypass_actuator_offset_x'],y,z+TM['egr_bypass_actuator_offset_z']

@cached_shape
def egr_bypass_actuator_housing():
    """Estimated vacuum capsule with integral saddle, open rod guide and vacuum port."""
    x,y,z=egr_bypass_actuator_center()
    cx,cy,cz=egr_cooler_center()
    r=TM['egr_bypass_actuator_radius']
    h=TM['egr_bypass_actuator_length']
    t=TM['egr_bypass_actuator_wall']
    # Outer capsule and mounting saddle overlap, then trim saddle to
    # the cylindrical shell envelope, not the coolant cavity.
    q=cyl(r,h,(x,y,z),'x')
    bottom=cz+TM['egr_cooler_radius']-5
    q=q.union(box(8,8,z-bottom,(x,y,(z+bottom)/2)))
    q=q.cut(cyl(TM['egr_cooler_radius'],TM['egr_cooler_length'],(cx,cy,cz),'x'))
    q=q.cut(cyl(r-t,h-2*t,(x,y,z),'x'))
    q=q.cut(cyl(1.4,t+2,(x-h/2+t/2,y,z),'x'))
    # Small integral axial vacuum nipple on the opposite end.
    q=q.union(cyl(2,4,(x+h/2+1,y,z),'x'))
    q=q.cut(cyl(.8,t+5,(x+h/2+1,y,z),'x'))
    return q

@cached_shape
def egr_bypass_diaphragm():
    """Nominal membrane with central reinforced seat; deformation not modeled."""
    x,y,z=egr_bypass_actuator_center()
    r=TM['egr_bypass_actuator_radius']-TM['egr_bypass_actuator_wall']
    t=TM['egr_bypass_diaphragm_thickness']
    return cyl(r,t,(x,y,z),'x').cut(cyl(1.2,t+2,(x,y,z),'x'))

def egr_ball_stud_profile(shaft_radius,length,collar=None):
    """Single revolved meridian; local X points from ball center into shaft."""
    r=TM['egr_bypass_joint_radius']
    join=math.sqrt(r*r-shaft_radius*shaft_radius)
    profile=cq.Workplane('XY').moveTo(-r,0).threePointArc((0,r),(join,shaft_radius))
    if collar is not None:
        start,outer=collar
        profile=profile.lineTo(start,shaft_radius).lineTo(start,outer).lineTo(length,outer)
    else:
        profile=profile.lineTo(length,shaft_radius)
    return profile.lineTo(length,0).close().revolve(360,(0,0),(1,0))

@cached_shape
def egr_bypass_actuator_rod():
    """Axial plunger with integral rear retaining collar and free linkage end."""
    x,y,z=egr_bypass_actuator_center()
    t=TM['egr_bypass_diaphragm_thickness']
    lo=x-TM['egr_bypass_actuator_length']/2-TM['egr_bypass_rod_extension']
    hi=x+t/2+1
    return egr_ball_stud_profile(1.2,hi-lo,(hi-lo-1,2.5)).translate((lo,y,z))

def egr_bypass_joint_centers():
    x,y,z=egr_bypass_lever_center()
    ax,ay,az=egr_bypass_actuator_center()
    return ((x+TM['egr_bypass_lever_length'],y,az),
            (ax-TM['egr_bypass_actuator_length']/2-TM['egr_bypass_rod_extension'],ay,az))

@cached_shape
def egr_bypass_lever_pin():
    """Separate ball-ended pivot stud seated in the lever eye."""
    (x,y,z),_=egr_bypass_joint_centers()
    _,_,lz=egr_bypass_lever_center()
    lo=lz-TM['egr_bypass_lever_thickness']/2
    return egr_ball_stud_profile(1,z-lo).rotate((0,0,0),(0,1,0),90).translate((x,y,z))

def egr_bypass_link_pose(angle):
    """Rigid planar link on the positive-X slider branch, angle in degrees."""
    if not 0<=angle<=TM['egr_bypass_coupled_max_angle']:
        raise ValueError('outside estimated coupled range')
    a,b=egr_bypass_joint_centers()
    x,y,z=egr_bypass_lever_center()
    theta=math.radians(angle)
    arm=TM['egr_bypass_lever_length']
    length=b[0]-a[0]
    tip=(x+arm*math.cos(theta),y+arm*math.sin(theta),a[2])
    dx=math.sqrt(length**2-(tip[1]-b[1])**2)
    slider=(tip[0]+dx,b[1],b[2])
    return tip,slider,math.degrees(math.atan2(slider[1]-tip[1],dx)),slider[0]-b[0]

@cached_shape
def egr_bypass_link():
    """Estimated rigid link with open spherical seats; retention not modeled."""
    a,b=egr_bypass_joint_centers()
    q=box(b[0]-a[0],3.6,2,((a[0]+b[0])/2,a[1],a[2]))
    for center in (a,b):
        q=q.cut(cq.Workplane('XY').sphere(TM['egr_bypass_joint_radius']).translate(center))
    return q

def egr_motor_center():
    # Motor can parallel to the gear spindle, socket towards the head.
    return TM['egr_x']+36,177,intake_plenum_center()[2]+48

@cached_shape
def egr_motor_housing():
    """Estimated V338 can with connector and end bearing."""
    x,y,z=egr_motor_center()
    r=TM['egr_motor_radius']
    h=TM['egr_motor_length']
    t=TM['egr_motor_wall']
    q=cyl(r,h,(x,y,z),'y')
    q=q.cut(cyl(r-t,h-2*t,(x,y,z),'y'))
    # Motor shaft clearance at the cover.
    q=q.cut(cyl(1.2,t+2,(x,y+h/2-t/2,z),'y'))
    # Integral molded connector shroud on the free end. Dimensions and
    # orientation are packaging estimates, not an OEM connector drawing.
    w,depth,height=TM['egr_motor_connector_size']
    face=y-h/2
    q=q.union(box(w,depth+.4,height,(x,face-depth/2+.2,z)))
    wall=TM['egr_motor_connector_wall']
    recess=depth-wall
    q=q.cut(box(w-2*wall,recess+.2,height-2*wall,
                (x,face-depth+recess/2-.1,z)))
    # Molded latch on the keyed connector.
    q=q.union(box(w*.55,depth*.45,.5,
                  (x,face-depth*.55,z+height/2+.1)))
    # Front and rear swages, plus the cylindrical end bearing.
    for cy in (y-h/2+3,y+h/2-3):
        q=q.union(oil_ring(2*r+3,2*r-1,3,(x,cy,z),'y').edges('%Circle').fillet(.6))
    q=q.union(oil_ring(14,3,4,(x,y+h/2+1.6,z),'y'))
    return q

@cached_shape
def egr_gear_case():
    x,_,z=egr_motor_center()
    # The cover bridges the output spindle and offset electric motor.
    u=TM['egr_x']
    v=intake_plenum_center()[2]
    outline=[(u-19,v-12),(u-13,v-18),(u+9,v-18),(x+10,z-11),
             (x+10,z+9),(x-8,z+14),(u-19,v+22)]
    def cover(depth,back):
        return cq.Workplane('XZ',origin=(0,back,0)).polyline(outline).close().extrude(depth).edges('|Y').fillet(4)
    case=cover(13,206).union(cover(2,208).edges('>Y').chamfer(.7))
    case=case.union(cyl(15,35,(u,175.5,v),'y'))
    case=case.union(cyl(10,2,(u,207,v),'y'))
    for dx,dz in [(-13,-11),(-13,17),(8,-9),(23,26)]:
        boss=cyl(3.6,4,(u+dx,209,v+dz),'y').edges('>Y').fillet(.6)
        case=case.union(boss).cut(cyl(1.6,3,(u+dx,210,v+dz),'y'))
    # Seats for the two intermediate journals and the output spindle.
    # Estimated internal layout. Preserve the external register and bolt pads.
    for i,(cx,cz,r) in enumerate(egr_axes()):
        case=case.cut(cyl(r+1.1,7,(cx,200,cz),'y'))
        if i in (1,2):
            case=case.union(cyl(1.5,8,(cx,200,cz),'y'))
    case=case.cut(cyl(2.3,50,(u,178,v),'y'))
    case=case.cut(cyl(1.2,6,(x,195,z),'y'))
    return case.cut(cyl(4,8,(u,207,v),'y')).cut(cyl(7.1,4,(x,195,z),'y'))

def egr_axes():
    x,_,z=egr_motor_center()
    return [(x-12*i,z-16*i,r) for i,r in enumerate((8,12,8,12))]

@cached_shape
def egr_position_sensor():
    """Estimated G212 pickup in the output bearing cap."""
    x,z,_=egr_axes()[-1]
    body=cyl(8.2,4,(x,210,z),'y').edges('>Y').fillet(.7)
    body=body.union(cyl(3.9,4,(x,206.5,z),'y'))
    return body.cut(cyl(2.3,4,(x,206,z),'y')).union(box(9,1,3,(x,212.3,z)))

@cached_shape
def egr_drive_gear(i):
    """Illustrative module 1 spur train. Simplified flank and tip relief."""
    x,z,r=egr_axes()[i]
    pts=[]
    pitch=math.pi/r
    for j in range(2*r):
        for f,radius in [(-.35,r-.95),(-.12,r+.65),(.12,r+.65),(.35,r-.95)]:
            a=math.atan2(16,12)+(j+f+.5*(i%2))*pitch
            pts.append((x+radius*math.cos(a),z+radius*math.sin(a)))
    gear=cq.Workplane('XZ',origin=(0,202,0)).polyline(pts).close().extrude(4)
    if i in (1,2):
        return gear.cut(cyl(1.6,6,(x,200,z),'y'))
    if i==0:
        return gear.union(cyl(1,18,(x,190,z),'y')).union(cyl(9,17,(x,174,z),'y'))
    # Scotch yoke. The 6 mm eccentric runs in the horizontal stem slot.
    shaft=cyl(2,84,(x,165,z),'y')
    crank=box(10,3,4,(x+3,124.5,z)).edges('|Y').fillet(1.8)
    return gear.union(shaft).union(crank).union(cyl(1,6,(x+6,120.5,z),'y'))


def intake_shapes():
    return {'intake_manifold':intake_manifold(),'intake_manifold_gasket':intake_manifold_gasket(),'intake_mount_bolt_0':intake_mount_bolt(0),'intake_mount_bolt_1':intake_mount_bolt(1),'intake_mount_bolt_2':intake_mount_bolt(2),
            'v157_motor':v157_motor(),'intake_flap_housing':intake_flap_housing(),'intake_flap_disc':intake_flap_disc(),
            'egr_valve_and_pipe':egr_valve_and_pipe(),'egr_poppet':egr_poppet(),'egr_cooler':egr_cooler(),
            'egr_coolant_feed':egr_coolant_hose(-1),'egr_coolant_return':egr_coolant_hose(1),'egr_feed_pipe':egr_feed_pipe(),'egr_return_pipe':egr_return_pipe(),'egr_collector_gasket':egr_pipe_gasket(0),'egr_cooler_inlet_gasket':egr_pipe_gasket(-1),'egr_cooler_outlet_gasket':egr_pipe_gasket(1),'egr_bypass_flap':egr_bypass_flap(),'egr_bypass_lever':egr_bypass_lever(),'egr_bypass_actuator_housing':egr_bypass_actuator_housing(),'egr_bypass_diaphragm':egr_bypass_diaphragm(),'egr_bypass_actuator_rod':egr_bypass_actuator_rod(),'egr_bypass_lever_pin':egr_bypass_lever_pin(),'egr_bypass_link':egr_bypass_link(),'egr_motor_housing':egr_motor_housing(),
            'egr_gear_case':egr_gear_case(),'egr_position_sensor':egr_position_sensor(),
            **{f'egr_gear_{i}':egr_drive_gear(i) for i in range(4)}}

def charge_core_channels():
    x,y,z=TM['charge_core_center']
    n=TM['charge_channel_count']
    return [box(*TM['charge_channel_size'],(x,y,z+(i-(n-1)/2)*TM['charge_channel_pitch']))
            for i in range(n)]

@cached_shape
def intercooler_core():
    q=box(*TM['charge_core_size'],TM['charge_core_center'])
    for v in charge_core_channels(): q=q.cut(v)
    # Estimated transverse ambient-air slots between sealed charge passages.
    # Retain 2 mm walls on either side of each slot and continuous end lands.
    x,y,z=TM['charge_core_center']
    length,depth,height=TM['charge_core_size']
    count=TM['charge_channel_count']
    pitch=TM['charge_channel_pitch']
    slot=pitch-TM['charge_channel_size'][2]-4
    windows=[]
    for i in range(count-1):
        cz=z+(i-(count-2)/2)*pitch
        for j in range(-4,5):
            spacing=(length-8)/9
            windows.append(box(spacing-2,depth+2,slot,(x+j*spacing,y,cz)).val())
    # Recess both faces of each tube to expose the horizontal header bars.
    for i in range(count):
        cz=z+(i-(count-1)/2)*pitch
        for sign in (-1,1):
            windows.append(box(length-12,4,10,(x,y+sign*(depth/2-1),cz)).val())
    q=q.cut(cq.Compound.makeCompound(windows))
    return q

def charge_port(sign):
    # +X = gearbox. Port elevation is estimated from BMM AWD observations.
    _,y,z=TM['charge_core_center']
    edge=TM['charge_core_size'][0]/2+TM['charge_tank_size'][0]
    return sign*(edge+15),y,z-sign*TM['charge_port_drop']

def charge_tank_center(sign):
    x,y,_=charge_port(sign)
    return x-sign*40,y,TM['charge_core_center'][2]

def charge_tank_voids(sign):
    cx,y,z=charge_tank_center(sign)
    x,_,port_z=charge_port(sign)
    return [box(*TM['charge_tank_inner'],(cx-sign*2.5,y,z)),
            cyl(TM['charge_duct_inner_radius'],24,(x-sign*9,y,port_z),'x')]

@cached_shape
def intercooler_tank(sign):
    cx,cy,cz=charge_tank_center(sign)
    x,y,port_z=charge_port(sign)
    q=box(*TM['charge_tank_size'],(cx,cy,cz))
    q=q.faces('>X' if sign>0 else '<X').edges().fillet(5)
    for side in (-1,1):
        q=q.union(box(6,5,TM['charge_tank_size'][2]-4,(cx-sign*20,cy+side*24,cz)))
        for dz in range(-175,176,25):
            q=q.union(box(32,4,3,(cx+sign*3,cy+side*24,cz+dz)))
    q=q.union(cyl(TM['charge_duct_outer_radius'],15,(x-sign*7.5,y,port_z),'x'))
    end='inlet' if sign>0 else 'cooler'
    x,y,z=charge_end(end)
    q=q.union(cyl(26,4,(x-sign*2,y,z),'x').edges('<X' if sign>0 else '>X').fillet(1))
    q=q.union(charge_socket(end))
    for v in charge_tank_voids(sign): q=q.cut(v)
    return q

def charge_route_points(hot):
    y,z=intake_flap_axis()
    if hot:
        face,knee,_=outlet_landmarks()
        start=cq.Vector(*face)+outlet_axis()*TM['charge_hot_transition_length']
        # A10-10211: cross above the clutch housing inboard of the selector,
        # then drop in front of the starter to the low cooler hose (A21-0337).
        turn=cq.Vector(*knee)+riser_direction()*((HOT_X-knee[0])/riser_direction().x)
        return [start.toTuple(),knee,turn.toTuple(),(HOT_X,95,HOT_Z),
                (HOT_X,-165,HOT_Z),(327,-225,136),(327,-225,-74),
                (448,-225,-74),(448,charge_port(1)[1],-55),charge_port(1)]
    # The open V157 mouth faces the timing belt in the BMM photos.
    # Stay outside the accessory belt instead of crossing under the engine.
    mouth=TM['intake_flap_x']-TM['intake_flap_length']/2
    x,cy,cz=charge_port(-1)
    return [(x,cy,cz),(x-64,cy,cz),(x-64,-170,cz),
            (-332,-35,z),(-332,-y,z),(mouth,-y,z)]

def formed_hose(points,radius):
    """Circular elbows tangent to consecutive legs, including inclined runs."""
    vs=[cq.Vector(*p) for p in points]
    edges=[]
    prev=vs[0]
    for a,b,c in zip(vs,vs[1:],vs[2:]):
        u,v=(a-b).normalized(),(c-b).normalized()
        half=math.acos(max(-1,min(1,u.dot(v))))/2
        setback=radius/math.tan(half)
        if setback >= (b-prev).Length or setback >= (c-b).Length:
            raise ValueError("Insufficient straight hose between bends")
        p,q=b+u*setback,b+v*setback
        mid=b+(u+v).normalized()*(radius/math.sin(half)-radius)
        edges.extend([cq.Edge.makeLine(prev,p),cq.Edge.makeThreePointArc(p,mid,q)])
        prev=q
    edges.append(cq.Edge.makeLine(prev,vs[-1]))
    return cq.Wire.assembleEdges(edges)

def charge_route(hot,include_coupling=True):
    points=charge_route_points(hot)
    if hot and include_coupling:
        points[0]=outlet_landmarks()[0]
    return formed_hose(points,TM['charge_bend_radius'])

def charge_sweep(hot,radius):
    path=charge_route(hot)
    return cq.Workplane(cq.Plane(origin=path.startPoint(),normal=path.tangentAt(0))).circle(radius).sweep(path,isFrenet=False)

@cached_shape
def compressor_band():
    x,y,z=outlet_landmarks()[2]
    seat=z-12
    band=oil_ring(62,59,10,(x,y,seat)).edges('%Circle').fillet(.4)
    # Shallow worm-drive impressions, retaining a continuous inner strap.
    notch=box(1.55,2,6,(x,y+31.4,seat)).edges('|Y').fillet(.5)
    for angle in range(-75,76,7):
        if abs(angle)>21:
            band=band.cut(notch.rotate((x,y,0),(x,y,1),angle))
    saddle=box(19,7,8,(x,y+32,seat)).edges('|X').fillet(2)
    screw=cyl(2.6,25,(x,y+32,seat),'x')
    head=cq.Workplane('YZ',origin=(x+12,y+32,seat)).polygon(6,7).extrude(4)
    slot=box(2,7,1,(x+16,y+32,seat))
    clamp=band.union(saddle).union(screw).union(head.cut(slot))
    return riser_fit(clamp.cut(cyl(29.5,14,(x,y,seat))))

def hot_sections():
    _,knee,*run=charge_route_points(True)
    face,_,pipe=outlet_landmarks()
    front=(388,*run[-3][1:])
    return ([face,knee,pipe],[pipe,*run[:-3],front],[front,*run[-3:]])

def hot_joint(q):
    return cq.Workplane(obj=q.val().moved(cq.Plane(
        origin=hot_sections()[1][-1],xDir=(0,0,1),normal=(1,0,0)).location))

def hot_bead():
    return cyl(22.2,4,(0,0,15)).edges('%Circle').fillet(.9)

@cached_shape
def hot_band():
    # Estimated spring band with opposed tool ears.
    band=oil_ring(53,50,10,(0,0,7)).edges('%Circle').fillet(.35)
    band=band.cut(box(5,1.6,12,(26,0,7)))
    for side in (-1,1):
        ear=box(7,2,8,(29,side*1.8,7)).edges('|Y').fillet(1)
        band=band.union(ear.cut(box(3,4,4,(30,side*1.8,7))))
    return hot_joint(band)

# S21-0120 and A10-10211 constrain topology, not coordinates (mm).
HOT_X,HOT_Z=274,205
HOT_EYES=((HOT_X,71,246),(HOT_X-40,12,HOT_Z),(327,-190,-39))
HOT_TAB=((HOT_X-36,-66,HOT_Z),(HOT_X-36,-38,HOT_Z))

def hot_pipe_mounts(q):
    sections=[cq.Workplane('XZ',origin=(HOT_X,y,HOT_Z)).ellipse(rx,rz).val()
              for y,rx,rz in ((-76,21,21),(-53,25,22.5),(0,27,23),
                              (38,25,22.5),(63,21,21))]
    q=q.union(cq.Workplane(obj=cq.Solid.makeLoft(sections)))
    for i,(x,y,z) in enumerate(HOT_EYES):
        # Local Z points from the duct centre to the eye. The upper side
        # ear takes a vertical screw, the two end eyes take axial screws.
        h=(41,40,35)[i]
        web=box(6,23,h,(0,0,-h/2)).edges('|Z').fillet(2)
        for side in (-1,1):
            web=web.union(cq.Workplane('XZ',origin=(0,side*10+1.5,0))
                          .polyline([(-7,0),(7,0),(14,-h),(-14,-h)])
                          .close().extrude(3))
        boss=cyl(13,17,(0,0,0),'x').edges('%Circle').fillet(1)
        lip=cyl(10,20,(0,0,0),'x').edges('%Circle').fillet(.6)
        eye=web.union(boss).union(lip).cut(cyl(4.5,26,(0,0,0),'x'))
        if i==1:
            eye=eye.rotate((0,0,0),(0,1,0),-90)
        if i==2:
            eye=eye.rotate((0,0,0),(1,0,0),-90)
        q=q.union(eye.translate((x,y,z)))
    x,ya,z=HOT_TAB[0]
    y=ya+14
    tab=box(31,46,4,(x+8,y,z)).edges('|Z').fillet(3)
    for center in HOT_TAB:
        tab=tab.cut(cyl(3,8,center))
    for yy in (y-20,y,y+20):
        tab=tab.union(cq.Workplane('XZ',origin=(x,yy+1,z))
                      .polyline([(-5,1),(18,1),(18,12)]).close().extrude(2))
    return q.union(tab)

@cached_shape
def hot_section(index):
    pts=hot_sections()[index]
    r=TM['charge_duct_outer_radius'];ri=TM['charge_duct_inner_radius']
    bend=TM['charge_bend_radius']
    if index==0:
        x,y,z=pts[-1]
        # The rubber starts behind the crimp and wraps the pipe for 24 mm.
        pts[0]=(cq.Vector(*pts[0])+outlet_axis()*12).toTuple()
        q=service_sweep(pts,25,bend).cut(service_sweep(pts,ri,bend))
        profile=[(21,-24),(29.5,-24),(29.5,1),(24.9,19),(21,19)]
        cuff=(cq.Workplane('XZ').polyline(profile).close().revolve(360,(0,0),(0,1))
              .edges('<Z').fillet(.8).translate((x,y,z)).cut(pipe_nose()))
        return q.union(riser_fit(cuff))
    q=service_sweep(pts,r,bend)
    if index==1:
        spigot=cyl(21,20,(0,0,10)).union(hot_bead())
        shoulder=cyl(24,5,(0,0,-3)).edges('%Circle').fillet(.8)
        q=q.union(hot_joint(spigot)).union(hot_joint(shoulder))
        q=q.cut(hot_joint(cyl(ri,24,(0,0,11))))
        q=q.union(riser_fit(pipe_nose()))
        q=hot_pipe_mounts(q)
    elif index==2:
        cuff=cyl(25,24,(0,0,12)).edges('%Circle').fillet(.8)
        seat=cyl(21,21,(0,0,9.5)).union(hot_bead())
        q=q.union(hot_joint(cuff)).cut(hot_joint(seat))
        q=charge_spigot(q,'inlet')
    return q.cut(service_sweep(pts,ri,bend))

def pipe_nose():
    x,y,z=outlet_landmarks()[2]
    return (cyl(25,27,(x,y,z-13.5))
            .union(cyl(26.3,4,(x,y,z-4)).edges('%Circle').fillet(1))
            .union(cyl(29,4,(x,y,z-26)).edges('%Circle').fillet(.8)))

@cached_shape
def compressor_ferrule():
    male=cyl(23.3,17,(-8.5,0,0),'x').edges('<X').fillet(.7)
    for d,w in [(4,2.4),(11,2.6)]:
        male=male.cut(oil_ring(50,43,w,(-d,0,0),'x'))
    male=male.union(cyl(24,12,(6,0,0),'x'))
    male=male.union(cyl(26,8,(8,0,0),'x').edges('%Circle').fillet(.8))
    return outlet_frame(male.cut(cyl(19,32,(-2,0,0),'x')))

# BMM charge-air plate, positions 10–12. Keep the same tangent spans
# either side of each joint so flow samples follow the assembled bore.
def cold_sections():
    a,b,c,d,e,f=charge_route_points(False)
    lower=(b[0],-230,b[2])
    upper=(e[0],57,e[2])
    return ([a,b,lower],[lower,c,d,upper],[upper,e,f])

def map_seat():
    # Estimated outward-facing sender pad on the upper straight.
    x,_,z=cold_sections()[1][-1]
    return x-30,12,z

def charge_end(end):
    if end=='rear':
        return outlet_landmarks()[0]
    if end=='inlet':
        return charge_route_points(True)[-1]
    return charge_route_points(False)[{'cooler':0,'flap':-1}[end]]

@cached_shape
def charge_socket(end):
    x,y,z=(0,0,0) if end=='rear' else charge_end(end)
    sign=1 if end=='inlet' else -1
    q=oil_ring(53,47,17,(x+sign*8.5,y,z),'x').edges('>X' if sign>0 else '<X').fillet(.6)
    for side in (-1,1):
        window=box(2.5,8,32,(x+sign*11,y+side*25,z)).edges('|Y').fillet(.6)
        q=q.cut(window)
    return outlet_frame(q) if end=='rear' else q

@cached_shape
def charge_lock(end):
    x,y,z=(0,0,0) if end=='rear' else charge_end(end)
    sign=1 if end=='inlet' else -1
    # Spring legs pass through the windows and behind the spigot shoulder.
    path=[(-27,-22),(-23,-17),(-23,19),(-12,29),(12,29),(23,19),(23,-17),(27,-22)]
    q=service_sweep([(x+sign*11,y+a,z+b) for a,b in path],1,3)
    return outlet_frame(q) if end=='rear' else q

@cached_shape
def charge_end_seal(end):
    x,y,z=(0,0,0) if end=='rear' else charge_end(end)
    sign=1 if end=='inlet' else -1
    q=oil_ring(47,43,2.4,(x+sign*4,y,z),'x').edges('%Circle').fillet(.85)
    return outlet_frame(q) if end=='rear' else q

def charge_spigot(q,end):
    x,y,z=charge_end(end)
    sign=1 if end=='inlet' else -1
    q=q.union(cyl(23.3,17,(x+sign*8.5,y,z),'x').edges('<X' if sign>0 else '>X').fillet(.7))
    q=q.union(cyl(25,4,(x+sign*19.5,y,z),'x').edges('%Circle').fillet(.8))
    for d,w in [(4,2.4),(11,2.6)]:
        q=q.cut(oil_ring(50,43,w,(x+sign*d,y,z),'x'))
    return q

def charge_gland(upper):
    # Estimated split face groove in the 3 mm wall of both mating ends.
    center=cold_sections()[1][-1 if upper else 0]
    return oil_ring(2*TM['charge_duct_outer_radius']-1,
                    2*TM['charge_duct_inner_radius']+1,2,center,'y')

@cached_shape
def charge_seal(upper):
    return charge_gland(upper).edges('%Circle').fillet(.8)

@cached_shape
def cold_section(index):
    pts=cold_sections()[index]
    r,ri,bend=(TM[k] for k in ('charge_duct_outer_radius','charge_duct_inner_radius','charge_bend_radius'))
    q=service_sweep(pts,r,bend)
    for a,b in [(pts[0],pts[1]),(pts[-1],pts[-2])]:
        end='flap' if index==2 else 'cooler'
        if index!=1 and a==charge_end(end):
            q=charge_spigot(q,end)
            continue
        direction=(cq.Vector(*b)-cq.Vector(*a)).normalized()
        # Turned end beads, with a raised shoulder behind each clamp.
        for d,w,extra in [(4,6,2),(14,5,1.5)]:
            band=cq.Solid.makeCylinder(r+extra,w,cq.Vector(*a)+direction*(d-w/2),direction)
            q=q.union(cq.Workplane(obj=band).edges('%Circle').fillet(.7))
    if index in (0,1):
        q=q.cut(charge_gland(False))
    if index in (1,2):
        q=q.cut(charge_gland(True))
    if index==1:
        x,y,z=map_seat()
        pad=box(14,23,41,(x+7,y,z)).edges('|X').fillet(6)
        q=q.union(pad).cut(cyl(6,22,(x+9,y,z),'x'))
        q=q.cut(cyl(8,3,(x+.5,y,z),'x'))
        for dz in (-14,14):
            q=q.cut(cyl(2,8,(x+3,y,z+dz),'x'))
    if index==2:
        x,y,z=pts[-1]
        for offset in (28,36,44,52,60,68):
            q=q.union(cyl(r+2,5,(x-offset,y,z),'x').edges('%Circle').fillet(2))
    return q.cut(service_sweep(pts,ri,bend))

@cached_shape
def charge_clamp(upper):
    x,y,z=cold_sections()[1][-1 if upper else 0]
    r=TM['charge_duct_outer_radius']+2
    ring=oil_ring(2*r+3,2*r,10,(x,y,z),'y')
    saddle=box(17,9,6,(x,y,z+r+3.25)).edges('|X').fillet(1.5)
    screw=cyl(2,23,(x,y,z+r+3),'x')
    head=cq.Workplane('YZ',origin=(x-14,y,z+r+3)).polygon(6,6).extrude(4)
    return ring.union(saddle).union(screw).union(head)

@cached_shape
def charge_sender():
    # Combined G31/G42, recessed four-pin connector and two captive fixings.
    x,y,z=map_seat()
    q=box(5,21,39,(x-2.5,y,z)).edges('|X').fillet(6)
    q=q.union(cyl(5.5,15,(x+7.5,y,z),'x').edges('>X').fillet(1))
    q=q.union(box(15,22,21,(x-11,y,z)).edges('|X').fillet(4))
    plug=box(12,24,17,(x-12,y+19,z)).edges('|Y').fillet(3)
    plug=plug.cut(box(8,16,13,(x-12,y+25,z)).edges('|Y').fillet(1.5))
    q=q.union(plug).union(box(3,7,6,(x-18,y+19,z)))
    for dz in (-4.5,-1.5,1.5,4.5):
        q=q.union(box(1,10,1,(x-12,y+21,z+dz)))
    for dz in (-14,14):
        q=q.union(cyl(3,4,(x-7,y,z+dz),'x')).union(cyl(1.9,6,(x+3,y,z+dz),'x'))
        q=q.cut(cyl(1.5,3,(x-9,y,z+dz),'x'))
    return q

def charge_shapes():
    x,y,z=map_seat()
    return {'intercooler_core':intercooler_core(),
            'intercooler_inlet_tank':intercooler_tank(1),
            'intercooler_outlet_tank':intercooler_tank(-1),
            'compressor_ferrule':compressor_ferrule(),'compressor_hose':hot_section(0),'charge_pipe_hot':hot_section(1),
            'inlet_hose':hot_section(2),'hot_rear_lock':charge_lock('rear'),
            'hot_rear_seal':charge_end_seal('rear'),
            'hot_front_band':hot_band(),'charge_pipe_cold':cold_section(1),
            'cooler_hose':cold_section(0),'flap_hose':cold_section(2),
            'boost_sender':charge_sender(),'boost_seal':oil_ring(16,11,2,(x+1,y,z),'x'),
            'compressor_band':compressor_band(),'inlet_lock':charge_lock('inlet'),
            'inlet_end_seal':charge_end_seal('inlet'),
            'cooler_lock':charge_lock('cooler'),'flap_lock':charge_lock('flap'),
            'cooler_end_seal':charge_end_seal('cooler'),'flap_end_seal':charge_end_seal('flap'),
            'cooler_face_seal':charge_seal(False),'flap_seal':charge_seal(True),
            'cooler_band':charge_clamp(False),'flap_band':charge_clamp(True)}

def rounded_oil_route(points,r):
    vs=[cq.Vector(*p) for p in points]
    edges=[];prev=vs[0]
    for a,b,c in zip(vs,vs[1:],vs[2:]):
        u=(a-b).normalized();v=(c-b).normalized()
        assert abs(u.dot(v))<1e-8
        p=b+u*r;q=b+v*r
        m=b+(u+v)*(r*(1-1/math.sqrt(2)))
        if (p-prev).Length>1e-8: edges.append(cq.Edge.makeLine(prev,p))
        edges.append(cq.Edge.makeThreePointArc(p,m,q))
        prev=q
    edges.append(cq.Edge.makeLine(prev,vs[-1]))
    return cq.Wire.assembleEdges(edges)

def turbo_oil_points(feed):
    _,y,z=turbine_center()
    x=TM['turbo_center_x']
    if feed:
        fx,fy=LM['filter_xy']
        # Pass above the 02Q flange and descend outside the starter
        # pocket. Keep both oil ports unchanged.
        return [(x,y,z+30),(x,y,z+64),(225,y,z+64),
                (225,155,z+56),(210,100,210),(210,-165,210),(225,-216,210),
                (225,-216,-18),(155,-216,-18),(155,fy,-18),
                (fx,fy,-18),(fx,fy,LM['filter_bottom']-12.5)]
    return [(x,y,z-32),(x,y,z-43),(x,130,z-43),
            (x,130,TM['turbo_oil_return_z']),(x,107,TM['turbo_oil_return_z'])]

def turbo_oil_wire(feed):
    return formed_hose(turbo_oil_points(feed),
        TM['turbo_oil_feed_bend' if feed else 'turbo_oil_return_bend'])

def turbo_oil_sweep(feed,radius):
    a,b=map(cq.Vector,turbo_oil_points(feed)[:2])
    return cq.Workplane(cq.Plane(origin=a,normal=b-a)).circle(radius).sweep(
        turbo_oil_wire(feed),isFrenet=False)

def turbo_block_return_void():
    x,y,z=turbo_oil_points(False)[-1]
    return cyl(TM['turbo_oil_return_id']/2,22,(x,y-10,z),'y')

@cached_shape
def turbo_oil_line(feed):
    prefix='turbo_oil_feed' if feed else 'turbo_oil_return'
    q=turbo_oil_sweep(feed,TM[prefix+'_od']/2)
    if feed:
        x,y,z=turbo_oil_points(True)[0]
        union=cq.Workplane('XY').polygon(6,14).extrude(8).translate((x,y,z+1))
        q=q.union(union).union(cyl(5,6,(x,y,z+11)))
    else:
        x,y,z=turbo_oil_points(False)[-1]
        q=q.union(cyl(12,6,(x,y+3,z),'y'))
        # Recess the O-ring into the block face. The surrounding hollow
        # union screw is installed as a separate service component.
        q=q.cut(oil_ring(22,18,3,(x,y,z),'y'))
        x,y,z=turbo_oil_points(False)[3]
        for i in range(5):
            q=q.union(cyl(11,3,(x,y,z+33+i*5)).edges('%Circle').fillet(1))
    return q.cut(turbo_oil_sweep(feed,TM[prefix+'_id']/2))

@cached_shape
def turbo_support():
    # Schematic web from the outer side of the block skirt to the
    # underside of the exhaust collector, avoiding the rotor/oil lines.
    # X=-110, Y=95 mounting face on skirt, Z=60..70;
    # outer leg at Y=105 reaches collector lower face.
    z=collector_z()-TM['collector_outer'][2]/2
    # Estimated rounded pad corners in the seating planes. Keep the
    # block-side and collector-side central lands and the web overlaps.
    lower=box(12,14,10,(-110,102,65)).edges('|Y').fillet(1)
    upper=box(12,17,5,(-110,113.5,z-2.5)).edges('|Z').fillet(1)
    q=lower.union(box(12,5,z-64,(-110,107.5,(z+64)/2)))
    for dx in (-5,5):
        q=q.union(box(2,7,z-78,(-110+dx,111,(z+68)/2)).edges('|Z').fillet(.7))
    for height in (92,129,166,203):
        q=q.cut(box(6,12,24,(-110,108,height)).edges('|Y').fillet(2.8))
    q=q.union(upper)
    # Formed saddle from the support web to the coolant jacket.
    x,y,cz=egr_cooler_center()
    saddle=box(16,y-98,24,(-110,(y+118)/2,cz)).edges('|Y').fillet(3)
    saddle=saddle.cut(cyl(TM['egr_cooler_radius'],20,(-110,y,cz),'x'))
    return q.union(saddle)

# Estimated firewall carrier. Each solenoid has separate supply, switched
# outlet and filtered vent ports. No fixed through-bore across the spool.
VAC_Y=286
VAC_Z=290
VAC_X=(90,150)

def vacuum_takeoff():
    return tandem_mount_x()+AM['tandem_length']+17,0,CAM_Z+30

def vnt_nipple(extension=0):
    x,y,z=turbine_center()
    h=TM['turbo_actuator_top_offset']+8.5+extension
    a=math.radians(-10)
    return (x+TM['turbo_center_x']+TM['turbo_actuator_rod_x_offset']+h*math.sin(a),
            y+TM['turbo_actuator_outboard'],z+h*math.cos(a))

def vacuum_routes():
    x,_,z=vacuum_takeoff()
    a,b=VAC_X
    y=VAC_Y
    ex,ey,ez=egr_bypass_actuator_center()
    ex+=TM['egr_bypass_actuator_length']/2+3
    tip=vnt_nipple(19)
    # Points at the check valve and tee faces are shared by both hose ends.
    return {
        'vac_pump':[(x,0,z),(285,0,z),(285,72,z)],
        'vac_supply':[(285,96,z),(285,y,z),(a,y,z),(a,y,VAC_Z+32)],
        'vac_vnt':[vnt_nipple(),tip,(tip[0],y,tip[2]),(46,y,tip[2]-29),(61,y,238),(a,y,238),(a,y,VAC_Z-32)],
        'vac_bypass':[(ex,ey,ez),(0,ey,ez),(0,262,ez),(45,y,ez+18),(b,y,202),(b,y,VAC_Z-32)],
        'vac_vent':[(a,258,VAC_Z),(a,244,VAC_Z),(163,244,VAC_Z),
                    (163,244,turbine_center()[2]),(163,237,turbine_center()[2])],
    }

def vacuum_branches(name):
    # Straight tee legs inside a single molded hose, from the trunk axis.
    if name=='vac_supply':
        z=vacuum_takeoff()[2]
        return [('z',(x,VAC_Y,(z+end)/2),z-end)
                for x,end in ((VAC_X[1],VAC_Z+32),(222,338))]
    if name=='vac_vent':
        return [('y',(VAC_X[1],251,VAC_Z),14)]
    return []

@cached_shape
def vacuum_hose(name):
    pts=vacuum_routes()[name]
    bend=5 if name=='vac_vent' else 9
    def sweep(inner):
        r=1.6 if inner else 3
        if name=='vac_pump':
            # ID10 servo trunk with a smaller control takeoff.
            x,_,z=pts[0]
            end=306
            q=cyl(5 if inner else 7,end-x,((x+end)/2,0,z),'x')
            return q.union(cyl(r,72,(285,36,z),'y'))
        q=service_sweep(pts,r,bend)
        for axis,mid,length in vacuum_branches(name):
            q=q.union(cyl(r,length,mid,axis))
        return q
    return sweep(False).cut(sweep(True))

@cached_shape
def vacuum_check(servo):
    # Pump side at negative X / negative Y. Raised ring on consumer side.
    r=7 if servo else 3
    q=cyl(r,24).union(cyl(r+5,12).edges('%Circle').fillet(2))
    q=q.union(cyl(r+6,2,(0,0,3))).cut(cyl(5 if servo else 1.6,26))
    z=vacuum_takeoff()[2]
    if servo:
        return q.rotate((0,0,0),(0,1,0),90).translate((318,0,z))
    return q.rotate((0,0,0),(1,0,0),-90).translate((285,84,z))

@cached_shape
def booster_stub():
    # Estimated ID10 trunk with a stepped sleeve seated on the servo nipple.
    z=vacuum_takeoff()[2]
    pts=[(330,0,z),(369,0,z),(369,93,z),(398,217,z-28),(398,304,z-28)]
    tube=service_sweep(pts,7,23)
    sleeve=cyl(10.5,21,(398,297.5,z-28),'y').edges('%Circle').fillet(1.5)
    for y in (289,296,302):
        sleeve=sleeve.union(cyl(11.5,2,(398,y,z-28),'y').edges('%Circle').fillet(.65))
    tube=tube.union(sleeve).cut(service_sweep(pts,5,23))
    return tube.cut(cyl(7,6,(398,307,z-28),'y'))

@cached_shape
def vacuum_valve(n75):
    r=15 if n75 else 13
    q=cyl(r,41).edges('%Circle').fillet(3)
    for side in (-1,1):
        q=q.union(cyl(r+1,4,(0,0,side*15)).edges('%Circle').fillet(.8))
        q=q.union(cyl(5,8,(0,0,side*23)))
        q=q.union(cyl(3,9,(0,0,side*27.5)))
        q=q.cut(cyl(1.6,17,(0,0,side*24)))
    q=q.union(cyl(3,18,(0,-19,0),'y')).cut(cyl(1.6,21,(0,-18,0),'y'))
    # Keyed two-pin socket and slotted mounting foot.
    plug=box(23,15,16,(21,0,0)).edges('|X').fillet(3)
    plug=plug.cut(box(14,11,12,(27,0,0)).edges('|X').fillet(2))
    for dz in (-3,3):
        plug=plug.union(box(10,3,1,(24,0,dz)))
    foot=box(12,18,24,(0,19,0)).union(box(42,4,26,(0,26,0)).edges('|Y').fillet(4))
    for dx in (-15,15):
        foot=foot.cut(cyl(2.6,8,(dx,26,0),'y'))
    return q.union(plug).union(foot).translate((VAC_X[0 if n75 else 1],VAC_Y,VAC_Z))

@cached_shape
def vacuum_reservoir():
    q=cyl(26,76).edges('%Circle').fillet(20)
    q=q.union(cyl(27.5,4).edges('%Circle').fillet(1))
    q=q.union(box(20,10,36,(0,23,0))).union(cyl(3,14,(0,0,41)))
    q=q.cut(cyl(23,70).edges('%Circle').fillet(17)).cut(cyl(1.6,18,(0,0,41)))
    return q.translate((222,VAC_Y,VAC_Z))

@cached_shape
def vacuum_carrier():
    q=box(191,3,16,(155,315.5,VAC_Z)).edges('|Y').fillet(5)
    for x in VAC_X:
        for dx in (-15,15):
            # Captive hardware belongs to the carrier. Spindles enter
            # the pre-drilled valve feet with 0.2 mm radial clearance.
            u=x+dx
            q=q.cut(cyl(2.6,7,(u,315,VAC_Z),'y'))
            washer=cyl(5,1.2,(u,317.6,VAC_Z),'y')
            head=cq.Workplane('XZ',origin=(u,321,VAC_Z)).polygon(6,8).extrude(3)
            q=q.union(washer).union(head).union(cyl(2.4,8,(u,314,VAC_Z),'y'))
    for x in (120,185,241):
        q=q.cut(box(14,6,7,(x,315,VAC_Z)).edges('|Y').fillet(3))
    return q

def auxiliary_shapes():
    return dict(vac_n75=vacuum_valve(True),vac_n345=vacuum_valve(False),
                vac_reservoir=vacuum_reservoir(),vac_bracket=vacuum_carrier(),
                vac_check=vacuum_check(False),vac_servo_check=vacuum_check(True),
                vac_booster=booster_stub(),water_feed=jacket_pipe(-1),water_return=jacket_pipe(1),
                **{name:vacuum_hose(name) for name in vacuum_routes()})


# Cooling package. Estimated external dimensions in mm, based on the
# existing casting seats. The thermostat is shown in a fixed open state.
WATER_Z=HEAD_Z+9
RAD_Y=TM['charge_core_center'][1]+43
# S19-0301, items 1/2 and 18. Positions on the cover and return are estimates.
VENT_Y=-94
VENT_Z=HEAD_SEAT+28
VENT_CLIPS=(-105,105)
G83_SEAT=(-94,-155,162)
OIL_WATER_FEED=(16,-106,222)
OIL_WATER_RETURN=(-68,-211,-23)

@cached_shape
def head_outlet():
    z=WATER_Z
    seat=box(7,45,18,(195.5,-32,z)).edges('|X').fillet(5)
    for y in (-48,-16):
        seat=seat.union(cyl(5,10,(195,y,z),'x')).cut(cyl(2.6,12,(195,y,z),'x'))
    body=cyl(16,35,(216,-32,z),'x').edges('%Circle').fillet(1.4)
    q=seat.union(body).union(cyl(14,44,(213,-54,z),'y'))
    q=q.union(cyl(16,4,(213,-71,z),'y').edges('%Circle').fillet(.8))
    q=q.union(cyl(11,10,(235,-32,z),'x'))
    q=q.cut(cyl(6,51,(215,-32,z),'x')).cut(cyl(10.8,27,(214,-32,z),'x'))
    return q.cut(cyl(11,46,(213,-54,z),'y')).cut(cyl(8,16,(233,-32,z),'x'))

@cached_shape
def sender_g62():
    # Probe, flange, retaining groove and keyed two-pin socket.
    z=WATER_Z
    q=cyl(4,20,(229,-32,z),'x').edges('<X').fillet(1)
    q=q.union(cyl(7.9,7,(236.5,-32,z),'x'))
    q=q.union(cyl(10,3,(241.5,-32,z),'x')).union(cyl(8,8,(247,-32,z),'x'))
    shell=box(17,14,12,(258,-32,z)).edges('|X').fillet(4)
    shell=shell.cut(box(15,10,8,(261,-32,z)).edges('|X').fillet(2))
    for y in (-34,-30):
        shell=shell.union(box(9,1,2,(257,y,z)))
    return q.union(shell).union(box(7,5,2,(257,-32,z+6)))

@cached_shape
def g62_retainer():
    z=WATER_Z
    clip=box(2,24,25,(244,-32,z-1)).edges('|X').fillet(4)
    clip=clip.cut(cyl(8,4,(244,-32,z),'x')).cut(box(4,16,16,(244,-32,z-8)))
    return clip.union(box(6,15,2,(243.5,-32,z+11)))

@cached_shape
def regulator_housing():
    q=cyl(25,7,(-94,-83.5,162),'y')
    for dx,dz in ((-6,-27),(6,27)):
        lug=cyl(7,8,(-94+dx,-84,162+dz),'y')
        q=q.union(lug).cut(cyl(3.2,10,(-94+dx,-84,162+dz),'y'))
    q=q.union(cyl(21,33,(-94,-101,162),'y').edges('<Y').fillet(5))
    q=q.union(cyl(14,21,(-94,-121.5,162),'y'))
    q=q.union(cyl(16,4,(-94,-127,162),'y').edges('%Circle').fillet(.9))
    q=q.union(cyl(9,19,(-94,-106,179.5)))
    return (q.cut(cyl(18,34,(-94,-96,162),'y'))
             .cut(cyl(11,26,(-94,-120,162),'y')).cut(cyl(6,30,(-94,-106,177))))

@cached_shape
def coolant_regulator():
    # Open annular seat and spring cage inside the block-facing housing.
    q=oil_ring(36,25,3,(-94,-83.5,162),'y')
    for dx in (-13,13):
        q=q.union(box(3,21,4,(-94+dx,-94,162)))
    q=q.union(box(28,3,4,(-94,-103,162)))
    q=q.union(cyl(5,19,(-94,-96,162),'y'))
    q=q.union(cyl(12,2,(-94,-91,162),'y')).union(cyl(2,18,(-94,-85,162),'y'))
    wire=cq.Wire.makeHelix(2.4,11,8)
    spring=cq.Workplane('XZ').center(8,0).circle(.75).sweep(wire,isFrenet=True)
    return q.union(spring.rotate((0,0,0),(1,0,0),90).translate((-94,-91,162)))

@cached_shape
def engine_radiator():
    # Independent of the charge cooler. Flat water tubes link both
    # header tanks. Raised fins and edge crimps are integral to the mesh.
    y=RAD_Y
    q=box(492,23,277,(0,y,105)).edges('|X').fillet(2)
    for side in (-1,1):
        x=244*side
        tank=box(34,30,280,(x,y,105)).edges('|Z').fillet(8)
        q=q.union(tank).union(box(5,32,282,(side*228,y,105)).edges('|Z').fillet(1))
        for i in range(14):
            q=q.union(box(19,33,5,(side*235,y,-24+20*i)).edges('|X').fillet(2))
        q=q.union(cyl(14,24,(x,y,105+side*148)))
        q=q.union(cyl(15,4,(x,y,105+side*155)).edges('%Circle').fillet(.8))
    for i in range(34):
        q=q.union(box(456,26,2,(0,y,-27+i*8)).edges('|X').fillet(.8))
    for side in (-1,1):
        q=q.cut(box(25,22,272,(244*side,y,105)).edges('|Z').fillet(5))
        q=q.cut(cyl(11,36,(244*side,y,105+side*144)))
    holes=[box(474,15,4,(0,y,-27+8*i)).val() for i in range(34)]
    return q.cut(cq.Compound.makeCompound(holes))

TANK_X,TANK_Y=-472,65

@cached_shape
def header_tank():
    x,y=TANK_X,TANK_Y
    # Molded reservoir with a welded seam, pressure neck and two ports.
    q=cyl(46,91,(x,y,330)).edges('%Circle').fillet(33)
    q=q.union(cyl(49,5,(x,y,330)).edges('%Circle').fillet(1))
    q=q.union(cyl(18,22,(x,y,378))).union(cyl(8,23,(x,y,282)))
    q=q.union(cyl(6,23,(x,y-46.5,343),'y'))
    q=q.cut(cyl(42,83,(x,y,330)).edges('%Circle').fillet(30))
    return (q.cut(cyl(13,30,(x,y,378))).cut(cyl(5,34,(x,y,283)))
             .cut(cyl(3,31,(x,y-45,343),'y')))

@cached_shape
def pressure_cap():
    x,y=TANK_X,TANK_Y
    q=cyl(22,13,(x,y,395.5)).edges('>Z').fillet(3)
    for i in range(16):
        dx,dy=mul_direction(22,i*22.5)
        q=q.union(cyl(1.8,9,(x+dx,y+dy,394)))
    return q.union(box(36,8,5,(x,y,402)).edges('|Z').fillet(3))

def upper_pipe_path():
    # Rigid bleed line from the expansion hose to the high point of the
    # radiator supply, clearing the fuel lines and the G81 socket.
    return [(-148,VENT_Y,VENT_Z),(152,VENT_Y,VENT_Z),(213,-148,VENT_Z),
            (213,-148,303),(213,-131,289),(213,-131,WATER_Z+23)]

def coolant_paths():
    y=RAD_Y
    z=WATER_Z
    return {
        'radiator_upper':[(213,-76,z),(213,-149,z),(244,-207,292),(244,y,292),(244,y,265)],
        'radiator_lower':[(-244,y,-55),(-244,y,-120),(-68,y,-120),(-68,-211,-120),
                          (-68,-211,122),(-94,-178,162),(-94,-132,162)],
        'coolant_bypass':[(186,-106,z),(144,-106,z),(71,-106,222),(-94,-106,222),(-94,-106,189)],
        'tank_vent':[upper_pipe_path()[0],(-166,VENT_Y,VENT_Z),(-219,-112,VENT_Z),(-405,-120,365),
                     (-517,-75,377),(-517,-23,377),(TANK_X,-19,343),(TANK_X,TANK_Y-58,343)],
        'tank_return':[(TANK_X,TANK_Y,270.5),(TANK_X,TANK_Y,190),(-420,40,140),(-426,-99,57),
                       (-424,-213,-87),(-329,y,-87),(-273,y,-87)]
    }

@cached_shape
def coolant_line(name):
    pts=coolant_paths()[name]
    outer,inner,bend={'radiator_upper':(14,11,21),'radiator_lower':(14,11,18),
                      'coolant_bypass':(9,6,16),'tank_vent':(6,3,12),'tank_return':(8,5,19)}[name]
    def body(r,bore):
        q=service_sweep(pts,r,bend)
        if name=='radiator_upper':
            q=q.union(cyl(6 if bore else 9,27,(199.5,-106,WATER_Z),'x'))
        if name=='coolant_bypass':
            x,y,z=OIL_WATER_FEED
            q=q.union(cyl(6 if bore else 8,30.5,(x,y-15.25,z),'y'))
        if name=='radiator_lower':
            q=q.union(cyl(5 if bore else 8,29,(-258.5,RAD_Y,-87),'x'))
            if not bore:
                x,y,z=G83_SEAT
                q=q.union(cyl(12.5,22,(x,y,z+14)))
                q=q.union(cyl(13.5,3,(x,y,z+22)).edges('%Circle').fillet(.5))
        return q
    q=body(outer,False)
    for a,b in [(pts[0],pts[1]),(pts[-1],pts[-2])]:
        direction=(cq.Vector(*b)-cq.Vector(*a)).normalized()
        band=cq.Solid.makeCylinder(outer+1.7,6,cq.Vector(*a)+direction*4,direction)
        q=q.union(cq.Workplane(obj=band).edges('%Circle').fillet(.7))
    q=q.cut(body(inner,True))
    if name=='coolant_bypass':
        x,y,z=OIL_WATER_FEED
        q=q.union(oil_ring(18.6,16,3,(x,y-26.5,z),'y').edges('%Circle').fillet(.6))
    if name=='radiator_upper':
        q=q.cut(cyl(3,20,(213,-131,WATER_Z+10)))
    if name=='radiator_lower':
        x,y,z=OIL_WATER_RETURN
        q=q.cut(cyl(6,20,(x+10,y,z),'x'))
        x,y,z=G83_SEAT
        q=q.cut(cyl(4.1,20,(x,y,z+10))).cut(cyl(10,15,(x,y,z+22.5)))
    if name=='tank_vent':
        q=q.union(oil_ring(16,10,11,(-142.5,VENT_Y,VENT_Z),'x'))
    return q

def cooling_shapes():
    return dict(coolant_flange=head_outlet(),flange_seal=oil_ring(18,12,2,(191,-32,WATER_Z),'x'),
                g62=sender_g62(),g62_clip=g62_retainer(),
                g62_seal=oil_ring(16,8,2,(232,-32,WATER_Z),'x'),
                thermostat=coolant_regulator(),thermostat_housing=regulator_housing(),
                thermostat_seal=oil_ring(36,29,2,(-94,-81,162),'y'),
                radiator=engine_radiator(),expansion_tank=header_tank(),tank_cap=pressure_cap(),
                **{key:coolant_line(key) for key in coolant_paths()})


def turbo_service_shapes():
    return {'turbo_linkage':turbo_linkage(),
            'turbo_shield_upper':turbo_heat_shield(True),
            'turbo_shield_lower':turbo_heat_shield(False),
            'turbo_shield_support':shield_support(),
            'turbo_oil_feed_line':turbo_oil_line(True),
            'turbo_oil_return_line':turbo_oil_line(False),
            'turbo_support':turbo_support()}

def gas_flow_graph():
    """Illustrative directed network; physical flags apply only to local voids."""
    nodes={};edges=[]
    def edge(a,b,points,kind,physical=False,**phase):
        points=[list(p) for p in points]
        for name,point in ((a,points[0]),(b,points[-1])):
            if name in nodes: assert nodes[name]==point
            nodes[name]=point
        edges.append(dict(source=a,target=b,points=points,kind=kind,physical=physical,**phase))
    def samples(w):
        return [w.positionAt(i/128).toTuple() for i in range(129)]
    _,ty,tz=turbine_center();cx=TM['turbo_compressor_x']
    hot=samples(charge_route(True,include_coupling=False));cold=samples(charge_route(False))
    hot[0]=charge_route_points(True)[0];hot[-1]=charge_route_points(True)[-1]
    cold[0]=charge_route_points(False)[0];cold[-1]=charge_route_points(False)[-1]
    ax,ay,az,seam=airbox_layout()
    left=ax-AM['airbox_size'][0]/2;right=ax+AM['airbox_size'][0]/2
    dirty=seam-AM['airbox_size'][2]/2
    edge('ambient','airbox_dirty',[(right+30,ay,dirty),(ax,ay,dirty)],'cold',True)
    edge('airbox_dirty','airbox_clean',[(ax,ay,dirty),(ax,ay,az)],'cold')
    edge('airbox_clean','duct_in',[(ax,ay,az),(left,ay,az)],'cold',True)
    route=air_filter_bend_points();path=samples(rounded_oil_route(route,AM['airbox_bend_radius']))
    edge('duct_in','compressor_in',[(left,ay,az),*reversed(path[1:-1]),route[0],(100,ty,tz)],'cold',True)
    discharge=samples(formed_hose(discharge_points(),30))
    discharge[-1]=outlet_landmarks()[0]
    edge('compressor_in','compressor_out',[(100,ty,tz),*discharge],'hot')
    edge('compressor_out','hot_start',[discharge[-1],hot[0]],'hot',True)
    edge('hot_start','cooler_in',hot,'hot',True)
    # Distributor and collector follow the actual tank ports.
    half=TM['charge_core_size'][0]/2
    for i,q in enumerate(charge_core_channels()):
        z=q.val().Center().z
        _,cy,_=TM['charge_core_center']
        edge('cooler_in',f'core_in_{i}',[hot[-1],(half+22.5,cy,hot[-1][2]),(half,cy,z)],'hot')
        edge(f'core_in_{i}',f'core_out_{i}',[(half,cy,z),(-half,cy,z)],'cold',True)
        edge(f'core_out_{i}','cooler_out',[(-half,cy,z),(-half-22.5,cy,cold[0][2]),cold[0]],'cold')
    edge('cooler_out','flap',cold,'cold',True)
    y,z=intake_flap_axis(); y=-y
    # Pass the open disc beside its shaft and branch in port order.
    mix=(TM['egr_x'],y,z)
    edge('flap','plenum',[cold[-1],(cold[-1][0]+5,y+9,z),
        (-155,y+9,z),mix],'cold')
    previous,station='plenum',mix
    for i,(x,ix,ex) in enumerate(zip(XS,intake_port_xs(),exhaust_port_xs())):
        # Sample the same swept passage centerlines as the head geometry.
        # The connections around valve disks and into chambers are schematic.
        intake_floor=head_port_points(True,ix)
        exhaust_floor=head_port_points(False,ex)
        chamber=(x,0,HEAD_Z-5)
        iv=(x+inlet_side(x)*HM['valve_x_offset'],0,HEAD_Z-2)
        ev=(x-inlet_side(x)*HM['valve_x_offset'],0,HEAD_Z-2)
        ip=(ix,67,intake_port_z())
        ep=exhaust_floor[0]
        gate=dict(cylinder=i,valve='intake')
        branch=f'runner_mouth_{i}'
        edge(previous,branch,[station,(ix,y,z)],'cold',True)
        previous,station=branch,(ix,y,z)
        edge(branch,f'intake_{i}',[station,ip],'cold',False,**gate)
        edge(f'intake_{i}',f'iv_{i}',[*intake_floor,iv],'cold',False,**gate)
        edge(f'iv_{i}',f'chamber_{i}',[iv,chamber],'cold',False,**gate)
        gate=dict(cylinder=i,valve='exhaust')
        edge(f'chamber_{i}',f'ev_{i}',[chamber,ev],'exhaust',False,**gate)
        edge(f'ev_{i}',f'exhaust_{i}',[ev,*reversed(exhaust_floor[1:]),ep],'exhaust',False,**gate)
        pts=[(px,-py,pz) for px,py,pz in exhaust_runner_points(ex)]
        pts[0]=ep
        edge(f'exhaust_{i}','collector',[*pts,(0,120,collector_z())],'exhaust',True,**gate)
    edge('collector','turbine',[(0,120,collector_z()),(0,ty-41.5,tz+24),(0,ty,tz)],'exhaust')
    edge('turbine','dpf_interface',[(0,ty,tz),(-20,ty,tz),dpf_inlet()[0]],'exhaust')
    inlet=samples(formed_hose(dpf_inlet(),44))
    inlet[0]=dpf_inlet()[0]
    outlet=samples(formed_hose(DPF_EXIT,48))
    outlet[0]=DPF_EXIT[0]
    edge('dpf_interface','dpf_exit',[*inlet,DPF_EXIT[0]],'exhaust')
    edge('dpf_exit','front_exhaust_exit',outlet,'exhaust',True)
    egr=[(px,-py,pz) for px,py,pz in samples(egr_centerline())]
    # Local cooler tubes are physical; unbuilt connecting pipes are dashed.
    # Do not animate a direct hot collector-to-valve shortcut in parallel.
    ex,ey,ez=egr_cooler_center()
    half=TM['egr_cooler_length']/2
    ext=TM['egr_gas_spigot_length']
    ci=(ex-half-ext,ey,ez);co=(ex+half+ext,ey,ez)
    takeoff=egr_collector_takeoff_origin()
    edge('collector','egr_collector_port',[(0,120,collector_z()),takeoff],'egr',True)
    feed=samples(egr_feed_wire())
    feed[0],feed[-1]=egr_feed_points()[0],egr_feed_points()[-1]
    edge('egr_collector_port','egr_cooler_in',feed,'egr',True)
    for i,(ty,tz,ro,ri) in enumerate(egr_cooler_tube_axes()):
        a=(ex-half+5,ty,tz);b=(ex+half-5,ty,tz)
        edge('egr_cooler_in',f'egr_tube_in_{i}',[ci,(ex-half+5,ey,ez),a],'egr')
        edge(f'egr_tube_in_{i}',f'egr_tube_out_{i}',[a,b],'egr',True)
        edge(f'egr_tube_out_{i}','egr_cooler_out',[b,(ex+half-5,ey,ez),co],'egr')
    route=samples(egr_return_wire())
    route[0],route[-1]=egr_return_points()[0],egr_return_points()[-1]
    edge('egr_cooler_out','egr_return_port',route,'egr',True)
    edge('egr_return_port','egr_in',[route[-1],
        (egr[0][0],egr[0][1]+14,route[-1][2]),
        (egr[0][0],egr[0][1]+14,egr[0][2]+3),
        (egr[0][0],egr[0][1],egr[0][2]+3),egr[0]],'egr')
    # The centerline intersects the nominal poppet. Keep this local valve
    # transition explicitly conceptual until a resolved flow path exists.
    edge('egr_in','egr_out',egr,'egr')
    edge('egr_out','plenum',[egr[-1],(TM['egr_x'],egr[-1][1],z),mix],'egr')
    return dict(nodes=nodes,edges=edges,status='illustrative valve-gated gas paths; no CFD or flow rates')

AM=S['accessory_model']

def damper_groove_centers():
    return [(i-(AM['damper_grooves']-1)/2)*AM['damper_groove_pitch']
            for i in range(AM['damper_grooves'])]

@cached_shape
def accessory_crank_damper_hub():
    w=AM['damper_width']
    q=cyl(AM['damper_hub_radius'],w,axis='x')
    # Blind bore opens toward engine; flat bottom seats against crank extension.
    q=q.cut(cyl(AM['damper_bore_radius'],w/2+1,(w/4+.5,0,0),'x'))
    q=q.cut(cyl(7.3,w+2,axis='x'))
    # Four socket heads stay with the spinning hub in all exchange formats.
    for i in range(4):
        a=math.pi/4+i*math.pi/2
        y,z=25*math.cos(a),25*math.sin(a)
        q=q.cut(cyl(4.2,3,(-w/2+.5,y,z),'x'))
        # Estimated shallow counterbore for the fastener head seating face.
        # Keep the original blind pocket depth and all mounting interfaces.
        q=q.cut(cyl(6,2,(-w/2,y,z),'x'))
        head=cyl(7,5,(-w/2-2.5,y,z),'x').edges('<X').chamfer(.7)
        drive=cq.Workplane('YZ',origin=(-w/2-6,y,z)).polygon(6,7).extrude(4)
        q=q.union(head.cut(drive))
    return q

@cached_shape
def accessory_crank_damper_elastomer():
    w=AM['damper_width']
    return cyl(AM['damper_elastomer_outer_radius'],w,axis='x').cut(
        cyl(AM['damper_hub_radius'],w+2,axis='x'))

@cached_shape
def accessory_crank_damper_ring():
    w=AM['damper_width'];r=AM['damper_outer_radius']
    q=cyl(r,w,axis='x').cut(cyl(AM['damper_elastomer_outer_radius'],w+2,axis='x'))
    top=AM['damper_groove_top_width']/2
    root=AM['damper_groove_root_width']/2
    d=AM['damper_groove_depth']
    for x in damper_groove_centers():
        profile=[(x-root,r-d),(x+root,r-d),(x+top,r),(x+top,r+1),(x-top,r+1),(x-top,r)]
        cutter=cq.Workplane('XY').polyline(profile).close().revolve(360,(0,0),(1,0))
        q=q.cut(cutter)
    return pulley_face_recess(q,w,AM['damper_elastomer_outer_radius']+2,r*.79,1.5)

def accessory_shapes():
    return {'accessory_crank_damper_hub':accessory_crank_damper_hub(),
            'accessory_crank_damper_ring':accessory_crank_damper_ring(),
            'accessory_crank_damper_elastomer':accessory_crank_damper_elastomer()}

def grooved_unit_pulley(r,w):
    q=cyl(r,w,axis='x')
    top=AM['damper_groove_top_width']/2
    root=AM['damper_groove_root_width']/2
    d=AM['damper_groove_depth']
    for x in damper_groove_centers():
        profile=[(x-root,r-d),(x+root,r-d),(x+top,r),(x+top,r+1),(x-top,r+1),(x-top,r)]
        q=q.cut(cq.Workplane('XY').polyline(profile).close().revolve(360,(0,0),(1,0)))
    return q

@cached_shape
def alternator_housing():
    x,y,z=AM['alternator_center']
    l=AM['alternator_length'];r=AM['alternator_radius']
    # Estimated rounded cast end rims; preserve the cylindrical envelope.
    q=cyl(r,l,(x,y,z),'x').edges('%Circle').fillet(1.5)
    q=q.cut(cyl(AM['alternator_chamber_radius'],AM['alternator_chamber_length'],(x,y,z),'x'))
    q=q.cut(cyl(AM['alternator_bore_radius'],l+2,(x,y,z),'x'))
    # Axial ventilation slots in rear cover, avoiding the bearing boss.
    for i in range(12):
        a=2*math.pi*i/12
        q=q.cut(box(20,8,18,(x+l/2-5,0,43)).edges('|X').fillet(2).rotate((0,0,0),(1,0,0),math.degrees(a)).translate((0,y,z)))
    # Radial vents open into the existing chamber. Leave the mounting land intact.
    vents=[]
    for angle in range(0,360,20):
        for dx in (-31,31):
            vent=box(26,10,18,(x+dx,0,r-5)).edges('|Z').fillet(3)
            vents.append(vent.rotate((0,0,0),(1,0,0),angle).translate((0,y,z)).val())
        vent=box(20,9,18,(x-l/2+5,0,43)).edges('|X').fillet(3)
        vents.append(vent.rotate((0,0,0),(1,0,0),angle).translate((0,y,z)).val())
    q=q.cut(cq.Compound.makeCompound(vents))
    # Integral mounting ear reaches the flat bracket interface Y=-105.
    q=q.union(box(24,20,18,(-150,-115,65)).edges('|Y').fillet(1.5))
    return q

@cached_shape
def alternator_rotor():
    # Local origin at alternator axis; integral shaft seats at pulley back face.
    x,y,z=AM['alternator_center']
    lo=AM['damper_x']+AM['unit_pulley_width']/2-x
    hi=AM['alternator_length']/2-2
    q=cyl(AM['alternator_shaft_radius'],hi-lo,((hi+lo)/2,0,0),'x')
    q=q.union(cyl(AM['alternator_rotor_radius'],AM['alternator_rotor_length'],axis='x'))
    return q

@cached_shape
def alternator_pulley():
    r=AM['alternator_pulley_radius'];w=AM['unit_pulley_width']
    q=grooved_unit_pulley(r,w)
    return pulley_face_recess(q,w,r*.45,r*.79,1.8)

@cached_shape
def ac_compressor_housing():
    x,y,z=AM['ac_center']
    r,l=AM['ac_radius'],AM['ac_length']
    q=cyl(r,l,(x,y,z),'x').edges('%Circle').fillet(2)
    # Two estimated shallow circumferential casing seams, not separate parts.
    for offset in (-l/4,l/4):
        profile=[(offset-1,r+1),(offset-1,r-.8),
                 (offset+1,r-.8),(offset+1,r+1)]
        groove=cq.Workplane('XY').polyline(profile).close().revolve(360,(0,0),(1,0))
        q=q.cut(groove.translate((x,y,z)))
    # Leave axial ribs between shallow cast pockets and retain both end bands.
    pockets=[]
    for angle in range(0,360,30):
        for dx,width in [(0,59),(-55,23),(55,23)]:
            pocket=box(width,20,8,(x+dx,0,r)).edges('|Z').fillet(3)
            pockets.append(pocket.rotate((0,0,0),(1,0,0),angle).translate((0,y,z)).val())
    q=q.cut(cq.Compound.makeCompound(pockets))
    q=q.cut(cyl(AM['ac_bore_radius'],AM['ac_length']+2,(x,y,z),'x'))
    # Estimated cylinder barrel seat, concentric to the pulley shaft.
    q=q.cut(cyl(37,100,(x,y,z),'x'))
    q=q.union(box(24,30,18,(-150,-120,-65)).edges('|Y').fillet(1.5))
    return q

@cached_shape
def ac_compressor_pulley():
    q=grooved_unit_pulley(AM['ac_pulley_radius'],AM['unit_pulley_width'])
    # Shaft integral with pulley, extending to compressor bore.
    w=AM['unit_pulley_width']
    q=pulley_face_recess(q,w,AM['ac_shaft_radius']+5,AM['ac_pulley_radius']*.79,2.5)
    return q.union(cyl(AM['ac_shaft_radius'],115,(w/2+56.5,0,0),'x'))

@cached_shape
def accessory_mount_bracket():
    # Radiator-side skirt contact at Y=-95. Retain the original bracket
    # envelope and continuous rear mounting face; soften only the four
    # longitudinal edges parallel to Y, away from the planar contact core.
    q=box(24,10,148,(-150,-100,0)).edges('|Y').fillet(2)
    for z in (-25,25):
        q=q.cut(cyl(4.2,12,(-150,-100,z),'y'))
    return q

def accessory_belt_layout():
    v=AM
    centers=((0,0),(-v['ac_center'][1],v['ac_center'][2]),
             (-v['alternator_center'][1],v['alternator_center'][2]),
             (-v['tensioner_yz'][0],v['tensioner_yz'][1]))
    d=v['damper_groove_depth']/2
    radii=(v['damper_outer_radius']-d,v['ac_pulley_radius']-d,
           v['alternator_pulley_radius']-d,
           -(v['tensioner_radius']-v['belt_outer_offset']+v['tensioner_back_clearance']))
    return solve_path(centers,radii)

@cached_shape
def accessory_belt():
    path=accessory_belt_layout()
    w=AM['belt_width'];out=AM['belt_outer_offset'];inside=AM['belt_backing_inner_offset']
    def band(a,b,x,width):
        solid=cq.Solid.extrudeLinear(belt_wire(path,a,x),[belt_wire(path,b,x)],cq.Vector(width,0,0))
        return cq.Workplane('XY').newObject([solid])
    q=band(out,inside,-w/2,w)
    # Narrow rectangular longitudinal ribs provide clearance within the
    # trapezoidal pulley grooves; overlap the backing for a true single solid.
    rw=AM['belt_rib_width']
    for x in damper_groove_centers():
        q=q.union(band(inside-AM['belt_rib_overlap'],AM['belt_rib_tip_offset'],x-rw/2,rw))
    return _rear_side(q).translate((AM['damper_x'],0,0))

@cached_shape
def accessory_tensioner_arm():
    y,z=AM['tensioner_yz']
    # Integral axle runs through the roller bore, supported by a fixed
    # schematic arm seated on the existing bracket upper face Z=74.
    lo=AM['damper_x']-AM['tensioner_width']/2
    hi=-145
    q=cyl(AM['tensioner_axle_radius'],hi-lo,((lo+hi)/2,y,z),'x')
    # Clamp only the stationary sleeve between shoulder and washer.
    back=lo+AM['tensioner_width']
    q=q.union(cyl(7.35,5,(back+2.5,y,z),'x'))
    q=q.union(cyl(7.35,2,(lo-1,y,z),'x'))
    head=cyl(8.5,7,(lo-5.5,y,z),'x').edges('<X').fillet(.8)
    socket=cq.Workplane('YZ').polygon(6,9.24).extrude(6).translate((lo-10,y,z))
    q=q.union(head).cut(socket)
    # Estimated rounded longitudinal edges of the support arm; retain
    # the original flat bracket seating core and axle support envelope.
    arm=box(12,10,z-74,(-150,y,(z+74)/2)).edges('|Z').fillet(1.5)
    return q.union(arm)

@cached_shape
def accessory_tensioner_roller():
    r=AM['tensioner_radius'];w=AM['tensioner_width'];bore=AM['tensioner_bore_radius']
    q=cyl(r,w,axis='x').cut(cyl(bore+2.5+.05,w+2,axis='x'))
    q=pulley_face_recess(q,w,bore+3,r*.79,2.0)
    return pulley_face_recess(q.rotate((0,0,0),(0,1,0),180),w,bore+3,r*.70,1.0).rotate((0,0,0),(0,1,0),180)

def airbox_layout():
    x=AM['airbox_x'];_,_,z=turbine_center();y=AM['airbox_y']
    l,w,h=AM['airbox_size']
    seam=z-AM['airbox_lid_height']/2
    return x,y,z,seam

@cached_shape
def air_filter_box():
    x,y,z,seam=airbox_layout()
    l,w,h=AM['airbox_size'];t=AM['airbox_wall']
    q=box(l,w,h,(x,y,seam-h/2)).edges('|Z').fillet(7).edges('<Z').fillet(6)
    q=q.union(box(l+10,w+6,4,(x,y,seam-2)).edges('|Z').fillet(10))
    for side in (-1,1):
        for dx in range(-120,121,30):
            if side==-1 and dx in (-30,0): continue
            rib=box(4,7,h-14,(x+dx,y+side*w/2,seam-h/2))
            q=q.union(rib.edges('|Z').fillet(1.5))
    # Relief for the swept left tyre. Keep the wall continuous and
    # retain the full upper sealing ledge and inlet opening.
    def relief(pad):
        corner=(cq.Workplane('XY',origin=(0,0,seam-h-5))
                .polyline([(623-pad,-8),(770,-155-pad),(770,-8)])
                .close().extrude(55+pad))
        return corner
    cavity=box(l-2*t,w-2*t,h,(x,y,seam-h/2+t)).cut(relief(t*1.42))
    q=q.cut(relief(0)).cut(cavity)
    py,pz=AM['airbox_dirty_port']
    return q.cut(box(py,t+2,pz,(x-15,y-w/2,seam-h/2)))

@cached_shape
def air_filter_lid():
    x,y,z,seam=airbox_layout()
    l,w,_=AM['airbox_size'];h=AM['airbox_lid_height'];t=AM['airbox_wall']
    q=box(l,w,h,(x,y,z)).edges('|Z').fillet(7).edges('>Z').fillet(5)
    # The 65 mm outlet has only 2.5 mm to the seam on this 70 mm lid.
    q=q.union(box(l+10,w+6,2,(x,y,seam+1)).edges('|Z').fillet(10))
    top=z+h/2
    # Three long recessed panels and a shorter flat tool-mark pad.
    for dy in (-51,0,51):
        frame=box(177,35,5,(x+33,y+dy,top+1.5)).edges('|Z').fillet(4)
        pocket=box(169,27,5,(x+33,y+dy,top+3)).edges('|Z').fillet(3)
        q=q.union(frame.cut(pocket).edges('>Z').fillet(1))
    pad=box(65,157,6,(x-94,y,top+2)).edges('|Z').fillet(5).edges('>Z').fillet(2)
    q=q.union(pad)
    for side in (-1,1):
        for dx in (-100,0,100):
            p=(x+dx,y+side*(w/2+2),z)
            boss=cyl(7,h,p)
            screw=cyl(5,3,(*p[:2],top+1)).edges('>Z').fillet(.7)
            socket=cq.Workplane('XY',origin=(*p[:2],top+.6)).polygon(6,4).extrude(3)
            q=q.union(boss).union(screw).cut(socket)
    q=q.cut(box(l-2*t,w-2*t,h,(x,y,z-t)))
    return q.cut(cyl(AM['airbox_duct_id']/2,t+2,(x-l/2,y,z),'x'))

@cached_shape
def air_filter_element():
    x,y,z,seam=airbox_layout()
    l,w,_=AM['airbox_size'];t=AM['airbox_wall']
    el,ew,eh=AM['airbox_element_size'];seal=AM['airbox_seal_thickness']
    # Solid media envelope, not a porous-flow model. Integral perimeter
    # spans the entire housing lumen, with no bypass around the media.
    q=box(l-2*t,w-2*t,seal,(x,y,seam-seal/2))
    n=AM['airbox_pleats'];pitch=el/n
    points=[(-el/2,-seal+1),(el/2,-seal+1),(el/2,-eh)]
    for i in range(n):
        right=el/2-i*pitch
        points.extend([(right-pitch/2,-seal-3),(right-pitch,-eh)])
    media=cq.Workplane('XZ').polyline(points).close().extrude(ew/2,both=True).translate((x,y,seam))
    # Continuous top web avoids zero-thickness valleys.
    media=media.union(box(el,ew,3,(x,y,seam-seal-1)))
    return q.union(media)

def air_filter_duct_profile(inner=False):
    x,y,z,seam=airbox_layout()
    _,y,z=turbine_center()
    end=AM['airbox_turn_x']-AM['airbox_bend_radius']-10
    start=TM['turbo_compressor_x']+TM['turbo_compressor_length']/2
    mid=AM['airbox_transition_end_x']
    radius=AM['airbox_duct_id' if inner else 'airbox_duct_od']/2
    r=TM['turbo_compressor_inlet_radius']+(0 if inner else 3)
    if inner:
        pts=[(start-1,0),(start-1,r),(start,r),(mid,radius),(end+1,radius),(end+1,0)]
    else:
        a,b=AM['airbox_maf_x'];mr=AM['airbox_maf_od']/2
        pts=[(start,0),(start,r),(mid,radius),(a,radius),(a,mr),(b,mr),(b,radius),(end,radius),(end,0)]
    straight=cq.Workplane('XY').polyline(pts).close().revolve(360,(0,0),(1,0)).translate((0,y,z))
    points=air_filter_bend_points(inner)
    a,b=map(cq.Vector,points[:2])
    bent=cq.Workplane(cq.Plane(origin=a,normal=b-a)).circle(radius).sweep(
        rounded_oil_route(points,AM['airbox_bend_radius']),isFrenet=False)
    return straight.union(bent)

def air_filter_bend_points(inner=False):
    x,y,z,_=airbox_layout();_,ty,_=turbine_center()
    turn=AM['airbox_turn_x'];r=AM['airbox_bend_radius']
    return [(turn-r-11,ty,z),(turn,ty,z),(turn,y,z),
            (x-AM['airbox_size'][0]/2+(1 if inner else 0),y,z)]

def maf_datum():
    x,y,z,_=airbox_layout()
    return x-AM['airbox_size'][0]/2-37,y,z

@cached_shape
def air_filter_to_turbo_duct():
    _,y,z=turbine_center()
    x=AM['breather_duct_x'];h=AM['breather_duct_boss_height']
    # Flat integrated branch seat; rectangular lumen avoids intersecting
    # orthogonal cylindrical STEP surfaces. Preserve the main axial lumen.
    outer=air_filter_duct_profile().union(box(26,26,h-25,(x,y,z+(h+25)/2)))
    # Molded flexible section between the reducer and breather branch.
    a,b=AM['airbox_maf_x']
    for i in range(13):
        station=a+3+(b-a-6)*i/12
        bead=cyl(AM['airbox_maf_od']/2+2,3,(station,y,z),'x').edges('%Circle').fillet(1.4)
        outer=outer.union(bead)
    for station in (155,171,272,281):
        outer=outer.union(cyl(35,5,(station,y,z),'x').edges('%Circle').fillet(1))
    # Clean-side reference air for the two vacuum solenoids.
    outer=outer.union(cyl(4,16,(163,y+34,z),'y'))
    outer=outer.cut(cyl(1.6,20,(163,y+34,z),'y'))
    duct=outer.cut(air_filter_duct_profile(True)).cut(box(18,18,h-20+2,(x,y,z+(h+20)/2)))
    # The G70 cartridge enters the clean-air lumen from the inboard side.
    ax,ay,az=maf_datum()
    return duct.cut(box(16,18,10,(ax,ay+31,az)).edges('|Y').fillet(2))

def washer_inlet():
    # Visible blue hinged tab and neck. Lower reservoir envelope estimated.
    return [(-534,-189,286),(-534,-189,330),(-562,-144,358),
            (-562,-80,358),(-562,-80,382)]

@cached_shape
def washer_tank():
    x,y,_=washer_inlet()[0]
    q=box(70,94,125,(x,y,239.5)).edges('|Z').fillet(14).edges('%LINE and >Z').fillet(6)
    q=q.union(box(74,98,5,(x,y,268)).edges('|Z').fillet(15))
    q=q.union(service_sweep(washer_inlet(),16,19))
    q=q.union(cyl(21,7,(-562,-80,378.5)))
    q=q.cut(box(64,88,119,(x,y,239.5)).edges('|Z').fillet(12))
    return q.cut(service_sweep(washer_inlet(),13,19))

@cached_shape
def washer_cap():
    x,y,z=washer_inlet()[-1]
    lid=cyl(24,6,(x,y,z+3)).edges('>Z').fillet(2)
    tab=box(53,28,5,(x-8,y,z+3)).edges('|Z').fillet(8)
    q=lid.union(tab).union(cyl(4,23,(x-31,y,z+4),'y'))
    for dx in (-6,0,6):
        q=q.union(box(2,14,2,(x+dx,y,z+6)).edges('>Z').fillet(.7))
    return q


@cached_shape
def battery():
    # S5 008, long axis fore-aft. Bottom tray wraps the hold-down foot.
    x,y,z=502,40,210
    q=box(175,278,165,(x,y,z+82.5)).edges('|Z').fillet(5)
    q=q.union(box(175,278,7,(x,y,z+168.5)).edges('|Z').fillet(4))
    q=q.union(box(126,276,19,(x+23,y,z+180)).edges('|Z').fillet(3))
    q=q.union(box(182,285,8,(x,y,z-4)).edges('|Z').fillet(6))
    for sign in (-1,1):
        py=y+sign*112
        q=q.union(cyl(10,18,(x-65,py,z+181)))
        q=q.union(cyl(14,10,(x-65,py,z+181)))
        q=q.union(box(25,13,9,(x-46,py,z+181)).edges('|Z').fillet(2))
        q=q.union(cq.Workplane('XY',origin=(x-39,py,z+184)).polygon(6,11).extrude(5))
        q=q.union(box(15,40,3,(x+5,y+sign*86,z+188.5)).edges('|Z').fillet(3))
    handle=box(40,153,12,(x-61,y,z+177)).edges('|Z').fillet(6)
    return q.union(handle.cut(box(29,131,14,(x-61,y,z+177)).edges('|Z').fillet(4)))

def air_filter_shapes():
    return {'air_filter_box':air_filter_box(),'air_filter_lid':air_filter_lid(),
            'air_filter_element':air_filter_element(),'air_filter_to_turbo_duct':air_filter_to_turbo_duct()}

def tandem_mount_x():
    return HM['head_length']/2

def tandem_drive_origin():
    return (tandem_mount_x()+8,0,CAM_Z)

@cached_shape
def tandem_pump_housing():
    x=tandem_mount_x();l=AM['tandem_length']
    # Estimated cast waist, parting flange, vacuum cover and lower fuel pod.
    # Keep the original coupling, seat planes and three independent bores.
    face=x+l
    q=box(7,AM['tandem_width'],AM['tandem_height'],(x+28,0,CAM_Z)).edges('|X').fillet(6)
    q=q.union(cyl(40,36,(x+19,0,CAM_Z+11),'x'))
    q=q.union(box(34,78,51,(x+19,0,CAM_Z-23)).edges('|X').fillet(15))
    q=q.union(cyl(37,19,(face-10,0,CAM_Z+12),'x').edges('%Circle').fillet(2))
    q=q.union(box(22,81,43,(face-11,0,CAM_Z-24)).edges('|X').fillet(14))
    q=q.union(cyl(32,3,(face-.5,0,CAM_Z+12),'x'))
    # Raised rim around the domed cover and lands for the ports.
    q=q.union(cyl(35,4,(face,0,CAM_Z+12),'x').cut(cyl(32,6,(face,0,CAM_Z+12),'x')))
    q=q.union(cyl(13.5,6,(face-3,0,CAM_Z+30),'x'))
    for side in (-1,1):
        q=q.union(cyl(13,7,(face-3.5,side*AM['tandem_fuel_port_y'],
                              CAM_Z+AM['tandem_fuel_port_z_offset']),'x'))
    # Transverse ridge and cast pads visible above the gearbox.
    q=q.union(box(39,8,9,(x+24,0,CAM_Z+49)).edges('|X').fillet(3))
    for dy in (-17,17):
        q=q.union(box(22,5,10,(x+19,dy,CAM_Z+44)).edges('|X').fillet(2))
    # Cast cover lugs with recessed sockets; not separate fastener instances.
    for dy,dz in [(-25,36),(25,36),(-36,9),(36,9),(-21,-40),(21,-40)]:
        center=(face-9,dy,CAM_Z+dz)
        q=q.union(cyl(6,25,center,'x'))
        q=q.cut(cq.Workplane('YZ').polygon(6,5).extrude(5).translate((face,dy,CAM_Z+dz)))
    # Preserve the original port counterbore depths on the common datum.
    q=q.cut(cyl(13,4,(face+2,0,CAM_Z+30),'x'))
    # Integrated mounting flange contacts the existing head side walls.
    q=q.union(box(6,HM['head_width'],30,(x+3,0,HEAD_Z+70)))
    # Blind coaxial chamber clears the existing cam end and coupling.
    q=q.cut(cyl(AM['tandem_bore_radius'],42,(x+20,0,CAM_Z),'x'))
    # Separate local fuel and vacuum port cavities; no hydraulic internals.
    for side in (-1,1):
        y=side*AM['tandem_fuel_port_y']
        z=CAM_Z+AM['tandem_fuel_port_z_offset']
        q=q.cut(cyl(AM['tandem_fuel_port_radius'],17,(x+l-7.5,y,z),'x'))
        # Estimated annular recess around an integral port boss. Keep the
        # original pipe seating plane and the complete OD10 contact land.
        recess=cyl(9,3,(x+l-.5,y,z),'x').cut(cyl(6,5,(x+l-.5,y,z),'x'))
        q=q.cut(recess)
    q=q.cut(cyl(AM['tandem_vacuum_port_radius'],17,(x+l-7.5,0,CAM_Z+30),'x'))
    # Vacuum connection has its own wider integral boss, not a modeled hose.
    recess=cyl(12,3,(x+l-.5,0,CAM_Z+30),'x').cut(
        cyl(8,5,(x+l-.5,0,CAM_Z+30),'x'))
    q=q.cut(recess)
    # Barbed vacuum take-off toward the brake servo, with an open ID10.
    q=q.union(cyl(7,18,(face+8,0,CAM_Z+30),'x'))
    for d in (7,14):
        q=q.union(cyl(7.9,2,(face+d,0,CAM_Z+30),'x'))
    q=q.cut(cyl(5,23,(face+9,0,CAM_Z+30),'x'))
    # Recess the pressed gasket without moving either cam or hose port.
    q=q.cut(box(1.2,121,29,(x+.4,0,HEAD_Z+70)))
    # Carry the inner M8 through a cast ear to the cover face. A deep
    # counterbore here would break through the adjacent fuel port land.
    y,dz,r,depth=TANDEM_FIXINGS['tandem_upper_inner']
    q=q.union(cyl(r+3,depth-3,(x+(depth+3)/2,y,HEAD_Z+dz),'x'))
    for y,dz,r,depth in TANDEM_FIXINGS.values():
        z=HEAD_Z+dz
        q=q.cut(cyl(r+.2,depth+2,(x+depth/2,y,z),'x'))
        q=q.cut(cyl(r+3.6,60,(x+depth+30,y,z),'x'))
    # Section envelopes only, see models/pd_details.py.
    q=q.cut(cyl(7.5,12,(x+19,0,CAM_Z-28),'x'))
    return q.cut(cyl(4.2,10,(face-13,25,CAM_Z-20),'x'))

@cached_shape
def tandem_pump_drive():
    l=AM['tandem_drive_length']
    return cyl(AM['tandem_drive_radius'],l,(l/2,0,0),'x')

def fuel_filter_center():
    return (AM['fuel_filter_x'],AM['fuel_filter_y'],
            AM['fuel_filter_top']-AM['fuel_filter_height']/2)

def fuel_filter_cap_levels():
    """PU 936/1 x. Height includes both ends and the projecting upper lip."""
    _,_,z=fuel_filter_center()
    h=AM['fuel_filter_element_height']
    bottom,top=z-h/2,z+h/2
    return bottom,bottom+2.5,top-5.5,top


@cached_shape
def fuel_filter_housing():
    x,y,z=fuel_filter_center();h=AM['fuel_filter_height']
    r=AM['fuel_filter_diameter']/2;t=AM['fuel_filter_wall']
    # Estimated pressed canister profile with an integral folded carrier.
    q=cyl(r,h,(x,y,z)).edges('<Z and %Circle').fillet(2)
    for offset in (-h/2+12,h/2-18):
        profile=[(r+1,offset-1.5),(r-.6,offset-1.5),
                 (r-.6,offset+1.5),(r+1,offset+1.5)]
        groove=cq.Workplane('XZ').polyline(profile).close().revolve(360,(0,0),(0,1))
        q=q.cut(groove.translate((x,y,z)))
    q=q.union(box(5,26,124,(x-r-1,y,z)).edges('|Z').fillet(1))
    for dz in (-60,60):
        foot=box(32,26,4,(x-r-15,y,z+dz)).edges('|Z').fillet(6)
        q=q.union(foot.cut(cyl(4.5,6,(x-r-21,y,z+dz))))
    q=q.cut(cyl(r-t,h-2*t,(x,y,z)))
    q=q.cut(cyl(r+1,t+1,(x,y,z+h/2-t/2+.5)))
    # Lower seat against the cartridge end plate. The old insert floated
    # between the bottom and lid with no axial restraint.
    seat=fuel_filter_cap_levels()[0]
    base=z-h/2+t-1
    return q.union(cyl(18,seat-base,(x,y,(base+seat)/2)).edges('>Z').fillet(.8))


@cached_shape
def fuel_filter_lid():
    x,y,_=fuel_filter_center()
    t=AM['fuel_filter_wall'];r=AM['fuel_filter_diameter']/2
    top=AM['fuel_filter_top']
    q=cyl(r,t,(x,y,top-t/2))
    # Pressed lid, annular bead and five captive socket reliefs.
    q=q.union(cyl(r,2,(x,y,top+.5)).cut(cyl(r-3,4,(x,y,top+.5))))
    q=q.union(cyl(20,4,(x-13,y,top+1)).edges('>Z').fillet(2))
    for i in range(5):
        a=math.radians(180+72*i)
        px,py=x+42*math.cos(a),y+42*math.sin(a)
        q=q.union(cyl(4.8,4,(px,py,top+1.5)).edges('>Z').fillet(.65))
        q=q.cut(cq.Workplane('XY').polygon(6,4.4).extrude(4).translate((px,py,top+1)))
    # Radial seal captive on the register, compressed against the inner
    # canister wall. The lid and its seal are one catalog service set.
    seat=r-t
    q=q.union(oil_ring(2*(seat-2),2*(seat-4),8,(x,y,top-t-3.5)))
    band=oil_ring(2*seat,2*(seat-3),3.5,(x,y,top-t-4))
    q=q.union(band.edges('%Circle').fillet(.9))
    span=AM['tandem_fuel_port_y']
    bore=AM['fuel_line_id']/2
    for sign in (-1,1):
        py=y+sign*span
        q=q.union(cyl(8,2,(x,py,top+.5)).cut(cyl(5.3,4,(x,py,top+.5))))
        q=q.union(cyl(7,5,(x+22,py,top+2)))
        q=q.union(cyl(5,16,(x+22,py,top+9)))
        for dz in (10,15):
            q=q.union(cyl(5.8,1.5,(x+22,py,top+dz)))
    # Nominal fixed through-return state. Feed from the tank opens to the
    # outside of the media. Filtered fuel leaves via the centre register.
    lip=fuel_filter_cap_levels()[-1]
    q=q.union(cyl(14,top-lip-1,(x,y,(top-1+lip)/2)))
    q=q.union(cyl(AM['fuel_filter_element_inner_radius']-2,5,(x,y,lip-1.5)))
    for w,d,px,py in ((12,span+12,x,y+span/2),(34,12,x+11,y-span)):
        q=q.union(box(w,d,11,(px,py,top-6.5)).edges('|Z').fillet(5))
    for dx in (0,22):
        for side in (-1,1):
            q=q.cut(cyl(bore,30,(x+dx,y+side*span,top+5)))
    q=q.cut(cyl(bore,24,(x,y,top-17)))
    q=q.cut(cyl(bore+.2,span+4,(x,y+span/2,top-6),'y'))
    return q.cut(cyl(bore+.2,26,(x+11,y-span,top-6),'x'))


@cached_shape
def fuel_filter_element():
    """Pleated media between the two support end plates, no permeability."""
    x,y,_=fuel_filter_center()
    _,lower,upper,_=fuel_filter_cap_levels()
    r=AM['fuel_filter_element_radius']
    ri=AM['fuel_filter_element_inner_radius'];n=AM['fuel_filter_pleats']
    points=[]
    for j in range(2*n):
        a=math.pi*j/n
        rr=r if j%2==0 else r-AM['fuel_filter_pleat_depth']
        points.append((rr*math.cos(a),rr*math.sin(a)))
    q=cq.Workplane('XY').polyline(points).close().extrude(upper-lower).translate((x,y,lower))
    return q.cut(cyl(ri,upper-lower+2,(x,y,(upper+lower)/2)))


@cached_shape
def fuel_filter_core():
    """Perforated support with end plates and projecting annular top lip."""
    x,y,z=fuel_filter_center()
    bottom,lower,upper,top=fuel_filter_cap_levels()
    r=AM['fuel_filter_element_inner_radius']
    outer=AM['fuel_filter_element_radius']
    q=cyl(r,top-bottom,(x,y,z))
    for station in (bottom,upper):
        q=q.union(cyl(outer,2.5,(x,y,station+1.25)).edges('%Circle').fillet(.35))
    q=q.union(cyl(14.5,4,(x,y,top-2)).edges('>Z').fillet(.85))
    q=q.cut(cyl(r-2,top-bottom+2,(x,y,z)))
    for station in range(5):
        level=lower+(upper-lower)*(station+1)/6
        for axis in ('x','y'):
            q=q.cut(cyl(3.5,2*r+2,(x,y,level),axis))
    return q

def fuel_line_points(feed):
    side=1 if feed else -1
    y=side*AM['tandem_fuel_port_y']
    z=CAM_Z+AM['tandem_fuel_port_z_offset']
    x,fy,_=fuel_filter_center()
    # Two separated runs across the radiator face, then alongside
    # the timing-side G31/G42 pipe. Preserve both axial hose seats.
    turn,track,level=(289,-118,342) if feed else (267,-92,321)
    approach = level + (-10 if feed else 19)
    return [(tandem_mount_x()+AM['tandem_length'],y,z),
            (turn,y,z),(turn,track,level),
            (237,track,level),(165,-109 if feed else -94,354 if feed else 338),
            (-145,-109 if feed else -94,354 if feed else 338),(-218,track,level),(-239,track,level),(-332,track+22,level+9),
            (x,fy+2.4*y,approach),(x,fy+y,approach),(x,fy+y,AM['fuel_filter_top'])]

def fuel_sender_center():
    # Fitting on the straight return leg, upstream of the filter.
    _,y,z=fuel_line_points(False)[4]
    return 22,y,z

def fuel_line_wire(feed):
    return formed_hose(fuel_line_points(feed),AM['fuel_line_bend'])

def fuel_line_samples(feed):
    # The viewer consumes the same centreline as the physical tube.
    path=fuel_line_wire(feed)
    pts=[path.positionAt(i/256).toTuple() for i in range(257)]
    ends=fuel_line_points(feed)
    pts[0],pts[-1]=ends[0],ends[-1]
    return pts

def fuel_extensions():
    """Additional viewer tracks. Never draw a line across solid filter media."""
    x,y,_=fuel_filter_center()
    top=AM['fuel_filter_top']
    span=AM['tandem_fuel_port_y']
    depth=top-6
    clean=[(x,y+span,top),(x,y+span,depth),(x,y,depth),
           (x,y,fuel_filter_cap_levels()[-1]-5)]
    dirty=[(x+22,y+span,top-8),(x+22,y+span,top+17)]
    back=[(x,y-span,top),(x,y-span,depth),
          (x+22,y-span,depth),(x+22,y-span,top+17)]
    return [('fuel_filter_lid',True,clean),('fuel_filter_lid',True,dirty),
            ('fuel_filter_lid',False,back),
            ('tank_feed',True,vehicle_details.tank_line_samples(sys.modules[__name__],True)),
            ('tank_return_fuel',False,vehicle_details.tank_line_samples(sys.modules[__name__],False))]

def fuel_line_sweep(feed,radius):
    return service_sweep(fuel_line_points(feed),radius,AM['fuel_line_bend'])

@cached_shape
def fuel_line(feed):
    outer=AM['fuel_line_od']/2
    inner=AM['fuel_line_id']/2
    q=fuel_line_sweep(feed,outer).cut(fuel_line_sweep(feed,inner))
    # Estimated integral crimp-sleeve envelopes on the two straight ends.
    # Set back from the mating planes; retain the original terminal OD and lumen.
    length=AM['fuel_line_collar_length']
    setback=AM['fuel_line_collar_setback']
    radius=outer+AM['fuel_line_collar_radial_height']
    pts=fuel_line_points(feed)
    for end,neighbor in ((pts[0],pts[1]),(pts[-1],pts[-2])):
        direction=(cq.Vector(*neighbor)-cq.Vector(*end)).normalized()
        center=cq.Vector(*end)+direction*(setback+length/2)
        axis='x' if abs(direction.x)>.99 else 'z'
        collar=cyl(radius,length,center.toTuple(),axis).cut(
            cyl(inner,length+2,center.toTuple(),axis))
        q=q.union(collar)
    if not feed:
        x,y,z=fuel_sender_center()
        q=q.cut(cyl(2,outer+1,(x,y,z-(outer+1)/2)))
    return q

def tandem_fuel_shapes():
    return {'tandem_pump_housing':tandem_pump_housing(),
            'fuel_filter_housing':fuel_filter_housing(),
            'fuel_filter_lid':fuel_filter_lid(),'fuel_filter_element':fuel_filter_element(),
            'fuel_filter_core':fuel_filter_core(),
            'fuel_supply_line':fuel_line(True),'fuel_return_line':fuel_line(False)}

def cover_roof_z():
    return HEAD_Z+HM['head_height']+AM['valve_cover_height']

def cover_moulding(q, bottom, roof):
    # Perimeter mould seam and tapered buttresses on the radiator side.
    lip=box(380,137,3,(0,0,bottom+5)).edges('|Z').fillet(6)
    lip=lip.cut(box(376,128,5,(0,0,bottom+5)))
    q=q.union(lip)
    # Blind screw bosses for the two bleed-pipe clamps on the front skirt.
    for x in VENT_CLIPS:
        q=q.union(cyl(6.5,11,(x,-70.5,VENT_Z+12.5),'y'))
        q=q.cut(cyl(2.7,10,(x,-72,VENT_Z+12.5),'y'))
    for x in (-166,-114,-73,-19,31,88,133,169):
        fin=(cq.Workplane('YZ',origin=(x-1.5,0,bottom))
             .polyline([(-65,6),(-71,6),(-66,43),(-65,43)])
             .close().extrude(3))
        q=q.union(fin)
    # The upper moulding drops away diagonally at the gearbox corner.
    shoulder=(cq.Workplane('XY',origin=(0,0,roof-1))
              .polyline([(94,-41),(140,-41),(161,-26),(174,15),
                         (154,43),(88,43),(88,21),(94,12)])
              .close().extrude(6).edges('|Z').fillet(7).edges('>Z').fillet(3))
    q=q.union(shoulder)
    # Raised centreline along the front skirt, interrupted at each bolt.
    for x in (-145,-60,45,142):
        q=q.union(box(63,4,4,(x,-65,bottom+40)).edges('|X').fillet(1.6))
    # Low transverse webs between the circular mouldings.
    rw=AM['cover_reinforcement_rib_width']
    rh=AM['cover_reinforcement_rib_height']
    for x in AM['cover_reinforcement_rib_x']:
        # Terminate the timing-side web at the label surround.
        trim=14 if x<0 else 0
        rib=box(rw,AM['cover_reinforcement_rib_length']-trim,rh+1,
                (x,-trim/2,roof+(rh-1)/2))
        q=q.union(rib.edges('>Z').fillet(.8))
    # Raised perimeter of the rear identification flat.
    surround=box(114,29,4,(-89,39,roof+1)).edges('|Z').fillet(5)
    surround=surround.cut(box(108,23,4,(-89,39,roof+2)).edges('|Z').fillet(3))
    q=q.union(surround)
    # Radiused roots around the two stepped skirts.
    for x,y,r in VENT_PADS.values():
        collar=cyl(r+4,4,(x,y,roof+1)).edges('>Z').fillet(2.5)
        q=q.union(collar)
    # Paired horizontal webs join the bowl and pressure regulator.
    for y in (-20,1):
        q=q.union(box(52,4,5,(25,y,roof+1.5)).edges('>Z').fillet(1))
    for x,y,r in VENT_PADS.values():
        q=q.cut(cyl(r+.4,7,(x,y,roof+3.5)))
    x,y,r=VENT_PADS['vent_regulator']
    return q.cut(box(30,20,7,(x,y+r-7,roof+3.5)))

def cover_necks(q,roof,t):
    x,y=AM['filler_xy']
    outer=AM['filler_neck_outer_radius']
    h=AM['filler_neck_height']
    q=q.union(cq.Workplane(obj=cq.Solid.makeCone(outer+9,outer,h-1,(x,y,roof-1))))
    q=q.union(cyl(outer+1,3,(x,y,roof+h-1.5)).edges('>Z').fillet(.6))
    q=q.cut(cyl(AM['filler_neck_inner_radius'],h+t+2,(x,y,roof+(h-t)/2)))
    x,y=AM['breather_cover_xy']
    h=AM['breather_neck_height']
    _,vy,r=VENT_PADS['vent_regulator']
    start=vy+r+2
    q=q.union(box(26,y-start,13,(x,(start+y)/2,roof+5.5)))
    q=q.union(cyl(AM['breather_od']/2,h+1,(x,y,roof+(h-1)/2)))
    q=q.union(oil_ring(28,20,3,(x,y,roof+h-2)).edges('%Circle').fillet(.6))
    q=q.cut(cyl(AM['breather_id']/2,h+t+2,(x,y,roof+(h-t)/2)))
    return q.cut(regulator_port())

@cached_shape
def valve_cover():
    l,w=HM['head_length'],HM['head_width']
    h=AM['valve_cover_height'];t=AM['valve_cover_wall']
    bottom=HEAD_Z+HM['head_height'];roof=cover_roof_z()
    r=AM['cover_roof_corner_radius']
    outer=box(l,w,h,(0,0,bottom+h/2)).edges('>Z').fillet(r)
    inner=box(l-2*t,w-2*t,h,(0,0,bottom+h/2-t)).edges('>Z').fillet(r-t)
    q=cover_moulding(outer.cut(inner),bottom,roof)
    for x,y,z in cover_stations():
        q=q.union(cyl(7.5,52,(x,y,z+26)).edges('>Z').fillet(1.5))
        q=q.cut(cyl(2.7,58,(x,y,z+28))).cut(cyl(5.6,12,(x,y,z+54)))
    for x,y,radius in VENT_PADS.values():
        q=q.cut(cyl(radius-5,6,(x,y,roof-1)))
    q=q.cut(cover_gasket())
    q=q.cut(cyl(20,6.5,(-187.25,0,CAM_Z),'x'))
    # End-wall reliefs continue the head cam tunnel and clear the full
    # rocker pivot shaft. Cut only the cover, not either rotating assembly.
    q=q.cut(cyl(VM['cam_base_radius']+AM['cover_cam_radial_clearance'],l+2,(0,HM['cam_axis_y'],CAM_Z),'x'))
    q=q.cut(cyl(VM['rocker_pivot_radius']+AM['cover_rocker_radial_clearance'],l+2,(0,VM['rocker_axis_y'],HEAD_Z+VM['rocker_axis_z']),'x'))
    return cover_necks(q,roof,t)

@cached_shape
def oil_filler_cap():
    x,y=AM['filler_xy'];h=AM['filler_cap_height']
    z=cover_roof_z()+AM['filler_neck_height']
    r=AM['filler_cap_radius']
    q=cyl(r,h,(x,y,z+h/2)).edges('>Z').fillet(2)
    q=q.cut(cyl(r-4,4,(x,y,z+h)).edges('<Z').fillet(1))
    q=q.cut(filler_seal())
    grip=box(2*r-4,11,10,(x,y,z+h+2)).edges('|Z').fillet(4).edges('>Z').fillet(2)
    q=q.union(grip)
    # Raised oil-can pictogram on the front half of the cap.
    mark=(cq.Workplane('XY',origin=(x,y-15,z+h-2.5))
          .polyline([(-8,-3),(4,-3),(12,3),(5,1),(3,3),(-8,3)])
          .close().extrude(1.4))
    mark=mark.cut(box(9,3,3,(x-2,y-15,z+h-2)))
    q=q.union(mark).union(cyl(1.25,1.4,(x+12,y-16,z+h-1.8)))
    return q.union(cyl(AM['filler_neck_inner_radius']-.15,5,(x,y,z-1.5)))

def breather_points():
    x,y=AM['breather_cover_xy'];_,dy,dz=turbine_center()
    high=AM['breather_high_z'];endx=AM['breather_duct_x']
    return [(x,y,cover_roof_z()+AM['breather_neck_height']),
            (x,y,high),(x,110,high),(165,187,359),(endx,dy,338),
            (endx,dy,dz+AM['breather_duct_boss_height'])]

def breather_sweep(radius):
    pts=breather_points();a,b=map(cq.Vector,pts[:2])
    return cq.Workplane(cq.Plane(origin=a,normal=b-a)).circle(radius).sweep(
        formed_hose(pts,AM['breather_bend']),isFrenet=False)

@cached_shape
def crankcase_breather_hose():
    q=breather_sweep(AM['breather_od']/2).cut(breather_sweep(AM['breather_id']/2))
    x,y,z=breather_points()[-1]
    for offset in (5,15,23,31,39,47):
        q=q.union(oil_ring(28,20,5,(x,y,z+offset)).edges('%Circle').fillet(1))
    return q

def cover_shapes():
    return {'cover_gasket':cover_gasket(),'filler_seal':filler_seal(),
            'oil_separator':vent_module('oil_separator'),'vent_regulator':vent_module('vent_regulator'),
            'valve_cover':valve_cover(),'oil_filler_cap':oil_filler_cap(),
            'crankcase_breather_hose':crankcase_breather_hose()}


# dev.4d.1: local lateral relocation; do not reflect the engine or its motion.
# dev.4d.2: CHRA, compressor and oil services now follow +Y.
# The integral exhaust casting still uses its legacy local construction.
# Remaining vehicle-side routing and regression updates are separate increments.
def _rear_side(shape):
    # Reflect only the resulting solid, never the original workplane context.
    return cq.Workplane('XY').newObject([q.mirror('XZ',(0,0,0)) for q in shape.vals()])

def head_injector_void(x, wall=0):
    """Existing PD bore, optionally expanded by an estimated isolation wall."""
    # The cast port backing also surrounds the upper body and connector.
    # Allow 1 mm around the lateral lug and open the pocket from above.
    y=VM['injector_y']
    bore=cyl(HM['injector_bore']/2+wall,82+2*wall,(x,y,HEAD_Z+39))
    lug=box(14+2*wall,18+2*wall,44+2*wall,(x,y+8,HEAD_Z+58))
    return bore.union(lug)

def head_port_points(intake,x):
    # Common datum for the fluid graph and the CAD sections. Deep sections
    # retain the existing valve-seat and injector clearances.
    z=intake_port_z() if intake else exhaust_port_z()
    floor=HEAD_Z+(TM['intake_floor_z_offset'] if intake else 10)
    end=-TM['intake_seat_end_y'] if intake else -TM['exhaust_port_inner_y']
    return [(x,67,z),(x,64,z),(x,43,floor),(x,end,floor)]

def head_passage(intake,x):
    points=head_port_points(intake,x)
    r=TM['intake_internal_radius'] if intake else TM['exhaust_port_radius']
    wires=[mouth_wire(intake,x,y) for _,y,_ in points[:2]]
    for point in points[2:]:
        wp=cq.Workplane('XZ',origin=point)
        wires.append((wp.ellipse(.9*r,r/.9) if intake else wp.circle(r)).val())
    return passage(wires)

def exhaust_head_ports():
    return [head_passage(False,x) for x in exhaust_port_xs()]

def intake_head_ports():
    return [head_passage(True,x) for x in intake_port_xs()]

def exhaust_manifold_turbine_housing():
    return _rear_side(_legacy_exhaust_manifold_turbine_housing())

def exhaust_manifold_gasket():
    return _rear_side(_legacy_exhaust_manifold_gasket())

def mixer_partition():
    # Keep the head-side branches with the intake casting.
    return box(60,90,90,(TM['egr_x']-10,141,intake_plenum_center()[2]))

@cached_shape
def intake_manifold():
    return _rear_side(_legacy_intake_manifold()).cut(mixer_partition())

def intake_manifold_gasket():
    return _rear_side(_legacy_intake_manifold_gasket())

def intake_flap_housing():
    return _rear_side(_legacy_intake_flap_housing()).union(charge_socket('flap'))

def intake_flap_disc():
    return _rear_side(_legacy_intake_flap_disc())

@cached_shape
def egr_valve_and_pipe():
    mixer=_rear_side(_legacy_intake_manifold()).intersect(mixer_partition())
    q=_rear_side(_legacy_egr_valve_and_pipe()).union(mixer)
    x=TM['egr_x']
    _,cy,z=intake_plenum_center()
    # Cast foot and machined register facing the V338 gearcase.
    q=q.union(box(32,12,28,(x,151,z)).edges('|Y').fillet(5))
    q=q.union(cyl(16,8,(x,154,z),'y')).cut(cyl(4,9,(x,155,z),'y'))
    q=q.cut(cyl(2.4,39,(x,140,z),'y'))
    # Matching V157 ears with blind tapped holes outside the seal land.
    face=TM['intake_flap_x']+TM['intake_flap_length']/2
    for a in (45,135,225,315):
        dy,dz=mul_direction(TM['intake_flap_radius'],a)
        center=(face+5,-cy+dy,z+dz)
        lug=cyl(6,10,center,'x').edges('>X').fillet(1)
        q=q.union(lug).cut(cyl(2.6,10,(face+4,-cy+dy,z+dz),'x'))
        # Captive screws share the mixer mesh. Seat against the V157 flange.
        axis=(-cy+dy,z+dz)
        screw=cyl(2.3,16,(face+1.5,*axis),'x')
        head=cyl(2.9,3,(face-7.5,*axis),'x').edges('<X').fillet(.4)
        socket=cq.Workplane('YZ',origin=(face-10,*axis)).polygon(6,3).extrude(2.5)
        q=q.union(screw).union(head).cut(socket)
    return q

def accessory_fixed_shapes():
    return {'accessory_mount_bracket':accessory_mount_bracket(),
            'alternator_housing':alternator_housing(),
            'ac_compressor_housing':ac_compressor_housing(),
            'accessory_tensioner_arm':accessory_tensioner_arm(),
            'accessory_belt':accessory_belt(),'battery':battery(),'washer_tank':washer_tank(),'washer_cap':washer_cap(),**air_filter_shapes(),**tandem_fuel_shapes(),**cover_shapes()}

def accessory_unit_moving_shapes():
    return {'alternator_rotor':alternator_rotor(),
            'alternator_pulley':alternator_pulley(),
            'ac_compressor_pulley':ac_compressor_pulley(),
            'accessory_tensioner_roller':accessory_tensioner_roller(),
            'accessory_tensioner_inner_sleeve':roller_inner_sleeve(AM['tensioner_bore_radius'],AM['tensioner_width'],2.5),'tandem_pump_drive':tandem_pump_drive()}

def accessory_motion():
    ax,ay,az=AM['alternator_center']
    _,cy,cz=AM['ac_center']
    x=AM['damper_x']
    # Estimated pitch line at groove root + half groove depth.
    d=AM['damper_groove_depth']/2
    ra=(AM['damper_outer_radius']-d)/(AM['alternator_pulley_radius']-d)
    rc=(AM['damper_outer_radius']-d)/(AM['ac_pulley_radius']-d)
    roller_ratio=-(AM['damper_outer_radius']-d)/accessory_belt_layout().segments[6].radius
    return {'tandem_pump_drive':(tandem_drive_origin(),-.5),
            'accessory_tensioner_roller':((x,*AM['tensioner_yz']),roller_ratio),
            'accessory_tensioner_inner_sleeve':((x,*AM['tensioner_yz']),0),
            'alternator_rotor':((ax,ay,az),-ra),
            'alternator_pulley':((x,ay,az),-ra),
            'ac_compressor_pulley':((x,cy,cz),-rc)}

def accessory_poses(deg):
    for k in accessory_shapes():
        yield k,k,(AM['damper_x'],0,0),deg%360
    for k,(loc,ratio) in accessory_motion().items():
        yield k,k,loc,(-ratio*deg)%360

def mesh(q):
    v,f=q.val().tessellate(.35,.15)
    return {'vertices':[[round(c,5) for c in a.toTuple()] for a in v], 'faces':[list(t) for t in f]}

DETAIL_MODULES=(accessory_details, cooling_details, exhaust_details,
                heater_details, pd_details, vehicle_details)


def detail_poses():
    """Single placement source for fixed service parts in CAD, audit and viewer."""
    for module in DETAIL_MODULES:
        yield from module.poses(sys.modules[__name__],0)


@lru_cache(maxsize=1)
def detail_shapes():
    parts={}
    for module in DETAIL_MODULES:
        additions=module.shapes(sys.modules[__name__])
        if parts.keys() & additions.keys():
            raise ValueError(f'Duplicate template in {module.__name__}')
        parts.update(additions)
    placements=list(detail_poses())
    if set(parts)!={k for k,_,_ in placements} or len({n for _,n,_ in placements})!=len(placements):
        raise ValueError('Incomplete or duplicate catalog placement')
    return parts


def build():
    (ROOT/'exports').mkdir(exist_ok=True)
    shapes={'block':block(),'crankshaft':crank(),'piston':piston(),'piston_34':piston(True),'rod':rod(),'pin':piston_pin(),'main_cap':main_cap(),'main_shell_upper':main_shell(True),'main_shell_lower':main_shell(False),'rod_cap':rod_cap(),'rod_shell_upper':rod_shell(True),'rod_shell_lower':rod_shell(False)}
    colors={'block':'#393e43','crankshaft':'#748da5','piston':'#d5d9de','rod':'#a28b68','pin':'#75818d','main_cap':'#59616b','main_shell_upper':'#c2a773','main_shell_lower':'#c2a773','rod_cap':'#a28b68','rod_shell_upper':'#c2a773','rod_shell_lower':'#c2a773'}
    shapes.update(main_bolt_neg=cap_bolt('main',-1),main_bolt_pos=cap_bolt('main',1),
                  rod_bolt_neg=cap_bolt('rod',-1),rod_bolt_pos=cap_bolt('rod',1))
    colors.update(main_bolt_neg='#87929e',main_bolt_pos='#87929e',
                  rod_bolt_neg='#87929e',rod_bolt_pos='#87929e')
    shapes.update(pin_clip_neg=pin_clip(-1),pin_clip_pos=pin_clip(1),rod_bush=rod_bush())
    colors.update(pin_clip_neg='#536578',pin_clip_pos='#536578',rod_bush='#be9053')
    shapes.update(head_bolt=head_bolt(),head_bolt_washer=head_bolt_washer())
    shapes.update(block_fittings())
    shapes.update(flywheel_shapes())
    gearbox=gearbox_shapes()
    gearbox.update(vehicle_shapes())
    gearbox.update(drivetrain.shapes(sys.modules[__name__]))
    colors.update(drivetrain.COLORS)
    shapes.update(gearbox)
    colors.update(dpf_core='#b6a388',front_double_clamp='#968d7c',pressure_stay='#96989a',
                  lead_g448='#57463b',lead_g495='#53585a',lead_g39='#302f2d',
                  pan_bell_screw='#a8abb0',cooler_plug_seal='#353330',cap_stem_seal='#282220')
    colors.update(front_carrier='#979d9f',
                  frame_insert='#343a40',
                  roll_bar='#404951',
                  frame_console_left='#9da3a7',
                  roll_bush_left='#282e34',
                  roll_clamp_left='#747981',
                  frame_console_right='#9da3a7',
                  roll_bush_right='#282e34',
                  roll_clamp_right='#747981',
                  dpf_body='#978977',
                  exhaust_front='#82786a',
                  pipe_seat_rear='#818e92',
                  pipe_screw_rear='#c5ac72',
                  pipe_seat_centre='#818e92',
                  pipe_screw_centre='#c5ac72',
                  pipe_seat_front='#818e92',
                  pipe_screw_front='#c5ac72')
    colors.update(q02_intermediate_plate='#7d878d',q02_flywheel_shield='#a4a8a7',
                  q02_bell='#a5a49f',q02_bleeder='#2d3135',q02_case='#939493',q02_cover='#a2a3a0',
                  q02_cap='#313437',q02_flange='#81807b',q02_selector='#76716a',
                  q02_mount='#9d9c98',q02_angle='#979b98',q02_right='#76736c',
                  q02_prop='#706d67',q02_support='#656964')
    colors.update(thrust_front_upper='#c5a476',
                  thrust_front_lower='#c5a476',
                  thrust_rear_upper='#c5a476',
                  thrust_rear_lower='#c5a476',
                  flywheel_primary='#7d858b',
                  starter_ring='#54585f',
                  flywheel_secondary='#b1b6ba',
                  flywheel_bolt='#525c66',
                  oil_gallery_plug='#ae996e',
                  gearbox_dowel='#b5bec4',
                  piston_jet='#c5a162',
                  jet_pressure_valve='#879197',
                  coolant_plug='#b99f6c')
    colors.update(piston_34='#d5d9de',jet_ball='#ced9e0',jet_spring='#596774',magnetic_track='#242427')
    shapes.update(crank_encoder=crank_encoder(),magnetic_track=magnetic_track())
    colors.update(front_crank_seal='#38332f',
                  rear_crank_seal='#433931',
                  front_sealing_flange='#939da7',
                  rear_sealing_flange='#737d86',
                  crank_encoder='#505863',
                  core_plug='#b1a78c',
                  head_dowel='#adbbc4',
                  engine_speed_sender='#303740')
    shapes.update(head_gasket=head_gasket(),cylinder_head=cylinder_head())
    colors.update(head_bolt='#647384',head_bolt_washer='#aeb6c0')
    colors.update(head_gasket='#262c33',cylinder_head='#939ba3')
    shapes.update(head_hardware())
    colors.update(cam_cap='#9da4ad',cam_cap_bolt='#606976',cam_shell_upper='#c4ac86',
                  cam_shell_lower='#c4ac86',cam_seal='#242932',glow_plug='#ac9267',
                  valve_guide='#aa9162',stem_seal='#305043',seat_intake='#686f74',
                  seat_exhaust='#686f74',exhaust_valve='#b2a695')
    shapes.update(top_shapes())
    shapes.update(timing_shapes())
    shapes.update(guard_shapes())
    shapes.update(timing_service_shapes())
    colors.update(cam_driver='#797f82',
                  cam_screw='#b8b9b8',
                  crank_center='#929493',
                  timing_upper='#212429',
                  timing_middle='#272a2d',
                  timing_lower='#232529',
                  timing_back='#393d3f',
                  guard_clip='#999999',
                  guard_screw='#919598',
                  pump_rotor='#756d5e',
                  water_bearing='#8c9093',
                  water_seal='#242220',
                  pump_o_ring='#363334',
                  water_bolt='#989fa2',
                  cam_center='#b6b9bd',
                  hall_rotor='#8c8c88',
                  guard_grommet='#222528',
                  support_bolt='#717779',
                  timing_support='#a0a2a2')
    shapes.update(lubrication_shapes())
    shapes.update(oil_hardware())
    colors.update(drain_washer='#bf804d', pump_relief='#9d8458', pickup_seal='#372b23',
                  pump_screw='#767875',pan_screw='#696a67',windage_tray='#8b9090',
                  plate_cooler='#b6b8b6',cooler_seal='#34302d',cap_seal='#282220',
                  holder_seal='#413127',oil_dipstick='#ff9209',dip_guide='#383b40',
                  dip_seal='#282422',pressure_switch='#454c50',level_sender='#a2a39d',
                  sender_seal='#8d5033',pump_dowel='#9da09e',tension_spring='#706c64',
                  dip_funnel='#35383d',upper_clip='#75777a',lower_clip='#75777a',
                  filter_check='#9c8251',switch_seal='#b2744d',cooler_plug='#686969',
                  holder_screw='#676b6c',sender_screw='#9b9a95',pump_sprocket_bolt='#72767a')

    shapes.update(exhaust_shapes())
    shapes.update(turbo_fixed_shapes())
    shapes.update(intake_shapes())
    charge=charge_shapes()
    duplicate=shapes.keys() & charge.keys()
    if duplicate:
        raise ValueError(f'Duplicate charge-air mesh keys: {sorted(duplicate)}')
    shapes.update(charge)
    shapes.update(turbo_service_shapes())
    aux=auxiliary_shapes()
    shapes.update(aux)
    cooling=cooling_shapes()
    shapes.update(cooling)
    colors.update(coolant_flange='#34383a',flange_seal='#25262a',g62='#384039',g62_clip='#252829',
                  g62_seal='#2f3031',thermostat='#b6a381',thermostat_housing='#35383b',
                  thermostat_seal='#232527',radiator='#697278',expansion_tank='#d4d3c4',
                  tank_cap='#255198',radiator_upper='#292c30',radiator_lower='#292c30',
                  coolant_bypass='#4b5155',tank_return='#303335',tank_vent='#303335',v157_motor='#21252a')
    colors.update(vac_reservoir='#292b2e',vac_pump='#343437',vac_supply='#343437',
                  vac_vnt='#333538',vac_bypass='#38393a',vac_vent='#303337',vac_booster='#313337')
    colors.update(vac_bracket='#919494',vac_check='#d7cfb6',vac_servo_check='#777673',
                  vac_n75='#55585c',vac_n345='#464950',water_feed='#838587',water_return='#838587')
    shapes.update(accessory_shapes())
    shapes.update(accessory_fixed_shapes())
    shapes.update(accessory_unit_moving_shapes())
    colors.update(cover_gasket='#181d21',filler_seal='#181d21',cover_screw='#6c737b',
                  mixing_tube='#bb9659',rail_seal='#282e31',oil_separator='#23292f',vent_regulator='#242b31')
    colors.update(valve_cover='#30373e',oil_filler_cap='#34383c',crankcase_breather_hose='#40464c')
    colors.update(tandem_pump_housing='#9ca5ad',tandem_pump_drive='#8498a9',fuel_filter_housing='#8d969e',fuel_filter_lid='#78838b',fuel_filter_element='#c6a65e',fuel_filter_core='#697781',fuel_supply_line='#b6b3a6',fuel_return_line='#aaa99f')
    colors.update(washer_tank='#dbd9c6',washer_cap='#2564b0',battery='#c3c6c5',air_filter_box='#353d45',air_filter_lid='#424b54',air_filter_element='#c9ad74',air_filter_to_turbo_duct='#39434b')
    colors.update(timing_idler_bolt='#687581',timing_tensioner_stud='#9f8f74',timing_pump_body='#84919b')
    colors.update(timing_tensioner_inner_sleeve='#c4cbd1',timing_idler_inner_sleeve='#c4cbd1',accessory_tensioner_inner_sleeve='#c4cbd1')
    colors.update(accessory_tensioner_arm='#87939b',accessory_tensioner_roller='#9aa5ae',accessory_belt='#303438')
    colors.update(accessory_mount_bracket='#87939b',alternator_housing='#a3adb5',alternator_rotor='#a78b61',alternator_pulley='#77848d',ac_compressor_housing='#a3adb5',ac_compressor_pulley='#77848d')
    colors.update(accessory_crank_damper_hub='#89939b',accessory_crank_damper_ring='#68747f',accessory_crank_damper_elastomer='#303438')
    colors.update(turbo_linkage='#998975',turbo_shield_upper='#bcb6a9',
                  turbo_shield_lower='#aaa593',turbo_shield_support='#858077')
    colors.update(turbo_oil_feed_line='#938875',turbo_oil_return_line='#938875',turbo_support='#747f88')
    colors.update(cooler_hose='#26292d',flap_hose='#26292d',boost_sender='#202327',
                  boost_seal='#87513d',cooler_face_seal='#87513d',flap_seal='#87513d',
                  compressor_ferrule='#c5af86',compressor_hose='#af492b',inlet_hose='#292d30',
                  hot_front_band='#b7bab8',hot_rear_lock='#c2c7cb',hot_rear_seal='#65764a',
                  compressor_band='#b7bab8',inlet_lock='#c2c7cb',inlet_end_seal='#87513d',
                  cooler_lock='#c2c7cb',flap_lock='#c2c7cb',
                  cooler_end_seal='#87513d',flap_end_seal='#87513d',
                  cooler_band='#b7bab8',flap_band='#b7bab8')
    colors.update(intercooler_core='#99a4aa',intercooler_inlet_tank='#343b40',intercooler_outlet_tank='#343b40',charge_pipe_hot='#404448',charge_pipe_cold='#454c50')
    colors.update(intake_manifold='#9b9c98',intake_manifold_gasket='#454d54',intake_mount_bolt_0='#87929e',intake_mount_bolt_1='#87929e',intake_mount_bolt_2='#87929e',intake_flap_housing='#87939b',intake_flap_disc='#c1ae83',egr_valve_and_pipe='#a18c79',egr_poppet='#c5a56e',egr_cooler='#8e9ca5',egr_coolant_feed='#526b80',egr_coolant_return='#626a75',egr_feed_pipe='#a39789',egr_return_pipe='#a39789',egr_collector_gasket='#c4b9a3',egr_cooler_inlet_gasket='#c4b9a3',egr_cooler_outlet_gasket='#c4b9a3',egr_bypass_flap='#b3a17c',egr_bypass_lever='#9c927d',egr_bypass_actuator_housing='#78858d',egr_bypass_diaphragm='#41494e',egr_bypass_actuator_rod='#b4b8bc',egr_bypass_lever_pin='#b4b8bc',egr_bypass_link='#858f96',egr_motor_housing='#677780',egr_gear_case='#39434d',egr_position_sensor='#25333b',egr_gear_0='#aaa89e',egr_gear_1='#bd975d',egr_gear_2='#abaeaf',egr_gear_3='#b39865')
    shapes['turbo_rotor']=turbo_rotor()
    colors.update(turbo_center_housing='#78838c',turbo_compressor_housing='#999a95',turbo_rotor='#c6b18c',turbo_vnt_ring='#ad9370',turbo_vacuum_actuator='#737d85')
    colors.update(exhaust_manifold_turbine_housing='#64534a',exhaust_manifold_gasket='#b4a99c')
    colors.update(oil_filter_adapter='#aaa9a3',oil_filter='#c6a65e',oil_filter_cap='#24272b')
    shapes.update(pump_shapes())
    colors.update(oil_pump_housing='#73818e',oil_pump_cover='#8594a0',oil_pump_drive_gear='#c2a773',oil_pump_driven_gear='#c2a773',oil_drive_crank_sprocket='#9fa9b2',oil_drive_pump_sprocket='#9fa9b2',oil_drive_chain='#545d66',oil_drive_chain_tensioner='#b19c75')
    colors.update(oil_sump='#999b97',oil_sump_gasket='#373a40',oil_drain_plug='#a4a9af',oil_pickup_tube='#b0a17e',oil_pickup_strainer='#a5b2bb')
    colors.update(timing_crank_sprocket='#a2a9ae',timing_cam_sprocket='#a2a9ae',
                  timing_tensioner='#929da8',timing_idler='#929da8',
                  timing_water_pump='#8298aa',timing_belt='#30363b')
    colors.update(camshaft='#778797',valve='#c8cdd2',tappet='#909ba6',valve_spring='#59636d',valve_spring_inner='#788491',valve_spring_seat='#a1acb7',valve_spring_retainer='#9ca7b2',valve_keeper_pos='#b9a78e',valve_keeper_neg='#b9a78e',injector='#343b43',injector_plunger='#aab2ba',rocker='#a28b68',rocker_axis='#778797',rocker_roller='#b6bec7')
    for i in range(3):
        shapes[f'piston_ring_{i+1}']=piston_ring(i)
        colors[f'piston_ring_{i+1}']='#343b43'
    details=detail_shapes()
    if shapes.keys() & details.keys():
        raise ValueError('Catalog additions would overwrite a base template')
    shapes.update(details)
    # DETAIL_COLORS
    colors.update(
        ac_barrel='#353b43',
        ac_control='#b59761',
        ac_discharge='#242a30',
        ac_suction='#242a30',
        alt_bearing_front='#a2acaf',
        alt_bearing_rear='#a2acaf',
        alt_regulator='#353b43',
        alt_stator='#353b43',
        atf_exchanger='#a2acaf',
        aux_heater='#ccc9ae',
        aux_return='#242a30',
        aux_supply='#242a30',
        belt_spring='#353b43',
        bracket_screw_lower='#a2acaf',
        bracket_screw_upper='#a2acaf',
        brake_servo='#353b43',
        brake_switch='#353b43',
        bulkhead_plugs='#353b43',
        cabin_core='#a2acaf',
        cam_pickup='#353b43',
        clutch_sender='#353b43',
        coolant_return_tee='#242a30',
        coolant_tee='#353b43',
        diesel_cooler='#899297',
        dp_sender_g450='#353b43',
        dpf_high_line='#242a30',
        dpf_low_line='#242a30',
        ecu='#899297',
        egt_g235='#b59761',
        egt_g448='#b59761',
        egt_g495='#b59761',
        exhaust_nut='#a2acaf',
        exhaust_stud='#a2acaf',
        fan_driver='#899297',
        fan_main='#353b43',
        fan_right='#353b43',
        fan_shroud='#353b43',
        fuel_relay='#353b43',
        fuse_box='#353b43',
        g81='#353b43',
        g83='#353b43',
        glow_controller='#353b43',
        glow_loom='#242a30',
        heater_back='#242a30',
        heater_collar='#899297',
        heater_supply='#242a30',
        heater_takeoff='#899297',
        intake_brace='#a2acaf',
        intake_flap_ring='#a2acaf',
        intake_saddle='#a2acaf',
        lambda_g39='#b59761',
        lift_eye_gearbox='#a2acaf',
        lift_eye_timing='#a2acaf',
        loom='#242a30',
        maf='#353b43',
        mount_gearbox='#353b43',
        mount_timing='#353b43',
        oil_coolant_feed='#242a30',
        oil_coolant_return='#242a30',
        pd_circlip='#a2acaf',
        pd_clamp='#a2acaf',
        pd_clamp_bolt='#a2acaf',
        pd_harness='#242a30',
        pd_heat_seal='#b59761',
        pd_lower_ring='#242a30',
        pd_middle_ring='#242a30',
        pd_needle='#8a959e',
        pd_nozzle='#b59761',
        pd_pedestal='#a2acaf',
        pd_rail_plug='#353b43',
        pd_return_spring='#242a30',
        pd_shaft_bolt='#a2acaf',
        pd_solenoid='#353b43',
        pd_upper_ring='#242a30',
        pedal_sender='#353b43',
        pipe_clip='#a2acaf',
        pipe_clip_bolt='#a2acaf',
        probe_heater_z19='#353b43',
        radiator_o_ring='#242a30',
        relay_15='#d58435',
        relay_30='#353b43',
        snorkel='#353b43',
        starter_motor='#353b43',
        tandem_check='#a2acaf',
        tandem_fuel_stage='#a2acaf',
        tandem_gasket='#a2acaf',
        tandem_lower='#a2acaf',
        tandem_lower_right='#a2acaf',
        tandem_upper_inner='#a2acaf',
        tandem_upper_outer='#a2acaf',
        tandem_vacuum_stage='#a2acaf',
        tank_feed='#242a30',
        tank_lift='#ccc9ae',
        tank_return_fuel='#242a30',
        turbo_drain_seal='#242a30',
        turbo_drain_union='#a2acaf',
        turbo_end_seal='#242a30',
        turbo_feed_washer='#b59761',
        turbo_journal='#b59761',
        turbo_outlet_clamp='#a2acaf',
        turbo_outlet_seal='#242a30',
        upper_pipe='#a2acaf',
        upper_pipe_seal='#242a30',
        warning_lamp='#d58435',
    )
    for k,q in shapes.items():
        assert q.val().isValid(),k
        cq.exporters.export(q,str(ROOT/'exports'/f'{k}.step'))
    ass=cq.Assembly(name='BMM_MVP'); scene=trimesh.Scene(); data={}
    for k,q in shapes.items(): data[k]=mesh(q)
    # G266 stays one service part. Partition its socket and probe at
    # the flange shoulders on the original indexed mesh for GLB and WebGL.
    _,sy,sz=LM['sender_xyz']
    sender_plastic=[i for i,(_,y,z) in enumerate(data['level_sender']['vertices'])
                    if y>sy+28.01 or (y>=sy+15.99 and z<sz-5.01) or z>sz+.01]
    instances={}
    def add(k,name,loc=(0,0,0),angle=0,shape=None):
        if name in instances: raise ValueError(name)
        instances[name]=(k,loc,angle)
        color=colors[k]; rgb=[int(color[j:j+2],16) for j in (1,3,5)]
        ass.add(shapes[k] if shape is None else shape,name=name,loc=cq.Location(cq.Vector(*loc),cq.Vector(1,0,0),angle),color=cq.Color(*(c/255 for c in rgb)))
        payload=data[k] if shape is None else mesh(shape)
        m=trimesh.Trimesh(vertices=payload['vertices'],faces=payload['faces'],process=False)
        if k=='level_sender':
            tint=np.tile(np.array(rgb+[255],dtype=np.uint8),(len(m.vertices),1))
            tint[sender_plastic]=[37,42,47,255]
            m.visual.vertex_colors=tint
        else:
            m.visual.face_colors=rgb+[255]
        tf=trimesh.transformations.rotation_matrix(math.radians(angle),[1,0,0]); tf[:3,3]=loc
        scene.add_geometry(m,node_name=name,geom_name=name,transform=tf)
    add('block','block'); add('crankshaft','crankshaft')
    for k,name,loc in head_hardware_poses(): add(k,name,loc)
    for k,name,loc in oil_hardware_poses(): add(k,name,loc)
    for k in gearbox: add(k,k)
    add('crank_encoder','crank_encoder')
    add('magnetic_track','magnetic_track')
    for key,name,angle in flywheel_poses(0):
        add(key,name,angle=angle)
    for key,name,loc in block_fitting_poses():
        add(key,name,loc)
    for i,loc in head_fastener_positions():
        for k in ('head_bolt','head_bolt_washer'):
            add(k,f'{k}_{i}',loc)
    add('head_gasket','head_gasket'); add('cylinder_head','cylinder_head')
    for i,x in enumerate(MAIN_XS):
        for k in ('main_cap','main_shell_upper','main_shell_lower','main_bolt_neg','main_bolt_pos'):
            add(k,f'{k}_{i+1}',(x,0,0))
    for i,x in enumerate(XS):
        y,z,pin,angle=pose(0,i)
        for k in ('rod_cap','rod_shell_upper','rod_shell_lower','rod_bush','rod_bolt_neg','rod_bolt_pos'):
            add(k,f'{k}_{i+1}',(x,y,z),angle)
        add('rod',f'rod_{i+1}',(x,y,z),angle); add('piston' if i<2 else 'piston_34',f'piston_{i+1}',(x,0,pin)); add('pin',f'pin_{i+1}',(x,0,pin))
        for k in ('pin_clip_neg','pin_clip_pos'):
            add(k,f'{k}_{i+1}',(x,0,pin))
        for j in range(3):
            k=f'piston_ring_{j+1}'
            add(k,f'{k}_cyl_{i+1}',(x,0,pin))
    for k,name,loc,angle in top_poses(0):
        add(k,name,loc,angle,top_shape_at(shapes,k,name,0) if k in ('valve_spring','valve_spring_inner') else None)
    for k,name,loc in guard_poses():
        add(k,name,loc)
    for k,name,loc,angle in timing_service_poses(0):
        add(k,name,loc,angle)
    for k,name,loc,angle in timing_poses(0):
        add(k,name,loc,angle)
    for k in lubrication_shapes():
        add(k,k)
    for k,name,loc,angle in pump_poses(0):
        add(k,name,loc,angle)
    for k in exhaust_shapes(): add(k,k)
    for k in turbo_fixed_shapes(): add(k,k)
    for k in intake_shapes(): add(k,k)
    for k in charge: add(k,k)
    for k in turbo_service_shapes(): add(k,k)
    for k in aux: add(k,k)
    for k in cooling: add(k,k)
    add('turbo_rotor','turbo_rotor',*turbo_pose())
    for k in accessory_fixed_shapes(): add(k,k)
    for k,name,loc,angle in accessory_poses(0): add(k,name,loc,angle)
    for k,name,loc in detail_poses():
        if k not in vehicle_details.OPTIONS:
            add(k,name,loc)
    # Export the shared CAD assembly to GLB first, then STEP.
    scene.apply_transform(trimesh.transformations.rotation_matrix(-math.pi/2,[1,0,0])); scene.apply_scale(.001)
    (ROOT/'exports/bmm.glb').write_bytes(scene.export(file_type='glb'))
    ass.export(str(ROOT/'exports/bmm.step'))
    (ROOT/'viewer/geometry.json').write_text(json.dumps({'spec':S,'detail_poses':list(detail_poses()),
        'sender_plastic':sender_plastic,
        'drivetrain':drivetrain.payload(sys.modules[__name__]),
        'context_keys':[*vehicle_details.CONTEXT,'cabin_core',*drivetrain.awd.COLORS,
                        *drivetrain.clutch_control.COLORS,
                        *drivetrain.road_wheel.COLORS, *drivetrain.suspension.COLORS],
        'fuel_extensions':fuel_extensions(),
        'optional_keys':vehicle_details.OPTIONS,'instances':instances,'guard_poses':list(guard_poses()),'service_motion':list(timing_service_motion()),'oil_hardware':list(oil_hardware_poses()),'valve_stations':[valve_stations(x) for x in XS],'head_hardware':list(head_hardware_poses()),'block_fittings':list(block_fitting_poses()),'flywheel_poses':list(flywheel_poses(0)),'meshes':data,'colors':colors,'timing_positions':{name:loc for k,name,loc,angle in timing_poses(0)},'timing_motion':wheel_kinematics(timing_layout()[0],TD),'timing_path':viewer_path_payload(timing_layout()[0],TD),'pump_poses':{name:[loc,angle] for k,name,loc,angle in pump_poses(0)},'oil_flow':oil_flow_graph(),'fuel_paths':[fuel_line_samples(f) for f in (True,False)],'turbo_origin':turbine_center(),'gas_flow':gas_flow_graph()},separators=(',',':')))
    # Use the same standalone page builder as Pages, including catalog and runtime.
    import runpy
    runpy.run_path(str(ROOT/'scripts/render_viewer.py'),run_name='__main__')
    print('Exported',len(scene.geometry),'components')
if __name__=='__main__': build()
