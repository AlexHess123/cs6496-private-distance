import json,tempfile
from pathlib import Path
from model import prepare,convert
from distance import Point
from make_samples import write_gpx
cases=[('antimeridian',[[Point(0,179.999),Point(0,-179.999)]],1),('north_pole',[[Point(90,0),Point(89.99,90)]],1),('south_pole',[[Point(-90,180),Point(-89.99,-180)]],1),('equivalent_longitude_boundary',[[Point(0,-180),Point(0,180)]],0),('stationary_zero_chunk',[[Point(40,-111),Point(40,-111)]],0),('two_segments',[[Point(0,0),Point(0,.001)],[Point(70,50),Point(70.001,50)]],1)]
root=Path(__file__).resolve().parent/'build/16'
for name,segs,threshold in cases:
 with tempfile.TemporaryDirectory() as d:
  p=Path(d)/'test.gpx';write_gpx(p,segs);inp,meta=prepare(p,16,1)
 inp['thresholdCm']=threshold
 expected=[convert(a-900000000,b-1800000000) for a,b in zip(inp['lat'],inp['lon'])]
 (root/(name+'-fixture.json')).write_text(json.dumps(dict(name=name,input=inp,expectedCartesian=expected,meta=meta)))
print('Created',len(cases),'synthetic edge fixtures')
