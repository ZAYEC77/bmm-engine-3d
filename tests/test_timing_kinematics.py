import math
import pytest
from models.build import TD, timing_layout
from models.timing_drive import Arc, belt_travel, tooth_samples, wheel_kinematics

def test_pitch_phase_and_speed():
    path,_=timing_layout()
    motion=wheel_kinematics(path,TD)
    assert motion['timing_crank_sprocket'][1]==pytest.approx(-1)
    assert motion['timing_cam_sprocket'][1]==pytest.approx(-.5)
    assert motion['timing_water_pump'][1]==pytest.approx(-1)
    assert motion['timing_idler'][1]>0
    assert motion['timing_tensioner'][1]>0
    distance=0
    for segment in path.segments:
        if isinstance(segment,Arc):
            j=(0,4,1,2,3)[list(path.segments).index(segment)//2]
            if j<3:
                name=('timing_crank_sprocket','timing_water_pump','timing_cam_sprocket')[j]
                phase,ratio=motion[name]
                for deg in range(0,721,15):
                    travel=belt_travel(TD,deg)
                    # At a belt tooth center on the arc, the relative
                    # sprocket angle must land at a groove modulo pitch.
                    position=math.ceil((distance-travel)/TD['pitch'])*TD['pitch']+travel
                    assert position<=distance+segment.length
                    angle=segment.start_angle+(position-distance)/segment.radius
                    local=(angle-math.radians(phase+ratio*deg))*segment.radius/TD['pitch']
                    assert math.cos(2*math.pi*local)==pytest.approx(-1,abs=1e-8)
        distance+=segment.length

def test_periodic_material_motion():
    path,_=timing_layout()
    count=TD['belt_teeth']
    assert count==120
    assert belt_travel(TD,720)==pytest.approx(-44*TD['pitch'])
    initial=tooth_samples(path,TD,0)
    final=tooth_samples(path,TD,720)
    assert len(initial)==count
    for j,(point,tangent,normal) in enumerate(final):
        assert point==pytest.approx(initial[(j-44)%count][0],abs=1e-7)
        assert tangent==pytest.approx(initial[(j-44)%count][1],abs=1e-7)
        assert normal==pytest.approx(initial[(j-44)%count][2],abs=1e-7)
