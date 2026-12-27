"""Octavia II front wheel drives. Installed axes in the BMM frame, mm.

The two different shaft lengths follow from the flange planes, track and
assumed wheel offset. Outer joints sit below the differential at nominal
ride height. Joint races, bearing internals and splines are simplified.
"""
import math
from functools import lru_cache

import cadquery as cq

if __package__:
    from . import awd
else:
    import awd

SIDES = (('right', -1, 'Прав'), ('left', 1, 'Лів'))
CV_LENGTH = 40
BOOT_END = 123
# GSP table, H measures the wheel-side pin including its plain lead.
PIN_LENGTH = 40.5
HUB_DEPTH = PIN_LENGTH + awd.TIP_RECESS
PITCH = 45
FLANGE_RADIUS = 53.5
# Station from the cup face, boot radius and band width. The same gaiter
# faces the opposite way at the outboard joint.
BANDS = (('wide', 47, 36, 3), ('narrow', 117, 20, 4))
LABELS = {}
COLORS = {}
for side, _, adj in SIDES:
    for suffix, name, color in (
        ('inner_cv', 'ий передній внутрішній ШРУС', '#88939b'),
        ('inner_star', 'а обойма з кульками внутрішнього ШРУСа', '#bcc6cf'),
        ('outer_star', 'а обойма з кульками зовнішнього ШРУСа', '#bcc6cf'),
        ('inner_boot', 'ий передній пильник внутрішнього ШРУСа', '#31373e'),
        ('halfshaft', 'а передня піввісь', '#43494d'),
        ('outer_boot', 'ий передній пильник зовнішнього ШРУСа', '#31373e'),
        ('outer_cv', 'ий передній зовнішній ШРУС із хвостовиком', '#83919d'),
        ('wheel_hub', 'а маточина переднього колеса', '#b0bac1'),
        ('hub_bolt', 'ий центральний болт передньої маточини', '#6a737d'),
    ):
        LABELS[side+'_'+suffix] = adj + name
        COLORS[side+'_'+suffix] = color
    for joint, where in (('inner', 'внутрішнього'), ('outer', 'зовнішнього')):
        for size, *_ in BANDS:
            key = f'{side}_{joint}_band_{size}'
            width = 'Великий' if size == 'wide' else 'Малий'
            LABELS[key] = f'{width} хомут пильника {adj.lower()}ого переднього {where} ШРУСа'
            COLORS[key] = '#aaacae'
    for i in range(6):
        key = f'{side}_cv_bolt_{i+1}'
        LABELS[key] = f'Болт {adj.lower()}ого переднього внутрішнього ШРУСа №{i+1}'
        COLORS[key] = '#a7b1b7'


def hub_face(m, sign):
    return m.FRAME_X + sign * (awd.FRONT_TRACK/2 + awd.WHEEL_OFFSET)


def inner_face(m, sign):
    return m.Q_RIGHT_FACE if sign < 0 else m.Q_JOINT + m.Q_FLANGE_LENGTH


def axes(m):
    # Only cups, wheel hardware and the large bands turn on the X axes.
    # Shaft, small bands and stars rotate together about the inclined axis.
    y, z = m.Q_AXLE
    result = {}
    for side,sign,_ in SIDES:
        for k in LABELS:
            if not k.startswith(side+'_') or k.endswith(('halfshaft','_boot','_star','_narrow')):
                continue
            result[k] = (0,y,z-(m.HUB_DROP if 'outer' in k or 'hub' in k else 0))
    return result


def turn(points):
    return cq.Workplane('XY').polyline(points).close().revolve(360, (0, 0), (1, 0))


SEAT = 12  # estimated depth of the shaft end inside the race, mm


@lru_cache(maxsize=2)
def _race(radius):
    """Section visible at the mouth, local +X points towards the gaiter.

    Six-ball teaching approximation integrated into the service joint.
    The lands join the cup at the back. Ball motion is not resolved.
    """
    star = turn([(-18,0),(-18,20),(-11,20),(-8,21),(3,21),(6,19),
                 (6,radius+.8),(5,radius+.2),(-SEAT,radius+.2),(-SEAT,0)])
    cage = turn([(-18,23),(-18,27),(-9,28),(1,27),(2,26),(2,23)])
    for i in range(6):
        axis = (1,0,0)
        window = cq.Workplane('XZ',origin=(-2.5,32,0)).circle(7.3).extrude(12)
        cage = cage.cut(window.rotate((0,0,0),axis,i*60))
        ball = cq.Workplane('XY').sphere(6.8).translate((-2.5,25.5,0))
        star = star.union(ball.rotate((0,0,0),axis,i*60))
    return star, cage


