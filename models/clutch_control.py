"""Estimated LHD 02Q pedal and feed pipe between the G476 and bleed datums."""
import math
from functools import lru_cache

import cadquery as cq

LABELS = {
    'clutch_pedal': 'Педаль зчеплення з накладкою',
    'clutch_bracket': 'Кронштейн осі педалі зчеплення',
    'clutch_pushrod': 'Штовхач головного циліндра',
    'clutch_master': 'Головний циліндр зчеплення',
    'clutch_line': 'Трубка зчеплення зі шлангом і наконечниками',
}
COLORS = dict(clutch_pedal='#39414a', clutch_bracket='#9ca7af', clutch_pushrod='#b6bec9',
              clutch_master='#535e69', clutch_line='#434d54')
PIVOT = (525, 569, 365)
PIN = (525, PIVOT[1], 308)
SLIDER = (525, 510, PIN[2])
RELEASE = -15  # degrees around +X
PATH = [(551, 450, 308), (577, 450, 308), (577, 273, 308), (577, 273, 126),
        (493, 273, 126), (493, -44, 147), (425, -44, 147), (425, -166, 146), (343, -166, 146), (312, -166, 122),
        (305, -166, 122)]


def linkage(angle):
    """Pivot, X rotation and translation for the pushrod's fixed-length link."""
    r = PIVOT[2]-PIN[2]
    length = PIN[1]-SLIDER[1]
    dy = r*math.sin(math.radians(angle))
    dz = r*(1-math.cos(math.radians(angle)))
    tilt = math.asin(dz/length)
    return math.degrees(tilt), dy + length*(1-math.cos(tilt))


@lru_cache(maxsize=1)
def shapes(m):
    master = m.cyl(14.8, 82, (525, 481, 308), 'y')
    master = master.union(m.cyl(21, 8, (525,464,308),'y'))
    master = master.union(m.cyl(21, 6, (525,519,308),'y'))
    master = master.union(m.q_axial(535, 551, 8, 450, 308))
    master = master.union(m.cyl(7, 24, (525,451,330)))
    master = master.cut(m.cyl(8, 56, (525,496,308), 'y'))
    arm = m.q_web(519,531,PIVOT[1:],(569,265),22)
    arm = arm.union(m.q_web(519,531,(569,274),(622,148),21))
    pedal = arm.union(m.cyl(16, 40, PIVOT, 'x'))
    # Fork on the pushrod straddles the web. The cross pin follows the pedal.
    pedal = pedal.union(m.cyl(5, 27, PIN, 'x'))
    pad = m.box(64, 16, 48, (525,627,148)).edges('|Y').fillet(5)
    for z in range(132, 169, 7):
        pad = pad.union(m.box(55, 3, 3, (525,636,z)))
    pedal = pedal.union(pad)
    bracket = m.cyl(9, 60, PIVOT, 'x')
    for x in (500,550):
        ear = m.box(10,74,36,(x,542,365)).edges('|X and >Y').fillet(8)
        bracket = bracket.union(ear)
    bracket = bracket.union(m.box(58, 8, 36, (525,509,365)))
    pedal = pedal.cut(m.cyl(9, 44, PIVOT, 'x'))
    rod = m.cyl(5,52,(525,518,308),'y').union(m.box(24,9,15,(525,544,308)))
    for x in (515.5,534.5):
        rod = rod.union(m.box(5,35,15,(x,559,308)).edges('|X and >Y').fillet(6))
    rod = rod.cut(m.cyl(5.1, 26, PIN, 'x'))
    line = m.service_sweep(PATH, 4, 13)
    for x,y,z,length in ((557,450,308,12), (307.5,-166,122,5)):
        line = line.union(m.cyl(7,length,(x,y,z),'x'))
    return dict(clutch_pedal=pedal, clutch_bracket=bracket, clutch_pushrod=rod,
                clutch_master=master, clutch_line=line)
