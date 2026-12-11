# Historical original-recording preparation; exact expected boundaries are trace-specific.
import sys,json,hashlib,xml.etree.ElementTree as E
from pathlib import Path
root=Path.cwd();sys.path[:0]=[str(root/'zk/gps'),str(root)]
from prepare_chunks import chunk_trace
from downsampling import downsample,write_exact
from model import read_gpx_decimal,quantize,E7
from distance import Point,trace_distance_m
p=root/'private-runkeeper/2026-12-08';out=root/'results/2026-12-08-walk';out.mkdir(exist_ok=True)
segs=read_gpx_decimal(p/'walk.gpx')
assert sum(map(len,segs)) == 62, 'This historical script requires the original 62-point recording'
def dist(ss):return trace_distance_m([[Point(quantize(x.lat)/E7,quantize(x.lon)/E7) for x in s] for s in ss])
reference=dist(segs);rows=[];checks=[]
for stride in [1,2,5,10]:
 ss=downsample(segs,stride);f=p/f'stride{stride}.gpx';write_exact(f,ss);base,m=chunk_trace(f,10000);name=f'walk-stride{stride}'
 (p/f'{name}.json').write_text(json.dumps(base))
 rows.append(dict(name=name,stride=stride,points=sum(map(len,ss)),proofs=m['chunk_count'],sampled_distance_m=dist(ss),sampling_loss_m=reference-dist(ss),conservative_m=m['conservative_lower_m'],goal_m=100))
base,_=chunk_trace(p/'walk.gpx',100000);(p/'walk-1km.json').write_text(json.dumps(base))
for cm in [50000,100000,119130,119131,120000,160934]:
 try:chunk_trace(p/'walk.gpx',cm);accepted=True
 except ValueError:accepted=False
 expected=cm<=119130;assert accepted==expected
 checks.append(dict(test=f'prepare_claim_{cm/100:g}m',stage='preparation only',expected='accept' if expected else 'reject',observed='accept' if accepted else 'reject',passed=True))
summary=dict(source='User-supplied Runkeeper outdoor recording; sensor authenticity not established',source_sha256=hashlib.sha256((p/'walk.gpx').read_bytes()).hexdigest(),points=62,duration_seconds=840,reference_e7_spherical_m=reference,rows=rows,preparation_checks=checks,privacy='No coordinates, timestamps, salts, commitments or activity identifiers in this summary; raw inputs and packets retained locally outside source package')
(out/'inputs-and-preparation.json').write_text(json.dumps(summary,indent=2))
print(json.dumps(summary,indent=2))
