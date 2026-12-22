"""Run python -m scripts.bmm_datums. Photo observations never drive CAD solids."""
import json
from math import atan2, degrees, dist, pi
from pathlib import Path

from models.datums import EngineFrame, project

ROOT = Path(__file__).resolve().parents[1] / 'specs'


def compare(spec, photos):
    frame = EngineFrame.from_spec(spec)
    result = {'cad_mm': vars(frame)}
    for view in ('timing', 'gearbox'):
        a, b = photos[view]['crank'], photos[view]['cam']
        # A ray towards the cam. Sign of screen-right reverses at opposite ends.
        right = project(view, (0, 1, 0))[0]
        result[view] = dict(span_px=dist(a, b),
                            apparent_deg=degrees(atan2(right*(b[0]-a[0]), a[1]-b[1])))
    drive = spec['timing_drive_model']
    pitch_diameter = drive['cam_teeth'] * drive['pitch'] / pi
    t = photos['timing']
    width, delta = t['cam_tooth_envelope_width'], t['width_sensitivity_px']
    result['timing']['span_proxy_mm'] = [
        result['timing']['span_px'] * pitch_diameter / w
        for w in (width+delta, width, width-delta)]
    result['timing']['damper_proxy_mm'] = (result['timing']['span_px']
        * t['damper_scenario_mm'] / t['damper_width_px'])
    front = photos['radiator']['glow_plug_seats']
    result['front_spacing_px'] = dist(front[0], front[-1]) / 3
    rear = photos['manifolds']
    a, b = rear['deck_line']

    def local(point):
        u, v = (point[i]-a[i] for i in range(2))
        dx, dy = b[0]-a[0], b[1]-a[1]
        return ((u*dx+v*dy)/dist(a,b), (u*dy-v*dx)/dist(a,b))

    pairs = [(local(lo), local(hi)) for lo, hi in rear['pairs_left_to_right']]
    mids = [(lo[0]+hi[0])/2 for lo, hi in pairs]
    step = (mids[-1]-mids[0])/3
    result['rear_spacing_px'] = step
    result['rear_upper_minus_lower_in_steps'] = {
        cylinder: [(lo[0]-hi[0])/step, (hi[1]-lo[1])/step]
        for cylinder, (lo, hi) in zip((4, 3, 2, 1), pairs)}
    return result


if __name__ == '__main__':
    print(json.dumps(compare(*(json.loads((ROOT / name).read_text())
                               for name in ['bmm.json', 'bmm-photo-landmarks.json'])), indent=2))
