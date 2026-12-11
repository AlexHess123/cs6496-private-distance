"""Preprocess GPX to centimetre spherical Cartesian coordinates OUTSIDE the proof."""
import json
import math
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from distance import EARTH_RADIUS_M,read_gpx,trace_distance_m
from make_samples import straight,write_gpx

ROOT=Path(__file__).resolve().parents[1]
N=16
OFFSET=round(EARTH_RADIUS_M*100)

def cartesian(p):
    lat,lon=math.radians(p.lat),math.radians(p.lon)
    r=EARTH_RADIUS_M*100
    return [round(r*math.cos(lat)*math.cos(lon))+OFFSET,
            round(r*math.cos(lat)*math.sin(lon))+OFFSET,
            round(r*math.sin(lat))+OFFSET]

def prepare(path,threshold=500000):
    if type(threshold) is not int or not 0 < threshold < 2**36:
        raise ValueError("Threshold must be an integer in (0, 2**36) centimetres")
    segments=read_gpx(path)
    flat=[(p,int(i==0)) for seg in segments for i,p in enumerate(seg)]
    if len(flat)>N: raise ValueError('This circuit supports at most 16 points. No silent downsampling.')
    while len(flat)<N:flat.append((flat[-1][0],0))
    coords=[cartesian(p) for p,_ in flat]
    starts=[flag for _,flag in flat]
    steps=[math.isqrt(sum((b-a)**2 for a,b in zip(coords[i],coords[i+1]))) for i in range(N-1)]
    lower=sum(max(0,d-2) for i,d in enumerate(steps) if not starts[i+1])
    return dict(coords=coords,start=starts,step=steps,thresholdCm=threshold),dict(
        haversine_m=trace_distance_m(segments),safe_chord_lower_m=lower/100,
        original_point_count=sum(map(len,segments)),circuit_slots=N,
        preprocessing='OUTSIDE proof: lat/lon to rounded spherical Cartesian centimetres',
        statement='Proof binds integer Cartesian trace and segment flags, not original GPX bytes.')

if __name__=='__main__':
    for km in [3,6]:
        path=ROOT/f'samples/synthetic_{km}km_16points.gpx'
        write_gpx(path,[straight(km*1000,N)])
        inp,meta=prepare(path)
        (ROOT/f'zk/build/input_{km}km_base.json').write_text(json.dumps(inp))
        (ROOT/f'zk/build/meta_{km}km.json').write_text(json.dumps(meta,indent=2))
        print(km,meta)
