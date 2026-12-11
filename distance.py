"""GPX distance baseline. This module does not generate or verify ZK proofs."""
from __future__ import annotations
import argparse
from dataclasses import dataclass
import json
import math
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

EARTH_RADIUS_M = 6_371_000.0
MAX_FILE_BYTES = 20_000_000

@dataclass(frozen=True)
class Point:
    lat: float
    lon: float

    def __post_init__(self):
        if not math.isfinite(self.lat) or not -90 <= self.lat <= 90:
            raise ValueError("Latitude must be finite and between -90 and 90.")
        if not math.isfinite(self.lon) or not -180 <= self.lon <= 180:
            raise ValueError("Longitude must be finite and between -180 and 180.")

def haversine_m(a: Point, b: Point) -> float:
    """Surface distance on a sphere, ignoring elevation. Input angles are degrees."""
    p1, p2 = math.radians(a.lat), math.radians(b.lat)
    dp = p2 - p1
    dl = math.radians(b.lon - a.lon)
    h = math.sin(dp / 2)**2 + math.cos(p1)*math.cos(p2)*math.sin(dl / 2)**2
    return 2 * EARTH_RADIUS_M * math.atan2(math.sqrt(max(0, min(1, h))),
                                         math.sqrt(max(0, 1 - min(1, h))))

def trace_distance_m(segments: list[list[Point]]) -> float:
    """Never connect separate GPX track segments or separate tracks."""
    return math.fsum(haversine_m(a, b) for seg in segments for a, b in zip(seg, seg[1:]))

def read_gpx(path: Path) -> list[list[Point]]:
    if path.stat().st_size > MAX_FILE_BYTES:
        raise ValueError("GPX file exceeds the 20 MB prototype limit.")
    data = path.read_bytes()
    if b"<!DOCTYPE" in data.upper() or b"<!ENTITY" in data.upper():
        raise ValueError("DTD/entity declarations are not supported.")
    try:
        root = ET.fromstring(data)
    except ET.ParseError as exc:
        raise ValueError("Malformed GPX XML.") from exc
    def local(el): return el.tag.rsplit('}', 1)[-1]
    if local(root) != 'gpx':
        raise ValueError("Expected a GPX root element.")
    segments = []
    for track in root:
        if local(track) != 'trk':
            continue
        for seg in track:
            if local(seg) != 'trkseg':
                continue
            points = []
            for el in seg:
                if local(el) == 'trkpt':
                    try:
                        points.append(Point(float(el.attrib['lat']), float(el.attrib['lon'])))
                    except (KeyError, ValueError) as exc:
                        raise ValueError("Invalid or missing GPS coordinates.") from exc
            if points:
                segments.append(points)
    if not any(len(seg) >= 2 for seg in segments):
        raise ValueError("Need at least two points in one GPX track segment.")
    return segments

def meets_threshold(distance_m: float, threshold_m: float) -> bool:
    if not math.isfinite(threshold_m) or threshold_m <= 0:
        raise ValueError("Distance threshold must be finite and positive.")
    # Compare unrounded values. Rounded display text does not decide the claim.
    return distance_m >= threshold_m

def summarize(segments, threshold_m):
    distance = trace_distance_m(segments)
    return dict(mode="ordinary_distance_baseline_NOT_ZK", point_count=sum(map(len, segments)),
                segment_count=len(segments), distance_m=distance, threshold_m=threshold_m,
                meets_threshold=meets_threshold(distance, threshold_m),
                model="sphere R=6371000 m; no elevation or GPS-noise filtering",
                authenticates_recording=False)

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('gpx', type=Path)
    p.add_argument('--threshold-m', type=float, default=5000)
    p.add_argument('--json', action='store_true')
    a = p.parse_args()
    try:
        result = summarize(read_gpx(a.gpx), a.threshold_m)
    except (ValueError, OSError) as exc:
        print(f"Input error: {exc}", file=sys.stderr)
        return 2
    if a.json:
        print(json.dumps(result, indent=2, allow_nan=False))
    else:
        print("GPS DISTANCE BASELINE (not a zero-knowledge proof)")
        print(f"Points: {result['point_count']} | Track segments: {result['segment_count']}")
        print(f"Computed distance: {result['distance_m']:.3f} m")
        print(f"Distance goal: {result['threshold_m']:.3f} m")
        print("Distance check: " + ("PASS" if result['meets_threshold'] else "FAIL"))
        print("This checks the supplied recording, not physical travel or authenticity.")
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
