"""Generate synthetic test data. These files are not records of actual exercise."""
from datetime import datetime, timedelta, timezone
import math
from pathlib import Path
import xml.etree.ElementTree as ET
from distance import EARTH_RADIUS_M, Point

def straight(distance_m, n):
    # A meridian starting at the equator has analytical length R * delta_lat.
    return [Point(math.degrees(distance_m*i/(n-1)/EARTH_RADIUS_M), 0) for i in range(n)]

def write_gpx(path, segments):
    root = ET.Element('gpx', version='1.1', creator='CS6496 synthetic test generator',
                      xmlns='http://www.topografix.com/GPX/1/1')
    meta=ET.SubElement(root,'metadata')
    ET.SubElement(meta,'desc').text='SYNTHETIC TEST DATA. Not a recorded human activity.'
    trk = ET.SubElement(root, 'trk')
    ET.SubElement(trk,'name').text=path.stem+' (synthetic)'
    t = datetime(2026, 11, 9, tzinfo=timezone.utc)
    j = 0
    for points in segments:
        seg = ET.SubElement(trk,'trkseg')
        for point in points:
            el=ET.SubElement(seg,'trkpt',lat=f'{point.lat:.12f}',lon=f'{point.lon:.12f}')
            ET.SubElement(el,'time').text=(t+timedelta(seconds=j)).isoformat().replace('+00:00','Z')
            j+=1
    ET.indent(root)
    ET.ElementTree(root).write(path, encoding='utf-8', xml_declaration=True)

def main():
    folder=Path(__file__).parent/'samples'
    folder.mkdir(exist_ok=True)
    for km in [3, 6]:
        for n in [100, 500, 1000, 2000]:
            write_gpx(folder/f'synthetic_{km}km_{n}points.gpx',[straight(km*1000,n)])
    write_gpx(folder/'synthetic_segment_gap.gpx', [[Point(0,0),Point(.001,0)],
                                                     [Point(40,40),Point(40.001,40)]])
    print('Generated 9 synthetic GPX files.')

if __name__=='__main__': main()
