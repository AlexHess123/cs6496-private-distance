"""Prepare private proof batches. Stream output contains private data, pipe only to the local prover."""
import argparse
import json
import math
import sys
import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path

from model import read_gpx_decimal, quantize, convert, E7
from distance import Point, haversine_m, trace_distance_m
from limits import CAPACITY, MAX_INPUT_POINTS


def simplify(points, loss=0.005, field=False):
    """Extend a straight run while its shortcut loses at most loss of its length."""
    if not 0 <= loss < 1:
        raise ValueError('Invalid loss fraction')
    if len(points) < 3:
        return points
    result = [points[0]]
    length = 0
    for prev, point in zip(points, points[1:]):
        step = haversine_m(prev, point)
        length += step
        if (field and point.ms-result[-1].ms>30000) or haversine_m(result[-1], point) + 1e-8 < length * (1-loss):
            result.append(prev)
            length = step
    return result + [points[-1]]


def sample(groups, mode, loss, field=False):
    out = []
    for segment, points in groups:
        if mode == 'adaptive':
            points = simplify(points, loss, field)
        elif mode == 'tenth':
            points = points[:-1:10] + points[-1:]
        out.extend((segment, p) for p in points)
    return out


def chunks(flat):
    for offset in range(0, len(flat)-1, CAPACITY-1):
        rows = flat[offset:offset+CAPACITY]
        rows += [rows[-1]] * (CAPACITY-len(rows))
        lat = [quantize(p.lat) for _, p in rows]
        lon = [quantize(p.lon) for _, p in rows]
        xyz = list(map(convert, lat, lon))
        flags = [1]+[int(a[0]!=b[0]) for a,b in zip(rows, rows[1:])]
        steps = [math.isqrt(sum((x-y)**2 for x,y in zip(a,b))) for a,b in zip(xyz,xyz[1:])]
        timing = {'timeMs':[p.ms for _,p in rows]} if hasattr(rows[0][1],'ms') else {}
        yield dict(**timing,lat=[x+90*E7 for x in lat], lon=[x+180*E7 for x in lon],
                   start=flags, step=steps, thresholdCm=sum(max(0,s-4) for s,f in zip(steps,flags[1:]) if not f))


def windows(rows, times, interval):
    start = 0
    for i in range(1, len(rows)+1):
        if i == len(rows) or (interval and math.ceil(times[i]/interval) > max(1,math.ceil(times[i-1]/interval))):
            if i-start >= 2:
                end = times[-1] if i == len(rows) else interval*max(1,math.ceil(times[i-1]/interval))
                groups = []
                for segment, point in rows[start:i]:
                    if not groups or groups[-1][0]!=segment:
                        groups.append((segment, []))
                    groups[-1][1].append(point)
                yield end, groups
            start = i-1


def timestamps(path):
    stamps = []
    for trk in ET.parse(path).getroot().findall('{*}trk'):
        for p in trk.findall('{*}trkseg/{*}trkpt'):
            raw = p.findtext('{*}time')
            if not raw:
                raise ValueError('Timed mode needs timestamps for every point')
            dt = datetime.fromisoformat(raw.replace('Z','+00:00'))
            if dt.tzinfo is None or (stamps and dt < stamps[-1]):
                raise ValueError('Expected ordered timestamps with timezone')
            stamps.append(dt)
    return [(t-stamps[0]).total_seconds() for t in stamps]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('path', type=Path)
    parser.add_argument('--interval', type=int, default=0, help='seconds, 0 for one batch')
    parser.add_argument('--loss', type=float, default=.005)
    parser.add_argument('--mode', choices=['all','tenth','adaptive'], default='adaptive')
    parser.add_argument('--field',action='store_true')
    parser.add_argument('--robust',action='store_true')
    parser.add_argument('--timed',action='store_true')
    parser.add_argument('--strict',action='store_true')
    parser.add_argument('--prover-pipe', action='store_true')
    args = parser.parse_args()
    if args.field:
        args.robust=True
        if args.mode=='tenth': parser.error('Field profile requires all or adaptive')
    if args.robust and args.strict: parser.error("Choose robust or strict")
    if args.interval < 0 or (args.prover_pipe and sys.stdout.isatty()):
        parser.error('Use nonnegative seconds and never display private inputs')
    segments = read_gpx_decimal(args.path)
    rows = [(i, Point(quantize(p.lat)/E7, quantize(p.lon)/E7)) for i,g in enumerate(segments) for p in g]
    if len(rows)>MAX_INPUT_POINTS:
        raise ValueError('Too many input points')
    times = timestamps(args.path) if args.robust or args.interval or args.timed or args.strict else [0]*len(rows)
    if args.robust:
        from robust import accuracy_m, robust_trace
        rows,times,stats=robust_trace(rows,times,accuracy_m(args.path),args.interval,field=args.field)
        if not args.prover_pipe:
            print(json.dumps(stats))
    elif args.timed or args.strict:
        from speed import inspect_trace
        rows,stats=inspect_trace(rows,times,args.strict)
        if not args.prover_pipe:
            print(json.dumps(stats))
    for end, groups in windows(rows, times, args.interval):
        original = trace_distance_m([g for _,g in groups])
        for mode in ([args.mode] if args.prover_pipe else ['all','tenth','adaptive']):
            if args.field and mode=='tenth': continue
            flat = sample(groups, mode, args.loss,args.field)
            batch = list(chunks(flat))
            distance = sum(haversine_m(a,b) for (s,a),(t,b) in zip(flat,flat[1:]) if s==t)
            info = dict(mode=mode, endSec=end, points=len(flat), proofs=len(batch),
                        lossM=round(original-distance,3), lowerM=sum(c['thresholdCm'] for c in batch)/100)
            if args.prover_pipe:
                info['chunks'] = batch
            print(json.dumps(info),flush=True)


if __name__=='__main__':
    main()