def joint(body, face, radius, outward=False):
    """Recess the existing cup and seat the inner race and windowed cage."""
    def place(q):
        return (q.mirror('YZ') if outward else q).translate((face,0,0))
    pocket = turn([(-17,0),(-17,31.5),(-1,31.5),(0,32),(1,32),(1,0)])
    result = body.cut(place(pocket))
    # Longitudinal raceways visible between the cage and cup rim.
    groove = cq.Workplane("YZ",origin=(-14,25.5,0)).circle(7.35).extrude(16)
    for angle in range(0,360,60):
        result = result.cut(place(groove.rotate((0,0,0),(1,0,0),angle)))
    for part in _race(radius):
        result = result.union(place(part))
    return result


PIVOT = 38.  # estimated centre station from flange (mm)


@lru_cache(maxsize=2)
def cartridge(count):
    """One service insert including the six balls and a windowed cage."""
    star=turn([(-9,0),(-9,24),(-7,24),(-7,21),(4,21),(8,19),
               (8,15.8),(7,15.2),(-6,15.2),(-6,0)])
    cage=turn([(-9,23),(-9,25),(-6,27),(2,27),(4,26),(4,23)])
    for i in range(6):
        def rotate(q):
            return q.rotate((0,0,0),(1,0,0),60*i)
        cage=cage.cut(rotate(cq.Workplane('XZ',origin=(0,33,0)).circle(7.35).extrude(13)))
        star=star.union(rotate(cq.Workplane('XY').sphere(6.8).translate((0,25.5,0))))
    notch=(cq.Workplane('YZ',origin=(-5.75,0,0))
           .polyline([(15,-.92),(16.5,-.55),(16.5,.55),(15,.92)]).close().extrude(15))
    teeth=[notch.rotate((0,0,0),(1,0,0),360*i/count).val() for i in range(count)]
    return star.union(cage).cut(cq.Compound.makeCompound(teeth))


def socket(body,outer=False):
    # The VL tracks allow axial plunge. The wheel bell retains a back wall.
    floor=-30 if outer else 1
    end=0 if outer else CV_LENGTH
    bore=turn([(floor,0),(floor,33),(end-2,33),(end+1,34),(end+1,0)])
    if outer:
        bore=bore.mirror('YZ').translate((-CV_LENGTH,0,0))
    return body.cut(bore)


def boot(pitch, sliding=False):
    """Parallel circular collars with a progressive lateral offset in the folds."""
    def loft(rows):
        def ring(x,r):
            wire=cq.Workplane('YZ',origin=(x,0,0)).circle(r).val()
            return wire.rotate((PIVOT,0,0),(PIVOT,1,0),pitch*max(0,min(1,(x-49)/57)))
        return cq.Workplane(obj=cq.Solid.makeLoft([ring(x,r) for x,r in rows],ruled=True))
    # Leave room for outward plunge at intermediate steering angles.
    throat = 33.8 if sliding else 32
    lip = turn([(40,33),(40,35),(44,35),(45,36),(49,36),(49,throat),(44,34)])
    folds = [(49,36)]
    for i in range(5):
        x,r = 50+12*i,43-4*i
        if sliding and i<2:
            r += 2
        folds += [(x,r-9),(x+5,r),(x+7,r)]
    # Keep the clamping land concentric with its rotating strap.
    folds += [(110,19)]
    outer = loft(folds)
    inner = loft([(48,throat),(49,throat),(62,30 if sliding else 28),(86,19),(110,17.1),(111,17.1)])
    neck = turn([(110,19),(113,19),(114,20),(120,20),(121,19),(123,19),
                 (123,17.1),(117,15),(110,17.1)]).rotate((PIVOT,0,0),(PIVOT,1,0),pitch)
    return lip.union(outer.cut(inner)).union(neck)


def cup(m):
    q = turn([(0, 0), (0, FLANGE_RADIUS), (7, FLANGE_RADIUS),
              (9, 52), (36, 52), (CV_LENGTH, 50), (CV_LENGTH, 0)])
    for i in range(6):
        a = math.radians(60*i)
        q = q.cut(m.q_axial(-1, CV_LENGTH+1, 4.4, PITCH*math.cos(a), PITCH*math.sin(a)))
    return q


def hub(m):
    # Local origin on the wheel mounting face. Ø57.1 pilot and five
    # bolt seats on Ø112 are reference geometry, not service tolerances.
    q = turn([(-HUB_DEPTH, 17.1), (-HUB_DEPTH, 30), (-34, 35), (-19, 35),
              (-13, 43), (-13, 67), (-12, 68), (-1, 68), (0, 67),
              (0, 28.55), (11, 28.55), (12, 27.55), (12, 23), (0, 23), (0, 17.1)])
    for i in range(5):
        a = math.radians(72*i)
        q = q.cut(m.q_axial(-15, 2, 7, 56*math.cos(a), 56*math.sin(a)))
    return q


