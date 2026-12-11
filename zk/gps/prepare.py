import argparse,json
from pathlib import Path
from model import prepare
p=argparse.ArgumentParser();p.add_argument('gpx',type=Path);p.add_argument('--points',type=int,default=16);p.add_argument('--threshold-cm',type=int,default=500000);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
inp,meta=prepare(a.gpx,a.points,a.threshold_cm)
a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(inp));a.output.with_suffix('.meta.json').write_text(json.dumps(meta,indent=2)+'\n');print(json.dumps(meta))
