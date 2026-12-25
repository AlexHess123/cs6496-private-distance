import sys, unittest, tempfile, math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'zk/gps'))
from adaptive import Point, chunks
from robust import robust_trace, accuracy_m
from speed import inspect_trace


def run_case(meters, times, quality=None, interval=0, segments=None):
    rows=[(segments[i] if segments else 0,Point(0,math.degrees(x/6371000))) for i,x in enumerate(meters)]
    old,_=inspect_trace(rows,times)
    new,_,stats=robust_trace(rows,times,quality or [None]*len(rows),interval)
    def credit(data):
        return sum(c['thresholdCm'] for c in chunks(data))/100
    return credit(old),credit(new),stats


class RobustTests(unittest.TestCase):
    def test_clean(self):
        a,b,_=run_case(range(0,101,5),range(0,81,4))
        self.assertEqual(a,b)
        self.assertLess(abs(100-b),1.2)

    def test_outlier(self):
        a,b,s=run_case([0,10,20,110,40,50],[0,5,10,15,20,25])
        self.assertEqual(s['outliersRemoved'],1)
        self.assertLess(abs(50-b),abs(50-a))

    def test_duplicates(self):
        a,b,s=run_case([0,10,70,20,30],[0,5,5,10,15])
        self.assertEqual(s['duplicatesRemoved'],1)
        self.assertLess(abs(30-b),.3)

    def test_sustained(self):
        for interval in [0,6,300]:
            a,b,s=run_case([10*i for i in range(21)],range(21),interval=interval)
            self.assertGreater(s['sustainedEdges'],0)
            self.assertLess(b,a)

    def test_bad_accuracy(self):
        a,b,s=run_case([0,5,60,15,20],[0,5,10,15,20],[2,2,75,2,2])
        self.assertEqual(s['poorAccuracy'],1)
        self.assertLess(b,11)
        self.assertEqual(s['windows'],0)

    def test_quality_xml(self):
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/'test.gpx'
            f.write_text('<gpx><trk><trkseg><trkpt><hdop>3</hdop></trkpt><trkpt><extensions><horizontalAccuracyMeters>40</horizontalAccuracyMeters></extensions></trkpt></trkseg></trk></gpx>')
            self.assertEqual(accuracy_m(f),[None,40])

    def test_clock(self):
        with self.assertRaises(ValueError):
            run_case([0,10,20],[0,10,5],[5,100,5])

    def test_break(self):
        _,b,_=run_case([0,10,1000,1010],[0,5,10,15],segments=[0,0,1,1])
        self.assertLess(b,21)

    def test_sustained_vehicle(self):
        a,b,s=run_case([15*i for i in range(41)],range(41))
        self.assertEqual(b,0)
        self.assertGreater(s['sustainedEdges'],0)

    def test_rapid_real_turn(self):
        _,b,s=run_case([0,5,10,5,0],[0,2,4,6,8])
        self.assertEqual(s['outliersRemoved'],0)
        self.assertGreater(b,19)
