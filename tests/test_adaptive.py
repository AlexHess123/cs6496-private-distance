import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'zk/gps'))
from adaptive import Point, simplify, chunks, windows, sample, trace_distance_m, read_gpx_decimal, timestamps


class SamplingTests(unittest.TestCase):
    def test_straight(self):
        line = [Point(0,i/10000) for i in range(100)]
        self.assertEqual(simplify(line), [line[0],line[-1]])

    def test_turn_and_return(self):
        a,b,c = Point(0,0), Point(0,.001), Point(.001,.001)
        for path in [[a,b,c], [a,b,a]]:
            self.assertEqual(simplify(path),path)

    def test_antimeridian(self):
        a,b,c = Point(0,179.9), Point(0,180), Point(0,-179.9)
        self.assertEqual(simplify([a,b,c]),[a,c])

    def test_gap(self):
        groups = [(0,[Point(0,0),Point(0,.001)]),(1,[Point(20,20),Point(20,20)])]
        batch = list(chunks(sample(groups,'adaptive',.005)))
        self.assertEqual(batch[0]['start'][:4],[1,0,1,0])
        self.assertLess(batch[0]['thresholdCm'],11200)

    def test_loss_budget(self):
        for file in [ROOT/'samples/public/cerknicko-jezero.gpx', ROOT/'samples/synthetic_circle_1000points.gpx']:
            ss = [[Point(float(p.lat),float(p.lon)) for p in g] for g in read_gpx_decimal(file)]
            reduced = [simplify(g) for g in ss]
            self.assertGreaterEqual(trace_distance_m(reduced), .995*trace_distance_m(ss)-1e-6)
            self.assertLess(sum(map(len,reduced)), sum(map(len,ss)))

    def test_windows_no_lost_edges(self):
        times = [0,100,300,350,590,600,840]
        rows = [(0,Point(0,i)) for i in range(len(times))]
        batches = list(windows(rows,times,300))
        self.assertEqual([t for t,_ in batches],[300,600,840])
        self.assertEqual([list(p.lon for p in g[0][1]) for _,g in batches],[[0,1,2],[2,3,4,5],[5,6]])

    def test_empty_intervals(self):
        rows = [(0,Point(0,i)) for i in range(3)]
        batches = list(windows(rows,[0,901,1900],300))
        self.assertEqual([t for t,_ in batches],[1200,1900])
        self.assertEqual(batches[0][1][0][1][-1],batches[1][1][0][1][0])

    def test_missing_times(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'missing.gpx'
            path.write_text('<gpx><trk><trkseg><trkpt lat="0" lon="0"/></trkseg></trk></gpx>')
            with self.assertRaises(ValueError):
                timestamps(path)
