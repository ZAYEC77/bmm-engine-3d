"""Octavia II 4x4 suspension, wheel bearings and brake envelopes (mm).

One half axle is built about the vehicle centre plane, +X outboard,
+Y rearwards, Z=0 at the wheel centre. Mirror installed shapes, never
the rotation convention. Reference choices and estimates in docs/chassis.md.
"""
from functools import lru_cache
import math
import sys

import numpy as np

import cadquery as cq

if __package__:
    from . import awd, front_drive, road_wheel, front_suspension, rear_suspension, rear_stabilizer, steering
else:
    import awd, front_drive, road_wheel, front_suspension, rear_suspension, rear_stabilizer, steering

# Local anchors for the nominal pose. The rear spring sits on the lower
# arm, independently of the damper. Strut lengths are along the local axis.
FRONT_BASE = (626, 18, 42)
FRONT_AXIS = (-80, 90, 420)
FRONT_LENGTH = 417
SPRING_START = 252
TRAVEL = 25
# Nominal inserted length and blind bore depth, estimated in mm.
ROD_INSERT = 42
BORE_DEPTH = 84
COMMON = {
    'carrier': ('Корпус маточини', '#838e96'),
    'bearing': ('Зовнішнє кільце підшипника', '#646e78'),
    'damper': ('Амортизатор', '#384350'),
    'rod': ('Шток амортизатора', '#d4dce0'),
    'mount': ('Верхня опора амортизатора', '#505960'),
    'spring': ('Гвинтова пружина', '#485464'),
    'lower': ('Нижній поперечний важіль', '#65717a'),
    'disc': ('Гальмівний диск', '#b0b6bc'),
    'caliper': ('Гальмівний супорт зі скобою', '#7e898e'),
}
FRONT = {**front_suspension.EXTRA, 'ball': ('Кульова опора', '#737b80'),
         'link': ('Стійка стабілізатора', '#9aa5ac')}
REAR = {**rear_stabilizer.EXTRA, **rear_suspension.EXTRA, 'upper': ('Верхній поперечний важіль', '#4b555d'),
        'toe': ('Тяга сходження', '#626b73'),
        'trailing': ('Поздовжній важіль', '#4d5962'),
        'seat': ('Верхня опора пружини', '#383f48')}
LABELS = {'susp_rear_bar': 'Задній стабілізатор поперечної стійкості', 'susp_rear_frame': 'Задній підрамник 4×4'}
COLORS = {'susp_rear_bar': '#393f45', 'susp_rear_frame': '#444f5c'}
for _corner, (_, _label) in road_wheel.CORNERS.items():
    for _suffix, (_part, _color) in {**COMMON, **(FRONT if _corner[0]=='f' else REAR)}.items():
        _key = f'susp_{_corner}_{_suffix}'
        LABELS[_key] = f'{_part} · {_label.lower()} колесо'
        COLORS[_key] = _color
LABELS.update(steering.LABELS)
COLORS.update(steering.COLORS)
REAR_KEYS = {f'susp_r{side}_disc' for side in 'lr'}


def axes(m):
    return {f'susp_{corner}_disc': (0, *road_wheel.centre(m, corner)[1:])
            for corner in road_wheel.CORNERS}


def _bar(a, b, radius):
    u, v = cq.Vector(tuple(a)), cq.Vector(tuple(b))
    return cq.Workplane(obj=cq.Solid.makeCylinder(radius, (v-u).Length, u, v-u))


def _pad(m, p, dims, fillet=5, axis='Z'):
    return m.box(*dims, p).edges('|'+axis).fillet(fillet)


def _bush(m, p, radius, length, axis='y', bore=7):
    return m.cyl(radius, length, p, axis).cut(m.cyl(bore, length+2, p, axis))


def _coil(length, radius, wire):
    # A circular section normal to the helix avoids the creases of a
    # segmented polyline. The wire ends bear against the two spring seats.
    pitch = (length - 2*wire)/6
    path = cq.Wire.makeHelix(pitch, 6*pitch, radius, center=(0, 0, wire))
    plane = cq.Plane((radius, 0, wire), (1, 0, 0), (0, 2*math.pi*radius, pitch))
    return cq.Workplane(plane).circle(wire).sweep(path, isFrenet=True)


def _incline(q):
    normal = cq.Vector(FRONT_AXIS)
    axis = cq.Vector(0, 0, 1)
    return q.rotate((0, 0, 0), axis.cross(normal).toTuple(),
                    math.degrees(axis.getAngle(normal))).translate(FRONT_BASE)


