import importlib.util
import math
from pathlib import Path
import tempfile
import unittest
from distance import Point
from make_samples import write_gpx

spec=importlib.util.spec_from_file_location('prepare',Path(__file__).resolve().parents[1]/'zk/prepare_input.py')
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)

class PreparationTests(unittest.TestCase):
    def prepare(self,segments,threshold=1):
        with tempfile.TemporaryDirectory() as folder:
            file=Path(folder)/'trace.gpx';write_gpx(file,segments)
            return module.prepare(file,threshold)
    def test_geographic_edges_lower_bound(self):
        for pair in [(Point(0,179.999),Point(0,-179.999)),(Point(89.999,0),Point(89.999,90)),(Point(-89.999,0),Point(-89.999,90)),(Point(0,0),Point(0,0)),(Point(40,-111),Point(40.0001,-111.0001))]:
            with self.subTest(pair=pair):
                data,meta=self.prepare([pair])
                self.assertLessEqual(meta['safe_chord_lower_m'],meta['haversine_m']+1e-8)
                self.assertEqual(len(data['coords']),16)
    def test_gaps_excluded(self):
        data,meta=self.prepare([[Point(0,0),Point(0,.001)],[Point(45,90),Point(45,90.001)]])
        self.assertLess(meta['safe_chord_lower_m'],200)
        self.assertEqual(data['start'][:4],[1,0,1,0])
        self.assertLessEqual(meta['safe_chord_lower_m'],meta['haversine_m'])
    def test_no_silent_downsample(self):
        with self.assertRaises(ValueError):self.prepare([[Point(0,i/1000) for i in range(17)]])
    def test_threshold_range(self):
        for x in [0,-1,2**36,1.5,True]:
            with self.assertRaises(ValueError):self.prepare([[Point(0,0),Point(0,.001)]],x)
