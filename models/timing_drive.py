"""Analytic signed-tangent pitch-line solver in the YZ plane.

Dev.1a: pure geometry, no CadQuery dependency. Positive signed radii
place toothed wheels to the left of the oriented path, negative radii
place backside rollers to the right. All lengths are millimetres.
"""
from dataclasses import dataclass
import math

TAU=2*math.pi

def add(a,b):
    return (a[0]+b[0],a[1]+b[1])

def mul(a,k):
    return (a[0]*k,a[1]*k)

def unit(a):
    return (math.cos(a),math.sin(a))

@dataclass(frozen=True)
class Line:
    start: tuple
    end: tuple
    angle: float
    @property
    def length(self):
        return math.dist(self.start,self.end)
    def sample(self,s):
        t=unit(self.angle)
        return add(self.start,mul(t,s)),t,(-t[1],t[0])

@dataclass(frozen=True)
class Arc:
    center: tuple
    radius: float
    start_angle: float
    sweep: float
    @property
    def length(self):
        return abs(self.radius*self.sweep)
    def sample(self,s):
        sign=math.copysign(1,self.sweep)
        a=self.start_angle+sign*s/abs(self.radius)
        t=unit(a+sign*math.pi/2)
        return add(self.center,mul(unit(a),abs(self.radius))),t,(-t[1],t[0])

@dataclass(frozen=True)
class Path:
    segments: tuple
    @property
    def length(self):
        return sum(s.length for s in self.segments)
    def sample_at_s(self,s):
        s%=self.length
        for segment in self.segments:
            if s<segment.length:
                return segment.sample(s)
            s-=segment.length
        return self.segments[0].sample(0)

def solve_path(centers,radii):
    """Return alternating arcs and outgoing tangent lines, in wheel order."""
    if len(centers)!=len(radii) or len(radii)<3 or any(r==0 for r in radii):
        raise ValueError('invalid wheel layout')
    n=len(radii)
    for i in range(n):
        for j in range(i):
            if math.dist(centers[i],centers[j])<=abs(radii[i])+abs(radii[j]):
                raise ValueError('overlapping pitch circles')
    lines=[]
    for i in range(n):
        j=(i+1)%n
        delta=add(centers[j],mul(centers[i],-1))
        d=math.hypot(*delta)
        a=math.atan2(delta[1],delta[0])-math.asin((radii[j]-radii[i])/d)
        normal=unit(a+math.pi/2)
        lines.append(Line(add(centers[i],mul(normal,-radii[i])),
                          add(centers[j],mul(normal,-radii[j])),a))
    segments=[]
    for i,r in enumerate(radii):
        incoming=lines[i-1]
        outgoing=lines[i]
        sign=math.copysign(1,r)
        sweep=sign*((sign*(outgoing.angle-incoming.angle))%TAU)
        if not math.radians(1)<abs(sweep)<math.radians(240):
            raise ValueError('invalid wrap')
        a=incoming.angle-sign*math.pi/2
        segments.extend((Arc(centers[i],r,a,sweep),outgoing))
    return Path(tuple(segments))

# Keep stable mounting indices for the castings. The contact order runs
# crank, backside tensioner, pump, cam and backside guide.
CONTACT_ORDER = (0,4,1,2,3)

def layout(spec,cam_z):
    """Solve the specified pitch intervals by lateral tensioner adjustment.

    Backing neutral line is provisionally halfway through its thickness.
    Smooth roller pitch radius = contact radius + half backing thickness.
    The selected route is a schematic estimate, not measured BMM packaging.
    """
    v=spec
    r=v['crank_teeth']*v['pitch']/TAU
    radii=(r,v['pump_teeth']*v['pitch']/TAU,v['cam_teeth']*v['pitch']/TAU,
           -(v['idler_radius']+v['backing_thickness']/2),
           -(v['tensioner_radius']+v['backing_thickness']/2))
    y,z=v['tensioner_yz']
    target=v['belt_teeth']*v['pitch']
    def at(offset):
        centers=((0,0),tuple(v['pump_yz']),(0,cam_z),tuple(v['idler_yz']),(y+offset,z))
        return solve_path([centers[i] for i in CONTACT_ORDER],
                          [radii[i] for i in CONTACT_ORDER]),centers
    # Find a continuous feasible bracket; invalid seed layouts are not accepted.
    bracket=None
    previous=None
    for i in range(61):
        x=-v['tensioner_travel']+2*v['tensioner_travel']*i/60
        try:
            path,_=at(x)
        except ValueError:
            previous=None
            continue
        error=path.length-target
        if abs(error)<1e-9:
            return at(x)
        if previous is not None and previous[1]*error<0:
            bracket=(previous[0],x,previous[1])
            break
        previous=(x,error)
    if bracket is None:
        raise ValueError('no feasible integer-pitch belt length in tensioner travel')
    lo,hi,elo=bracket
    for _ in range(50):
        mid=(lo+hi)/2
        path,centers=at(mid)
        error=path.length-target
        if abs(error)<1e-9:
            return path,centers
        if elo*error<0:
            hi=mid
        else:
            lo,elo=mid,error
    raise ValueError('belt length solver did not converge')