def _brake(m, front, x):
    # The original wheel seat already includes the central disc clamping
    # thickness. Model the hat outwards from the OD of this combined flange.
    r,t,h = (144,25,50) if front else (128,12,48)
    out = -h+t
    profile = [(-11,68), (-11,73), (-h+4,79), (-h,87), (-h,r-1), (-h+1,r)]
    if front:
        profile += [(-h+8,r), (-h+8,91), (out-8,91), (out-8,r)]
    profile += [(out-1,r),(out,r-1),(out,89),(out+3,85),(-3,79),(0,74),(0,68)]
    rotor = front_drive.turn(profile).translate((x,0,0))
    # C-section floating caliper. The pad clearances remain open through
    # one full revolution. The stationary bridge connects to the upright.
    pad = [(x-74,92),(x-h-2,92),(x-h-2,r+3),(x+out+2,r+3),
           (x+out+2,98),(x-10,98),(x-10,r+11),
           (x-18,r+18),(x-60,r+18),(x-74,r+10)]
    shell = (cq.Workplane('XY').polyline(pad).close().revolve(50,(0,0),(1,0))
             .rotate((0,0,0),(1,0,0),-25))
    shell = m.q_join([shell, m.cyl(27 if front else 21,24,(x-71,r-26,0),'x'),
                      _pad(m,(x-70,81,0),(18,40,40),7,'X'),
                      *[m.cyl(10,28,(x-69,r-28,d*44),'x') for d in (-1,1)]])
    return dict(disc=rotor,caliper=shell)


def _knuckle(m, x):
    bearing = _bush(m,(x-32,0,0),50,14,'x',35)
    # Shared outer race. The steering knuckle wraps the CV shoulder.
    carrier = _bush(m,(x-51,0,0),66,52,'x',50)
    carrier = carrier.union(_pad(m,(x-67,49,0),(24,24,36),5,'X'))
    # Caliper seat is tangent to the flat at y=61, outside the bearing.
    carrier = carrier.cut(m.box(38,20,48,(x-68,71,0)))
    return dict(bearing=bearing, carrier=carrier)


@lru_cache(maxsize=1)
def shapes(m):
    s = sys.modules[__name__]
    parts = {**steering.parts(m,s),'susp_rear_frame': rear_suspension.frame(m,s)}
    for axle, track, build in (('f',awd.FRONT_TRACK,front_suspension.shapes),
                               ('r',awd.REAR_TRACK,rear_suspension.corner)):
        _,y,z = road_wheel.centre(m,axle+'l')
        corner = build(m,s,track/2+awd.WHEEL_OFFSET)
        if axle=='r':
            parts['susp_rear_bar'],extra = rear_stabilizer.shapes(m,s)
            corner.update(extra)
            corner['trailing'] = corner['trailing'].union(rear_stabilizer.stud(m))
        for suffix,q in corner.items():
            for side,part in (('l',q),('r',q.mirror('YZ'))):
                parts[f'susp_{axle}{side}_{suffix}'] = part.translate((m.FRAME_X,y,z))
    if parts.keys() != COLORS.keys():
        raise ValueError('Suspension catalog mismatch: '+str(parts.keys() ^ COLORS.keys()))
    return parts


def _corner(m, corner):
    sign = road_wheel.CORNERS[corner][0]
    side = 'left' if sign==1 else 'right'
    x,y,z = road_wheel.centre(m,corner)
    # A group shares the *suspension* motion. Rotating parts also have
    # their own shaft phase applied in the nominal installed frame.
    keys = ['susp_'+corner+'_'+k for k in ('carrier','bearing','caliper','disc')]
    keys.extend(k for k in road_wheel.COLORS if k.startswith('wheel_'+corner+'_'))
    if corner[0]=='f':
        keys.extend(k for k in front_drive.COLORS if k.startswith(side+'_')
                    and ('outer' in k or 'hub' in k) and not k.endswith(('_boot','_narrow','_star')))
        shaft = side+'_halfshaft'
        inner = front_drive.inner_face(m,sign)+sign*front_drive.PIVOT
        outer = x-sign*(front_drive.HUB_DEPTH+front_drive.PIVOT)
    else:
        keys.extend('awd_'+k+'_'+side for k in ('outer','boot_out','hub','hub_bolt'))
        shaft = 'awd_shaft_'+side
        inner = x-sign*(awd.TIP_RECESS+awd.SHAFT_LENGTH[side]-45-89)
        outer = x-sign*(awd.TIP_RECESS+awd.PIN_LENGTH+61+89)
    rig = dict(face=(x,y,z),sign=sign,rigid=keys,shaft=shaft,span=(inner,outer))
    if corner.startswith('f'):
        rig['flex'] = [side+'_'+j+'_boot' for j in ('inner','outer')]
        rig['barKeys'] = [shaft]+[side+'_'+j+t for j in ('inner','outer')
                                  for t in ('_star','_band_narrow')]
    return rig


