"""Exact integer reference for the GPS circuit (no floating-point witness math)."""
import math
import sys
from pathlib import Path
from decimal import Decimal, ROUND_HALF_EVEN, localcontext
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from distance import read_gpx,trace_distance_m,Point
Q=1<<40
E7=10_000_000
R_CM=637_100_000
OFFSET=R_CM+2
# Coefficients are generated with 80 decimal digits by generate.py.
PI=Decimal('3.14159265358979323846264338327950288419716939937510582097494459230781640628620899')

def coefficients():
    from decimal import localcontext
    with localcontext() as ctx:
        ctx.prec=80
        a=PI/2
        sin=[int(((-1)**k*a**(2*k+1)/Decimal(math.factorial(2*k+1))*Q).to_integral_value(rounding=ROUND_HALF_EVEN)) for k in range(8)]
        cos=[int(((-1)**k*a**(2*k)/Decimal(math.factorial(2*k))*Q).to_integral_value(rounding=ROUND_HALF_EVEN)) for k in range(9)]
    return sin,cos
SIN,COS=coefficients()

def mul(a,b):return a*b//Q

def trig(u):
    z=mul(u,u)
    s=SIN[-1]
    for c in reversed(SIN[:-1]):s=c+mul(s,z)
    s=mul(s,u)
    c=COS[-1]
    for a in reversed(COS[:-1]):c=a+mul(c,z)
    return s,c

def quantize(value):
    with localcontext() as ctx:
        ctx.prec=80
        return int((Decimal(str(value))*E7).to_integral_value(rounding=ROUND_HALF_EVEN))

def read_gpx_decimal(path):
    # Reuse baseline XML/size/DTD validation, then retain the source decimal
    # strings so binary floats cannot change an E7 half-even rounding decision.
    import xml.etree.ElementTree as ET
    read_gpx(path)
    root=ET.fromstring(Path(path).read_bytes())
    local=lambda element:element.tag.rsplit('}',1)[-1]
    result=[]
    for track in root:
        if local(track)!='trk':continue
        for seg in track:
            if local(seg)!='trkseg':continue
            points=[]
            for element in seg:
                if local(element)!='trkpt':continue
                a,b=element.attrib['lat'],element.attrib['lon']
                if len(a)>64 or len(b)>64:raise ValueError('Coordinate text exceeds 64 characters')
                points.append(Point(Decimal(a),Decimal(b)))
            if points:result.append(points)
    return result

def convert(lat,lon):
    if not -90*E7<=lat<=90*E7 or not -180*E7<=lon<=180*E7:raise ValueError('Invalid E7 coordinate')
    u=abs(lat)*Q//(90*E7)
    v=min(abs(lon),180*E7-abs(lon))*Q//(90*E7)
    sl,cl=trig(u);so,co=trig(v)
    if lat<0:sl=-sl
    if lon<0:so=-so
    if abs(lon)>90*E7:co=-co
    return [mul(mul(cl,co),R_CM)+OFFSET,mul(mul(cl,so),R_CM)+OFFSET,mul(sl,R_CM)+OFFSET]

def prepare(path,n,threshold_cm):
    if type(n) is not int or n<2:raise ValueError('Capacity must be at least 2')
    if type(threshold_cm) is not int or not 0<threshold_cm<2**36:raise ValueError('Positive integer cm threshold required')
    segs=read_gpx_decimal(path)
    flat=[(p,int(i==0)) for s in segs for i,p in enumerate(s)]
    count=len(flat)
    if count>n:raise ValueError(f'{count} points exceeds circuit capacity {n}; no downsampling')
    while len(flat)<n:flat.append((flat[-1][0],0))
    lat=[quantize(p.lat) for p,_ in flat];lon=[quantize(p.lon) for p,_ in flat]
    xyz=[convert(a,b) for a,b in zip(lat,lon)]
    starts=[s for _,s in flat]
    step=[math.isqrt(sum((b-a)**2 for a,b in zip(xyz[i],xyz[i+1]))) for i in range(n-1)]
    lower=sum(max(0,d-4) for i,d in enumerate(step) if not starts[i+1])
    quantized=[];offset=0
    for seg in segs:
        quantized.append([Point(lat[offset+i]/E7,lon[offset+i]/E7) for i in range(len(seg))]);offset+=len(seg)
    return dict(lat=[a+90*E7 for a in lat],lon=[a+180*E7 for a in lon],start=starts,step=step,thresholdCm=threshold_cm),dict(
      circuit_slots=n,original_points=count,haversine_original_m=trace_distance_m(segs),haversine_e7_m=trace_distance_m(quantized),
      lower_m=lower/100,quantization='degrees rounded to E7; GPX parsing remains outside proof',
      conversion='checked inside circuit: Q40 Taylor sin/cos, degree 15/16, spherical ECEF, floored centimetres',
      scope='committed E7 coordinates and segment flags; no GPX-byte commitment, timestamps or sensor authenticity')
