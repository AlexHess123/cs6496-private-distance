"""Split a trace into overlapping 16-slot chunks; never silently downsample."""
import argparse,json,math,tempfile
from pathlib import Path
from model import prepare,read_gpx_decimal
from distance import read_gpx,trace_distance_m
from make_samples import write_gpx
from limits import CAPACITY,MAX_INPUT_POINTS

def allocate(capacities,goal):
 if type(goal) is not int or goal<=0 or goal>sum(capacities):raise ValueError('Claim exceeds conservative distance, or goal is not positive')
 claims=[0]*len(capacities);left=goal
 active=[i for i,c in enumerate(capacities) if c>0]
 while left:
  share=max(1,left//len(active))
  for i in list(active):
   grant=min(share,capacities[i]-claims[i],left);claims[i]+=grant;left-=grant
   if claims[i]==capacities[i]:active.remove(i)
   if not left:break
 return claims

def chunk_trace(path,threshold_cm):
 segs=read_gpx_decimal(path);flat=[(p,int(i==0)) for s in segs for i,p in enumerate(s)]
 if len(flat)>MAX_INPUT_POINTS:raise ValueError(f'This packet preparer supports at most {MAX_INPUT_POINTS} points; no downsampling')
 records=[];metas=[]
 for offset in range(0,len(flat)-1,CAPACITY-1):
  points=flat[offset:offset+CAPACITY];parts=[]
  for i,(point,start) in enumerate(points):
   if i==0 or start:parts.append([])
   parts[-1].append(point)
  # read_gpx normally requires a segment with >=2 points. A chunk composed
  # entirely of segment breaks has zero contributed distance but still links.
  with tempfile.TemporaryDirectory() as d:
   f=Path(d)/'chunk.gpx'
   # A duplicate final point creates a valid zero edge without changing bounds.
   if not any(len(s)>=2 for s in parts):
    # Build directly using a temporary duplicate; capacity remains <=16 only
    # when this chunk is short. Full all-break chunks handled below.
    from model import quantize,convert,E7
    lat=[quantize(p.lat) for p,_ in points];lon=[quantize(p.lon) for p,_ in points]
    starts=[int(i==0 or flag) for i,(_,flag) in enumerate(points)]
    while len(lat)<CAPACITY:lat.append(lat[-1]);lon.append(lon[-1]);starts.append(0)
    xyz=[convert(a,b) for a,b in zip(lat,lon)]
    steps=[math.isqrt(sum((b-a)**2 for a,b in zip(xyz[i],xyz[i+1]))) for i in range(CAPACITY-1)]
    inp=dict(lat=[a+90*E7 for a in lat],lon=[a+180*E7 for a in lon],start=starts,step=steps,thresholdCm=0)
    meta=dict(lower_m=0,original_points=len(points))
   else:
    write_gpx(f,parts)
    import xml.etree.ElementTree as ET
    tree=ET.parse(f);elements=[e for e in tree.iter() if e.tag.rsplit('}',1)[-1]=='trkpt']
    for element,point in zip(elements,[p for part in parts for p in part]):
     element.set('lat',str(point.lat));element.set('lon',str(point.lon))
    tree.write(f,encoding='utf-8',xml_declaration=True)
    inp,meta=prepare(f,CAPACITY,1)
  records.append(inp);metas.append(meta)
 capacities=[round(meta['lower_m']*100) for meta in metas]
 claims=allocate(capacities,threshold_cm)
 for inp,claim in zip(records,claims):inp['thresholdCm']=claim
 return dict(format='private-distance-chunks-v1-base',goalCm=threshold_cm,capacity=CAPACITY,chunks=records),dict(
  original_points=len(flat),chunk_count=len(records),original_haversine_m=trace_distance_m(segs),
  conservative_lower_m=sum(capacities)/100,allocated_claims_cm=claims,
  overlap='one shared endpoint between adjacent chunks; each edge belongs to exactly one chunk',
  disclosure='chunk count, per-chunk threshold, salted boundary hashes and commitments become public')

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('gpx',type=Path);p.add_argument('--threshold-cm',type=int,default=500000);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 inp,meta=chunk_trace(a.gpx,a.threshold_cm);a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(inp));a.output.with_suffix('.meta.json').write_text(json.dumps(meta,indent=2)+'\n');print(json.dumps(meta))
