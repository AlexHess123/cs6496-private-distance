"""Private E7 / elapsed millisecond checks for the timed proof profile."""
from dataclasses import dataclass
import math
from model import convert, quantize
from distance import Point

@dataclass(frozen=True)
class TimedPoint(Point):
    ms: int


def xyz(p):
    return convert(quantize(p.lat),quantize(p.lon))


def step_cm(a,b):
    return math.isqrt(sum((x-y)**2 for x,y in zip(xyz(a),xyz(b))))


def inspect_trace(rows,times,strict=False):
    if len(rows)!=len(times):
        raise ValueError('Timestamp count mismatch')
    out=[]
    segment=0
    counts=dict(equalTimes=0,above25mph=0,review18to25mph=0,excludedCm=0)
    peak=0
    for i,((group,p),t) in enumerate(zip(rows,times)):
        current=TimedPoint(p.lat,p.lon,round(t*1000))
        if not 0<=current.ms<2**48:
            raise ValueError('Invalid elapsed time')
        if i:
            prev=out[-1][1]
            dt=current.ms-prev.ms
            if dt<0:
                raise ValueError('Time moved backwards')
            if group!=rows[i-1][0]:
                segment+=1
            else:
                cm=step_cm(prev,current)
                if dt:
                    peak=max(peak,cm*10000/(447.04*dt))
                if not dt or cm*10000>11176*dt:
                    counts['equalTimes' if not dt else 'above25mph']+=1
                    counts['excludedCm']+=max(0,cm-4)
                    segment+=1
                elif cm*1000000>804672*dt:
                    counts['review18to25mph']+=1
        out.append((segment,current))
    if strict and (counts['equalTimes'] or counts['above25mph']):
        raise ValueError('Strict mode rejected duplicate timestamps or excessive speed')
    return out,dict(counts,peakMph=round(peak,2),points=len(out))
