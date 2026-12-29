"""Installed BMM / 02Q / 0BR assembly and signed straight-line kinematics.

All CAD templates are in the installed frame, in mm. A motion maps each
name to its own axis, pivot and signed turns per crank turn. The first
gear, coupled demonstration is shared by STEP, GLB and the sampled audit.
"""
from functools import lru_cache

if __package__:
    from . import awd, clutch, clutch_control, front_drive, road_wheel, suspension, transaxle
else:
    import awd, clutch, clutch_control, front_drive, road_wheel, suspension, transaxle

DEFAULT = '1'
MODULES = (clutch, clutch_control, transaxle, front_drive, awd, road_wheel, suspension)
COLORS = {k: v for module in MODULES for k, v in module.COLORS.items()}
OUTPUTS = ('q02_right', 'q02_flange', 'q02_prop')
Y_AXIS = awd.Y_AXIS | {'q02_prop', 'gear_bevel_pinion'}


def sleeve_shifts(gear):
    if gear == 'N':
        return {}
    key, dx = transaxle.SHIFTS[gear]
    return {key: dx}


@lru_cache(maxsize=1)
def shapes(m):
    parts = {}
    for module in MODULES:
        more = module.shapes(m)
        if more.keys() != module.COLORS.keys() or parts.keys() & more.keys():
            raise ValueError(f'Incorrect drivetrain inventory in {module.__name__}')
        parts.update(more)
    for key, shift in sleeve_shifts(DEFAULT).items():
        parts[key] = parts[key].translate((shift, 0, 0))
    return parts


def axes(m):
    return {
        **dict.fromkeys((*clutch.CRANK_KEYS, *clutch.INPUT_KEYS), (0, 0, 0)),
        **transaxle.axes(m), **front_drive.axes(m), **awd.axes(m),
        **road_wheel.axes(m), **suspension.axes(m),
        'q02_right': (0, *m.Q_AXLE), 'q02_flange': (0, *m.Q_AXLE),
        'q02_prop': (m.Q_PROP_X, 0, m.Q_AXLE[1]),
    }


def rates(m, gear=DEFAULT, engaged=True, coupled=True):
    """Ideal stand operation. No coast, road back-drive, tyre or plate slip."""
    input_rate = 1 if engaged else 0
    wheel = 0 if gear == 'N' else input_rate / (transaxle.RATIOS[gear]*transaxle.FINAL[gear])
    prop = wheel*transaxle.BEVEL
    return {
        **dict.fromkeys(clutch.CRANK_KEYS, 1),
        **dict.fromkeys(clutch.INPUT_KEYS, input_rate),
        **transaxle.speeds(input_rate, wheel),
        **dict.fromkeys(front_drive.axes(m), wheel),
        **awd.speeds(wheel if coupled else 0, prop),
        **{k: (0 if not coupled and k in module.REAR_KEYS else wheel)
           for module in (road_wheel, suspension) for k in module.axes(m)},
        'q02_right': wheel, 'q02_flange': wheel, 'q02_prop': prop,
    }


@lru_cache(maxsize=1)
def motion(m):
    centres = axes(m)
    speed = rates(m)
    if centres.keys() != speed.keys() or not centres.keys() <= COLORS.keys() | set(OUTPUTS):
        raise ValueError('Inconsistent drivetrain axes and motion')
    moving = {k: (centre, 'y' if k in Y_AXIS else 'x', speed[k]) for k, centre in centres.items()}
    # Inclined steel members spin around their installed line in the CAD audit.
    # The interactive viewer recomputes this line from the steered hub.
    for corner in ('fl','fr'):
        rig = suspension._corner(m,corner)
        a,b = rig['span']
        sign = rig['sign']
        origin = (a,*m.Q_AXLE)
        end = (b,m.Q_AXLE[0],m.Q_AXLE[1]-m.HUB_DROP)
        rate = speed[rig['shaft'].replace('halfshaft','inner_cv')]
        for key in rig['barKeys']:
            moving[key] = (origin,end,sign*rate)
    return moving


def positions(m, deg):
    for key, (centre, axis, rate) in motion(m).items():
        yield key, (centre, axis), (deg*rate) % 360


def rotate(q, pivot, angle):
    centre, axis = pivot
    x, y, z = centre
    end = axis if isinstance(axis,tuple) else ((x, y+1, z) if axis == 'y' else (x+1, y, z))
    return q.rotate(centre, end, angle) if angle else q


def payload(m):
    gears = ('N', *transaxle.RATIOS)
    # The UI integrates phase from increments. This preserves wheel phase
    # across a gear change and through the engine's 720-degree wrap.
    return dict(keys=list(COLORS), initial=DEFAULT, axes={k: row[:2] for k, row in motion(m).items() if isinstance(row[1],str)},
                rates={g: rates(m, g) for g in gears}, open_rates=rates(m, engaged=False),
                rear=[*awd.PINION_KEYS, *awd.AXLE_KEYS,
                      *sorted(road_wheel.REAR_KEYS), *sorted(suspension.REAR_KEYS)],
                chassis=suspension.payload(m),
                shifts={g: sleeve_shifts(g) for g in gears},
                release=clutch.RELEASE_SHIFT, radii=clutch.DIAPHRAGM_RADII,
                pedal=clutch_control.PIVOT, slider=clutch_control.SLIDER,
                pedal_angle=clutch_control.RELEASE, rod=clutch_control.linkage(clutch_control.RELEASE))
