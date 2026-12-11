import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'zk/gps'))
from downsampling import retain_indices,downsample
class SamplingTests(unittest.TestCase):
 def test_endpoints_and_no_duplicates(self):
  self.assertEqual(retain_indices(11,5),[0,5,10]);self.assertEqual(retain_indices(12,5),[0,5,10,11]);self.assertEqual(retain_indices(1,5),[0])
 def test_segments_stay_separate(self):
  self.assertEqual(downsample([[1,2,3,4],[100,101,102]],5),[[1,4],[100,102]])
 def test_invalid_stride(self):
  for value in [0,-1,1.5,True]:
   with self.assertRaises(ValueError):retain_indices(10,value)
