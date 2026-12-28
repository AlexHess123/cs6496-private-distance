"""Experimental local preprocessing. The timed circuit still checks every credited chord."""
import math
from itertools import groupby
from xml.etree import ElementTree as ET
from speed import TimedPoint, step_cm, inspect_trace


def accuracy_m(path):
    # Only explicit horizontal accuracy in meters. HDOP is not a distance.
    result=[]
    for track in ET.parse(path).getroot().findall('{*}trk'):
        for p in track.findall('{*}trkseg/{*}trkpt'):
            values=[float(e.text or 'nan') for e in p.iter()
                    if e.tag.split('}')[-1] in ('horizontalAccuracyMeters','horizontalAccuracyM')]
            if any(not math.isfinite(v) or v<0 for v in values):
                raise ValueError('Invalid accuracy')
            result.append(max(values,default=None))
    return result


def mph(a,b):
    return step_cm(a,b)*10/((b.ms-a.ms)*.44704)


def rolling(points,prior=0):
    # Trailing path speed over actual sample spans between 10 and 30 s.
    # Require at least two fast intervals with 10 s of fast travel for sustained flags.
    start=0
    speeds=[]
    flagged=set()
    distance=[0]
    fast_ms=[0]
    fast_count=[0]
    for i,(a,b) in enumerate(zip(points,points[1:]),1):
        fast=mph(a,b)>18
        distance.append(distance[-1]+step_cm(a,b))
        fast_ms.append(fast_ms[-1]+(b.ms-a.ms if fast else 0))
        fast_count.append(fast_count[-1]+int(fast))
        while b.ms-points[start].ms>30000:
            start+=1
        duration=b.ms-points[start].ms
        if i>prior and duration>=10000:
            speed=(distance[i]-distance[start])*10/(duration*.44704)
            speeds.append(speed)
            if speed>18 and fast_ms[i]-fast_ms[start]>=10000 and fast_count[i]-fast_count[start]>=2:
                flagged.update(j for j in range(start+1,i+1) if mph(points[j-1],points[j])>18)
    return speeds,flagged


def clean(points,stats,history):
    # Keep an actual fix at each time. Prefer reported accuracy, then the
    # shortest connection to neighboring samples. Never invent a timestamp.
    groups=[list(g) for _,g in groupby(points,key=lambda r:r[0].ms)]
    unique=[]
    for i,group in enumerate(groups):
        neighbors=unique[-1:]+([groups[i+1][0][0]] if i+1<len(groups) else [])
        p,_=min(group,key=lambda r:(r[1] if r[1] is not None else math.inf,
                                    sum(step_cm(n,r[0]) for n in neighbors)))
        unique.append(p)
    stats['duplicatesRemoved']+=len(points)-len(unique)
    # An isolated excursion requires a fast leg, a large detour and a plausible bypass.
    kept=[]
    for i,p in enumerate(unique):
        if kept and i+1<len(unique):
            a,b=kept[-1],unique[i+1]
            direct=step_cm(a,b)
            excess=step_cm(a,p)+step_cm(p,b)-direct
            if (b.ms-a.ms<=30000 and max(mph(a,p),mph(p,b))>18 and
                    excess>max(1500,direct) and mph(a,b)<=12):
                stats['outliersRemoved']+=1
                continue
        kept.append(p)
    # Preserve trailing speed context across check-ins without changing already proven points.
    prior=len(history)
    speeds,flags=rolling(history+kept,prior)
    blocked={j-prior for j in flags if j>prior}
    stats['windows']+=len(speeds)
    stats['peakRollingMph']=max(stats['peakRollingMph'],round(max(speeds,default=0),2))
    stats['sustainedEdges']+=len(blocked)
    # Only bridge short bursts with a plausible observed endpoint. Never
    # bridge a sustained flag, a GPX break or an unsupported long jump.
    i=0
    yield False,kept[0]
    while i+1<len(kept):
        j=i+1
        if j not in blocked and mph(kept[i],kept[j])>25:
            for k in range(j+1,min(len(kept),j+6)):
                if k in blocked or kept[k].ms-kept[i].ms>10000:
                    break
                if mph(kept[i],kept[k])<=12:
                    stats['burstPointsRemoved']+=k-j
                    j=k
                    break
        yield j in blocked,kept[j]
        i=j


def robust_trace(rows,times,accuracy,interval=0,field=False):
    if not len(rows)==len(times)==len(accuracy):
        raise ValueError('Mismatched input lengths')
    inspect_trace(rows,times)  # Validate the original clock before removing any samples.
    stats=dict(longGaps=0,accuracyReadings=sum(v is not None for v in accuracy),poorAccuracy=0,
               duplicatesRemoved=0,outliersRemoved=0,burstPointsRemoved=0,
               windows=0,peakRollingMph=0,sustainedEdges=0)
    runs=[]
    split=True
    for (seg,p),t,acc in zip(rows,times,accuracy):
        if acc is not None and (not math.isfinite(acc) or acc<0):
            raise ValueError('Invalid accuracy')
        if acc is not None and acc>30:
            stats['poorAccuracy']+=1
            split=True
            continue
        if field and not split and runs[-1][0]==seg and round(t*1000)-runs[-1][1][-1][0].ms>30000:
            stats['longGaps']+=1
            split=True
        if split or runs[-1][0]!=seg:
            runs.append((seg,[]))
            split=False
        runs[-1][1].append((TimedPoint(p.lat,p.lon,round(t*1000)),acc))
    cleaned=[]
    group=0
    for _,run in runs:
        group+=1
        # Keep completed windows immutable. Only the last retained endpoint
        # from the preceding window participates in the next cleanup.
        previous=None
        history=[]
        for _,bucket in groupby(run,key=lambda r:max(1,math.ceil(r[0].ms/(interval*1000))) if interval else 1):
            batch=list(bucket)
            if previous:
                batch.insert(0,(previous,None))
            for gap,p in clean(batch,stats,history[:-1]):
                if p is previous:
                    continue
                group+=int(gap)
                cleaned.append((group,p))
                previous=p
                history=[q for q in history if p.ms-q.ms<=30000]+[p]
    if len(cleaned)<2:
        raise ValueError('Insufficient usable points')
    times=[p.ms/1000 for _,p in cleaned]
    checked,report=inspect_trace(cleaned,times)
    return checked,times,{**stats,**report}