def wheel_kinematics(path,spec):
    """Return initial angles (degrees) and signed wheel/crank ratios.

    Belt tooth zero is at s=0. A sprocket groove (half a tooth period
    after a crown in the local profile) aligns with that periodic tooth
    lattice on its contact arc. Angles are about the common +X axis.
    """
    result={}
    length=0.0
    names=('timing_crank_sprocket','timing_water_pump','timing_cam_sprocket',
           'timing_idler','timing_tensioner')
    counts=(spec['crank_teeth'],spec['pump_teeth'],spec['cam_teeth'],None,None)
    r_crank=spec['crank_teeth']*spec['pitch']/TAU
    for i,segment in enumerate(path.segments):
        if isinstance(segment,Arc):
            j=CONTACT_ORDER[i//2]
            count=counts[j]
            if count is not None:
                period=TAU/count
                phase=(segment.start_angle-length/segment.radius-period/2)%period
                ratio=-r_crank/segment.radius
            else:
                phase=0.0
                ratio=-r_crank/segment.radius
            result[names[j]]=(math.degrees(phase),ratio)
        length+=segment.length
    return result

def belt_travel(spec,deg):
    """Signed displacement along the oriented pitch path, in mm."""
    return -spec['crank_teeth']*spec['pitch']*deg/360

def tooth_samples(path,spec,deg):
    """Periodic tooth center and local frame; tooth indices are material labels."""
    travel=belt_travel(spec,deg)
    return tuple(path.sample_at_s(j*spec['pitch']+travel)
                 for j in range(spec['belt_teeth']))


def tooth_offset(spec,s,deg):
    """Inner offset from pitch line, periodic in material coordinate."""
    p=spec['pitch']
    u=(s-belt_travel(spec,deg)+p/2)%p-p/2
    half=spec['belt_tooth_half_width']
    height=spec['belt_tooth_depth']*(1+math.cos(math.pi*u/half))/2 if abs(u)<half else 0.0
    return spec['backing_thickness']/2+height

def tooth_breakpoints(path,spec,deg):
    """Tooth flank samples and exact path transitions in sorted arc length."""
    length=path.length
    travel=belt_travel(spec,deg)
    half=spec['belt_tooth_half_width']
    n=spec['belt_tooth_flank_segments']
    values=[0.0,length]
    distance=0.0
    for segment in path.segments:
        distance+=segment.length
        values.append(distance)
    for j in range(spec['belt_teeth']):
        center=j*spec['pitch']+travel
        for i in range(n+1):
            values.append((center-half+2*half*i/n)%length)
    result=[]
    for v in sorted(values):
        if not result or v-result[-1]>1e-7:
            result.append(v)
    result[-1]=length
    return result


def viewer_path_payload(path,spec):
    """Analytic path and material profile parameters for the live viewer."""
    segments=[]
    for segment in path.segments:
        if isinstance(segment,Arc):
            segments.append(dict(kind='arc',length=segment.length,
                                 center=segment.center,radius=segment.radius,
                                 start_angle=segment.start_angle,sweep=segment.sweep))
        else:
            segments.append(dict(kind='line',length=segment.length,
                                 start=segment.start,angle=segment.angle))
    return dict(length=path.length,segments=segments,
                pitch=spec['pitch'],teeth=spec['belt_teeth'],
                width=spec['belt_width'],half=spec['backing_thickness']/2,
                depth=spec['belt_tooth_depth'],tooth_half_width=spec['belt_tooth_half_width'],
                travel_per_deg=belt_travel(spec,1),
                flank_segments=spec['belt_tooth_flank_segments'])
