import math
from pathlib import Path
import tempfile
import unittest
from distance import EARTH_RADIUS_M, Point, haversine_m, read_gpx, summarize, meets_threshold, trace_distance_m
from make_samples import straight, write_gpx

class DistanceTests(unittest.TestCase):
    def test_same_point(self):
        self.assertEqual(haversine_m(Point(12,34),Point(12,34)),0)

    def test_analytical_equatorial_degree(self):
        self.assertAlmostEqual(haversine_m(Point(0,0),Point(0,1)),EARTH_RADIUS_M*math.pi/180,places=7)

    def test_analytical_meridian(self):
        self.assertAlmostEqual(trace_distance_m([straight(6000,100)]),6000,places=7)

    def test_three_km_fails(self):
        self.assertFalse(summarize([straight(3000,100)],5000)['meets_threshold'])

    def test_six_km_passes(self):
        self.assertTrue(summarize([straight(6000,100)],5000)['meets_threshold'])

    def test_threshold_boundaries_use_unrounded_distance(self):
        self.assertTrue(meets_threshold(5000,5000))
        self.assertFalse(meets_threshold(4999.9999,5000))
        self.assertTrue(meets_threshold(5000.0001,5000))

    def test_invalid_threshold(self):
        for v in [-1,0,float('nan'),float('inf')]:
            with self.subTest(v=v),self.assertRaises(ValueError): meets_threshold(6000,v)

    def test_antimeridian(self):
        d=haversine_m(Point(0,179.999),Point(0,-179.999))
        self.assertAlmostEqual(d,EARTH_RADIUS_M*math.radians(.002),places=5)

    def test_near_pole_and_antipodes(self):
        for a,b in [(Point(89.999,0),Point(89.999,180)),(Point(0,0),Point(0,180))]:
            self.assertTrue(math.isfinite(haversine_m(a,b)))
        self.assertAlmostEqual(haversine_m(Point(0,0),Point(0,180)),math.pi*EARTH_RADIUS_M,places=5)

    def test_invalid_coordinates(self):
        for lat,lon in [(91,0),(0,181),(float('nan'),0),(0,float('inf'))]:
            with self.subTest(lat=lat,lon=lon),self.assertRaises(ValueError): Point(lat,lon)

    def test_loop_accumulates_distance(self):
        pts=[Point(0,0),Point(0,.01),Point(.01,.01),Point(0,0)]
        self.assertGreater(trace_distance_m([pts]),3000)
        self.assertEqual(haversine_m(pts[0],pts[-1]),0)

    def test_segment_gap_not_connected(self):
        segments=[[Point(0,0),Point(.001,0)],[Point(40,40),Point(40.001,40)]]
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'gap.gpx';write_gpx(path,segments)
            result=summarize(read_gpx(path),5000)
        self.assertAlmostEqual(result['distance_m'],2*EARTH_RADIUS_M*math.radians(.001),places=5)
        self.assertFalse(result['meets_threshold'])

    def test_multiple_tracks_not_connected(self):
        text='<gpx><trk><trkseg><trkpt lat="0" lon="0"/><trkpt lat="0" lon="0"/></trkseg></trk><trk><trkseg><trkpt lat="60" lon="60"/><trkpt lat="60" lon="60"/></trkseg></trk></gpx>'
        self.assertEqual(trace_distance_m(self.parse(text)),0)

    def parse(self,text):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'input.gpx';p.write_text(text)
            return read_gpx(p)

    def test_reject_bad_gpx(self):
        for t in ['<gpx>', '<gpx/>','<other/>','<gpx><trk><trkseg><trkpt lat="0" lon="0"/></trkseg></trk></gpx>',
                  '<gpx><trk><trkseg><trkpt lat="nan" lon="0"/><trkpt lat="0" lon="0"/></trkseg></trk></gpx>',
                  '<gpx><trk><trkseg><trkpt lon="0"/><trkpt lat="0" lon="0"/></trkseg></trk></gpx>',
                  '<!DOCTYPE gpx><gpx/>']:
            with self.subTest(t=t),self.assertRaises(ValueError): self.parse(t)

    def test_stationary_noise_inflates_distance(self):
        pts=[Point(0,(i%2)*.00001) for i in range(100)]
        self.assertGreater(trace_distance_m([pts]),100)

    def test_summary_does_not_include_coordinates(self):
        r=summarize([straight(6000,100)],5000)
        self.assertNotIn('coordinates',r)
        self.assertEqual(r['mode'],'ordinary_distance_baseline_NOT_ZK')

if __name__=='__main__': unittest.main()
