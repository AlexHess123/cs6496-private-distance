import importlib.util,math,random,tempfile,unittest
from pathlib import Path
from distance import Point,haversine_m
from make_samples import write_gpx
spec=importlib.util.spec_from_file_location('gps_model',Path(__file__).resolve().parents[1]/'zk/gps/model.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class GPSModelTests(unittest.TestCase):
 def test_coordinate_error_seeded(self):
  rng=random.Random(6496)
  for lat,lon in [(a,b) for a in [-900000000,0,900000000] for b in [-1800000000,-900000000,0,900000000,1800000000]]+[(rng.randint(-900000000,900000000),rng.randint(-1800000000,1800000000)) for _ in range(2000)]:
   xyz=m.convert(lat,lon);a,b=math.radians(lat/1e7),math.radians(lon/1e7)
   exact=[m.R_CM*math.cos(a)*math.cos(b),m.R_CM*math.cos(a)*math.sin(b),m.R_CM*math.sin(a)]
   error=math.sqrt(sum((v-m.OFFSET-t)**2 for v,t in zip(xyz,exact)))
   self.assertLess(error,1.8) # cm: measured regression, separate from analytic bound
 def test_global_lower_bound_seeded(self):
  rng=random.Random(6496)
  for i in range(3000):
   a=rng.randint(-900000000,900000000);b=rng.randint(-1800000000,1800000000)
   c=min(900000000,max(-900000000,a+rng.randint(-50000,50000)));d=((b+rng.randint(-50000,50000)+1800000000)%3600000000)-1800000000
   p,q=m.convert(a,b),m.convert(c,d)
   lower=max(0,math.isqrt(sum((v-u)**2 for u,v in zip(p,q)))-4)/100
   self.assertLessEqual(lower,haversine_m(Point(a/1e7,b/1e7),Point(c/1e7,d/1e7))+1e-7)
 def test_range_rejection(self):
  for lat,lon in [(-900000001,0),(900000001,0),(0,-1800000001),(0,1800000001)]:
   with self.assertRaises(ValueError):m.convert(lat,lon)
 def test_gap_padding_and_threshold(self):
  with tempfile.TemporaryDirectory() as d:
   path=Path(d)/'test.gpx';write_gpx(path,[[Point(0,0),Point(0,.001)],[Point(70,179.999),Point(70,-179.999)]])
   inp,meta=m.prepare(path,16,1)
   self.assertEqual(inp['start'][:4],[1,0,1,0]);self.assertEqual(inp['step'][-1],0)
   self.assertLessEqual(meta['lower_m'],meta['haversine_e7_m']);self.assertLess(meta['lower_m'],200)
   with self.assertRaises(ValueError):m.prepare(path,3,1)
   for goal in [0,-1,True,1.1,2**36]:
    with self.assertRaises(ValueError):m.prepare(path,16,goal)
 def test_threshold_near_distance(self):
  _,meta=m.prepare(Path(__file__).resolve().parents[1]/'samples/synthetic_6km_16points.gpx',16,600000)
  self.assertGreater(meta['haversine_e7_m'],6000)
  self.assertLess(meta['lower_m'],6000) # conservative false negative documented

class DecimalInputTests(unittest.TestCase):
 def test_exact_e7_half_even_from_source(self):
  from decimal import Decimal
  self.assertEqual(m.quantize(Decimal('40.000000050000000000000000000001')),400000001)
  self.assertEqual(m.quantize(Decimal('40.00000005')),400000000)
  with tempfile.TemporaryDirectory() as d:
   f=Path(d)/'precise.gpx'
   f.write_text('<gpx><trk><trkseg><trkpt lat="40.000000050000000000000000000001" lon="0"/><trkpt lat="40.001" lon="0"/></trkseg></trk></gpx>')
   inp,_=m.prepare(f,16,1)
   self.assertEqual(inp['lat'][0],1300000001)
