import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'zk/gps'))
from adaptive import Point, windows, chunks, sample
from speed import inspect_trace


class SpeedTests(unittest.TestCase):
    def test_before_sampling(self):
        rows=[(0,Point(0,x)) for x in (0,.0001,.0003,.0004)]
        clean,stats=inspect_trace(rows,[0,10,11,21])
        self.assertEqual(stats['above25mph'],1)
        _,groups=next(windows(clean,[0,10,11,21],0))
        for mode in ['all','adaptive','tenth']:
            chunk=next(chunks(sample(groups,mode,.005)))
            self.assertEqual(chunk['start'][2],1)
            self.assertTrue(2100<chunk['thresholdCm']<2300)

    def test_review(self):
        rows=[(0,Point(0,0)),(0,Point(0,.00008))]
        clean,stats=inspect_trace(rows,[0,1])
        self.assertEqual(stats['review18to25mph'],1)
        self.assertEqual(stats['excludedCm'],0)

    def test_same_time(self):
        rows=[(0,Point(0,0)),(0,Point(0,.00008))]
        clean,stats=inspect_trace(rows,[0,0])
        self.assertEqual(stats['equalTimes'],1)
        self.assertEqual(next(chunks(clean))['thresholdCm'],0)
        with self.assertRaises(ValueError):
            inspect_trace(rows,[0,0],True)

    def test_bad_clock(self):
        rows=[(0,Point(0,0)),(1,Point(0,.00008))]
        for times in [[5,4],[0],[0,2**48]]:
            with self.assertRaises(ValueError):
                inspect_trace(rows,times)

    def test_chunk_boundary(self):
        rows=[(0,Point(0,i*.000001)) for i in range(17)]
        clean,_=inspect_trace(rows,list(range(17)))
        a,b=chunks(clean)
        self.assertEqual(a['timeMs'][-1],b['timeMs'][0])
        self.assertEqual(b['timeMs'][-1],16000)
