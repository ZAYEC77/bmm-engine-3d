"""Right-handed local engine reference. All lengths in mm, independent of vehicle tilt."""
from dataclasses import dataclass


@dataclass(frozen=True)
class EngineFrame:
    crank_radius: float
    cylinder_x: tuple
    deck_z: float
    head_z: float
    cam_z: float

    @classmethod
    def from_spec(cls, spec):
        n = spec['cylinders']
        if n != 4:
            raise ValueError('BMM requires four inline cylinders')
        radius = spec['stroke'] / 2
        xs = tuple((i - (n - 1) / 2) * spec['pitch'] for i in range(n))
        # Existing estimated TDC stack, not a measured deck height.
        deck = radius + spec['rod_length'] + spec['compression_height'] + spec['deck_clearance']
        head = deck + spec['head_model']['gasket_thickness']
        return cls(radius, xs, deck, head, head + spec['head_model']['cam_axis_height'])


def project(view, xyz):
    """Horizontal right, vertical up, before camera roll. Views named by camera side."""
    x, y, z = xyz
    return {'radiator': (x, z), 'manifolds': (-x, z),
            'timing': (-y, z), 'gearbox': (y, z), 'top': (x, y)}[view]