def bolt(m, centre):
    if centre:
        q = m.q_axial(-27, 0, 7.8).union(m.q_axial(0, 3, 20))
        return q.union(cq.Workplane('YZ', origin=(3,0,0)).polygon(12, 27).extrude(13)
                       .edges('>X').chamfer(1))
    q = m.q_axial(-9, CV_LENGTH, 4).union(m.q_axial(CV_LENGTH, CV_LENGTH+2, 7.5))
    q = q.union(m.q_axial(CV_LENGTH+2, CV_LENGTH+9, 6.5).edges('>X').fillet(.7))
    return q.cut(cq.Workplane('YZ', origin=(CV_LENGTH+5,0,0)).polygon(6, 7).extrude(6))


@lru_cache(maxsize=1)
def shapes(m):
    y, z = m.Q_AXLE
    cv, wheel = cup(m), hub(m)
    cv = socket(cv)
    fastener = m.cv_screw().mirror('YZ').translate((CV_LENGTH, 0, 0))
    centre = bolt(m, True)
    bands = {name: m.cv_band(r, w).translate((station, 0, 0))
             for name, station, r, w in BANDS}
    stub = turn([(-CV_LENGTH, 0), (-CV_LENGTH, 43), (-36, 46), (-17, 46),
                 (-7, 39), (-3, 29.75), (0, 29.75), (0, 17), (PIN_LENGTH-1, 17),
                 (PIN_LENGTH, 16),
                 (PIN_LENGTH, 8), (7, 8), (7, 0)])
    # Keep the 36 external lands on both wheel journals. Leave the first
    # two millimetres uncut at the shoulder, with a cylindrical hub bore.
    notch = (cq.Workplane('YZ', origin=(2, 0, 0))
             .polyline([(15.5, -.45), (15.5, .45), (18, 1.2), (18, -1.2)])
             .close().extrude(PIN_LENGTH))
    tools = [notch.rotate((0,0,0), (1,0,0), 360*i/m.CV_TEETH).val()
             for i in range(m.CV_TEETH)]
    stub = stub.cut(cq.Compound.makeCompound(tools))
    stub = socket(stub,True)
    parts = {}
    for side, sign, _ in SIDES:
        face = inner_face(m, sign)
        end = hub_face(m, sign)
        length = abs(end-face)-HUB_DEPTH
        run=length-2*PIVOT
        pitch=math.degrees(math.atan2(m.HUB_DROP,run))
        span=math.hypot(run,m.HUB_DROP)
        def tilt(q):
            return q.rotate((PIVOT,0,0),(PIVOT,1,0),pitch)
        # Both journals and the middle of the bar have ONE common axis.
        rod=tilt(m.q_axial(PIVOT-6,PIVOT+span+6,15))
        gaiter=boot(pitch)
        phase = 30 if sign < 0 else 0
        local = dict(inner_star=tilt(cartridge(28).translate((PIVOT,0,0))),
                     outer_star=tilt(cartridge(30).mirror('YZ').translate((PIVOT+span,0,0))),
                     inner_cv=cv.rotate((0,0,0), (1,0,0), phase), inner_boot=boot(pitch,True),
                     halfshaft=rod, outer_boot=gaiter.mirror('XY').mirror('YZ').translate((length,0,-m.HUB_DROP)),
                     outer_cv=stub.translate((length,0,-m.HUB_DROP)),
                     wheel_hub=wheel.translate((length+HUB_DEPTH,0,-m.HUB_DROP)),
                     hub_bolt=centre.translate((length+HUB_DEPTH,0,-m.HUB_DROP)))
        # Place the crimp ears between adjacent bolt heads.
        for size, band in bands.items():
            clamp = band.rotate((0,0,0), (1,0,0), phase)
            if size=='narrow': clamp=tilt(clamp)
            local[f'inner_band_{size}'] = clamp
            local[f'outer_band_{size}'] = (clamp.mirror('XY') if size=='narrow' else clamp).mirror('YZ').translate((length, 0, -m.HUB_DROP))
        for i in range(6):
            angle = math.radians(phase + i*60)
            local[f'cv_bolt_{i+1}'] = fastener.translate((0, PITCH*math.cos(angle), PITCH*math.sin(angle)))
        for key, q in local.items():
            parts[side+'_'+key] = (q if sign > 0 else q.mirror('YZ')).translate((face,y,z))
    return parts
