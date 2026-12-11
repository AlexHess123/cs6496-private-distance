import sys,unittest,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'zk/gps'))
from prepare_chunks import chunk_trace,allocate
from make_samples import write_gpx
from distance import Point
class ChunkTests(unittest.TestCase):
 def test_claim_allocation(self):
  for capacities,goal in [([100,100,100],250),([0,500,1],400),([1,2,3],6),([2,2,2],1)]:
   claims=allocate(capacities,goal);self.assertEqual(sum(claims),goal)
   self.assertTrue(all(0<=a<=c for a,c in zip(claims,capacities)))
  for goal in [0,-1,301]:
   with self.assertRaises(ValueError):allocate([100,100,100],goal)
 def test_shared_endpoints_and_exact_edge_cover(self):
  root=Path(__file__).resolve().parents[1]
  for n,expected in [(16,1),(100,7),(500,34),(1000,67),(2000,134)]:
   packet,meta=chunk_trace(root/f'samples/synthetic_6km_{n}points.gpx',500000)
   self.assertEqual(len(packet['chunks']),expected)
   for a,b in zip(packet['chunks'],packet['chunks'][1:]):
    self.assertEqual(a['lat'][-1],b['lat'][0]);self.assertEqual(a['lon'][-1],b['lon'][0])
   self.assertEqual(sum(c['thresholdCm'] for c in packet['chunks']),500000)
   self.assertLessEqual(meta['conservative_lower_m'],meta['original_haversine_m'])
 def test_segment_gap_at_boundary(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'trace.gpx'
   write_gpx(p,[[Point(0,i*.001) for i in range(16)],[Point(70,50+i*.001) for i in range(10)]])
   packet,meta=chunk_trace(p,1000)
   self.assertEqual(packet['chunks'][1]['start'][1],1)
   self.assertLess(meta['conservative_lower_m'],2500)
 def test_all_breaks_and_stationary_chunks(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'trace.gpx'
   write_gpx(p,[[Point(i,i)] for i in range(16)]+[[Point(30,30),Point(30.01,30)]])
   packet,meta=chunk_trace(p,1000)
   self.assertEqual(packet['chunks'][0]['thresholdCm'],0)
   self.assertLess(meta['conservative_lower_m'],1200)
 def test_3km_rejects_5km(self):
  with self.assertRaises(ValueError):chunk_trace(Path(__file__).resolve().parents[1]/'samples/synthetic_3km_100points.gpx',500000)

 def test_above_point_limit_rejected_without_truncation(self):
  from limits import MAX_INPUT_POINTS
  from make_samples import straight
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'too-long.gpx'
   write_gpx(p,[straight(6000,MAX_INPUT_POINTS+1)])
   with self.assertRaisesRegex(ValueError,'at most 2000 points'):
    chunk_trace(p,500000)
 def test_2000_final_padding_and_all_original_edges(self):
  root=Path(__file__).resolve().parents[1]
  packet,meta=chunk_trace(root/'samples/synthetic_6km_2000points.gpx',500000)
  self.assertEqual(meta['original_points'],2000)
  self.assertEqual(len(packet['chunks']),134)
  # Last offset is 1995: five real samples and eleven padding copies.
  last=packet['chunks'][-1]
  self.assertEqual(last['lat'][4:], [last['lat'][4]]*12)
  self.assertEqual(last['lon'][4:], [last['lon'][4]]*12)
  self.assertEqual(last['start'][5:], [0]*11)
  self.assertEqual(sum(c['start'][1:].count(0) for c in packet['chunks'])-11,1999)
