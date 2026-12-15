"""Compare local GPX files to independent measured distances. Never log coordinates or filenames."""
import argparse
import json
import math
from pathlib import Path
from statistics import mean
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'zk/gps'))
from adaptive import read_gpx_decimal, Point, quantize, E7, timestamps, chunks, sample, windows, MAX_INPUT_POINTS
from robust import accuracy_m, robust_trace


def compare(path, meters):
    if not math.isfinite(meters) or meters<=0:
        raise ValueError('Expected a positive reference distance in meters')
    rows=[(i,Point(quantize(p.lat)/E7,quantize(p.lon)/E7))
          for i,g in enumerate(read_gpx_decimal(path)) for p in g]
    if len(rows)>MAX_INPUT_POINTS:
        raise ValueError('Exceeds input capacity')
    clean,times,stats=robust_trace(rows,timestamps(path),accuracy_m(path),field=True)
    _,groups=next(windows(clean,times,0))
    result={'referenceM':meters,'gaps':stats['longGaps'],'poorAccuracy':stats['poorAccuracy']}
    for mode in ['all','adaptive']:
        proofInputs=list(chunks(sample(groups,mode,.005,True)))
        credit=sum(c['thresholdCm'] for c in proofInputs)/100
        result[mode]={'creditM':credit,'errorM':round(credit-meters,3),
                      'errorPercent':round(100*(credit/meters-1),3),'proofCount':len(proofInputs)}
    return result

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('pairs',nargs='+',metavar='METERS=FILE')
    runs=[]
    for pair in parser.parse_args().pairs:
        meters,sep,name=pair.partition('=')
        if not sep:
            parser.error('Expected METERS=FILE pairs')
        runs.append(compare(Path(name),float(meters)))
    print(json.dumps(dict(runs=runs,meanAbsoluteErrorM={m:mean(abs(r[m]['errorM']) for r in runs)
          for m in ['all','adaptive']}),indent=2))
