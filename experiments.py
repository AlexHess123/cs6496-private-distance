"""Reproducible synthetic sampling/precision experiment, not a ZK benchmark."""
import json
import math
from pathlib import Path
from distance import Point, EARTH_RADIUS_M, trace_distance_m, summarize, read_gpx

ROOT=Path(__file__).parent

def circle(n, radius_m=1000):
    # Synthetic approximate 1 km-radius circle centered at the equator.
    return [Point(math.degrees(radius_m*math.sin(2*math.pi*i/(n-1))/EARTH_RADIUS_M),
                  math.degrees(radius_m*math.cos(2*math.pi*i/(n-1))/EARTH_RADIUS_M))
            for i in range(n)]

def main():
    demos=[]
    for km in [3,6]:
        r=summarize(read_gpx(ROOT/f'samples/synthetic_{km}km_100points.gpx'),5000)
        r['synthetic_expected_distance_m']=km*1000
        demos.append(r)
    reference=trace_distance_m([circle(10001)])
    sampling=[]
    for n in [10,25,100,500,1000]:
        d=trace_distance_m([circle(n)])
        sampling.append(dict(points=n,distance_m=d,difference_from_dense_reference_m=d-reference))
    precision=[]
    original=circle(1000)
    original_distance=trace_distance_m([original])
    for decimals in [3,4,5,6,7]:
        rounded=[Point(round(p.lat,decimals),round(p.lon,decimals)) for p in original]
        d=trace_distance_m([rounded])
        precision.append(dict(coordinate_decimal_places=decimals,distance_m=d,
                              difference_from_unrounded_m=d-original_distance))
    jitter=[Point(0,(i%2)*.00001) for i in range(1000)]
    result=dict(label='SYNTHETIC EXPERIMENTS; ordinary calculations, NOT proof timings',
                distance_model='sphere R=6371000 m, surface distance, no smoothing',
                pass_fail_examples=demos,sampling_dense_reference_m=reference,
                sampling=sampling,precision=precision,
                stationary_alternating_jitter_distance_m=trace_distance_m([jitter]),
                limitations=['Synthetic data only; no real-device accuracy evaluation.',
                             'Dense reference is a numerical spherical reference, not physical ground truth.',
                             'Rounding can increase or decrease distance.',
                             'Baseline output reveals exact distance and point count. It is not the private verifier.'])
    (ROOT/'results/baseline-experiments.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))

if __name__=='__main__':main()
