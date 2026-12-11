import json,math,random,tempfile,sys
from pathlib import Path
from model import Q,SIN,COS,R_CM,OFFSET,convert,quantize
from prepare_chunks import chunk_trace
from distance import Point,haversine_m,trace_distance_m
from experiments import circle
from make_samples import write_gpx
root=Path(__file__).resolve().parents[2]
epsilon=50/Q+7e-12
axis_error_cm=1+R_CM*(2*epsilon+epsilon**2+1/Q)
endpoint_error_cm=math.sqrt(3)*axis_error_cm
assert 2*endpoint_error_cm<4
assert sum(k*abs(v/Q) for k,v in enumerate(SIN))<10
assert sum(k*abs(v/Q) for k,v in enumerate(COS))<10
rng=random.Random(6496);max_error=0;max_overstatement=-1e99
for _ in range(20000):
 a=rng.randint(-900000000,900000000);b=rng.randint(-1800000000,1800000000)
 x=convert(a,b);la,lo=math.radians(a/1e7),math.radians(b/1e7)
 exact=[R_CM*math.cos(la)*math.cos(lo),R_CM*math.cos(la)*math.sin(lo),R_CM*math.sin(la)]
 max_error=max(max_error,math.sqrt(sum((v-OFFSET-t)**2 for v,t in zip(x,exact))))
 c=min(900000000,max(-900000000,a+rng.randint(-100000,100000)));d=((b+rng.randint(-100000,100000)+1800000000)%3600000000)-1800000000
 y=convert(c,d);lower=max(0,math.isqrt(sum((v-u)**2 for u,v in zip(x,y)))-4)/100
 ref=haversine_m(Point(a/1e7,b/1e7),Point(c/1e7,d/1e7))
 max_overstatement=max(max_overstatement,lower-ref)
assert max_overstatement<=1e-7
rows=[]
for n in [16,100,500,1000]:
 for shape in ['meridian','circle']:
  if shape=='meridian':path=root/f'samples/synthetic_6km_{n}points.gpx'
  else:
   path=root/f'samples/synthetic_circle_{n}points.gpx';write_gpx(path,[circle(n)])
  _,meta=chunk_trace(path,500000);rows.append(dict(shape=shape,points=n,**meta))
precision=[]
points=circle(1000);original=trace_distance_m([points])
for places in [3,4,5,6,7]:
 rounded=[Point(round(p.lat,places),round(p.lon,places)) for p in points]
 xyz=[convert(quantize(p.lat),quantize(p.lon)) for p in rounded]
 lower=sum(max(0,math.isqrt(sum((v-u)**2 for u,v in zip(a,b)))-4) for a,b in zip(xyz,xyz[1:]))/100
 precision.append(dict(input_decimal_places=places,original_sampled_haversine_m=original,rounded_sampled_haversine_m=trace_distance_m([rounded]),circuit_lower_m=lower,difference_from_original_m=lower-original))
result=dict(seed=6496,samples=20000,analytic_bound=dict(trig_epsilon=epsilon,per_axis_error_cm=axis_error_cm,endpoint_error_cm=endpoint_error_cm,two_endpoint_error_cm=2*endpoint_error_cm,step_subtraction_cm=4),measured_max_endpoint_error_cm=max_error,measured_max_lower_minus_haversine_m=max_overstatement,trace_results=rows,input_precision=precision,limitations=['Synthetic traces only; no real GPS accuracy or physical ground truth.','Reference uses a sphere; E7 quantization is separate from lower-bound guarantee.','Numerical samples supplement the analytic argument; they are not an exhaustive proof.'])
(root/'results/2026-12-01/gps-accuracy.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({k:v for k,v in result.items() if k not in ['trace_results','input_precision']},indent=2))