def local_pose(axle,lift):
    s = sys.modules[__name__]
    if axle=='f':
        return front_suspension.pose(s,lift)
    poses = rear_suspension.pose(s,lift)
    poses.update(rear_stabilizer.pose(poses['upright']))
    return poses


def _tracks(m,corner,rows,rig):
    """Convert local solved transforms to installed coordinates only once."""
    base = np.diag([float(rig['sign']),1.,1.,1.])
    base[:3,3] = m.FRAME_X,*rig['face'][1:]
    inverse = np.linalg.inv(base)
    tracks = []
    for part in rows[0]:
        if part=='upright':
            keys = rig['rigid']
        elif part in ('roll_bar','susp_rear_bar','susp_f_slide'):
            if corner[1]=='r' and part!='roll_bar':
                continue
            keys = [part if corner!='fr' else 'roll_twist']
        else:
            keys = ['susp_'+corner+'_'+part]
        matrices = base @ np.array([row[part] for row in rows]) @ inverse
        if np.allclose(matrices[TRAVEL],np.eye(4),atol=1e-8):
            matrices[TRAVEL] = np.eye(4)
        tracks.append(dict(keys=keys,part=part,
                           frames=matrices[:,:3,:].reshape(len(rows),12).round(12).tolist()))
        if part=='roll_bar':
            tracks[-1]['axis']=[m.BAR_Y,m.BAR_Z]
    return tracks


@lru_cache(maxsize=1)
def payload(m):
    """Same one-mm knots for the offline clearance scan and the web rig."""
    corners = {}
    for axle in 'fr':
        rows = [local_pose(axle,i) for i in range(-TRAVEL,TRAVEL+1)]
        for side in 'lr':
            corner = axle+side
            rig = _corner(m,corner)
            rig['tracks'] = _tracks(m,corner,rows,rig)
            if axle=='f':
                for track in rig['tracks']:
                    track['steer']=[]
                for shift in np.linspace(-steering.LIMIT,steering.LIMIT,2*steering.STEPS+1):
                    solved=[front_suspension.pose(sys.modules[__name__],i,shift*rig['sign'])
                            for i in range(-TRAVEL,TRAVEL+1)]
                    for track,alt in zip(rig['tracks'],_tracks(m,corner,solved,rig)):
                        track['steer'].append(alt['frames'])
            corners[corner] = rig
    return dict(corners=corners, centerX=m.FRAME_X, drop=m.HUB_DROP, limit=TRAVEL, steeringLimit=steering.LIMIT, radius=road_wheel.RADIUS,
                sidewall=road_wheel.WIDTH/2-awd.WHEEL_OFFSET+1)


def sample(track,lift,rack=0):
    """Quadratic interpolation of adjacent poses including exact end stops."""
    centre = min(TRAVEL-1,max(1-TRAVEL,math.floor(lift+.5)))
    t = lift-centre
    i = centre+TRAVEL
    if rack and 'steer' in track:
        q=steering.STEPS*(1+rack/steering.LIMIT)
        j=min(2*steering.STEPS-1,max(1,math.floor(q+.5)))
        u=q-j
        l,n,r=np.array([row[i-1:i+2] for row in track['steer'][j-1:j+2]])
        a,b,c=n+.5*u*(r-l+u*(l-2*n+r))
    else:
        a,b,c = np.array(track['frames'][i-1:i+2])
    result = np.eye(4)
    result[:3] = (b+.5*t*(c-a+t*(a-2*b+c))).reshape(3,4)
    if 'axis' in track:
        # Keep interpolated roll angles on the circular journal.
        y,z=track['axis']
        angle=math.atan2(result[2,1],result[1,1])
        c,s=math.cos(angle),math.sin(angle)
        result[1:3,1:]=[[c,-s,y*(1-c)+z*s],[s,c,z*(1-c)-y*s]]
    return result


def shaft_pose(m, corner, mat):
    """Fixed centre distance. Only the inboard race slides on the flange axis."""
    a,b = corner['span']
    _,y,z = corner['face']
    tip = np.array([b,y,z])
    moved = mat[:3,:3] @ tip + mat[:3,3]
    axis = np.array([b-a,0.,-m.HUB_DROP])
    target = axis + moved - tip
    target[0] = np.sign(b-a)*np.sqrt(axis@axis-target[1:]@target[1:])
    rotation = front_suspension._align(axis,target)
    pose = np.eye(4)
    pose[:3,:3] = rotation
    pose[:3,3] = moved-rotation@tip
    return pose
