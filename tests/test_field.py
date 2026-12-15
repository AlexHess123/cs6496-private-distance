import unittest
from test_robust import Point
from robust import robust_trace
from adaptive import simplify

class FieldTests(unittest.TestCase):
    def test_gap(self):
        rows=[(0, Point(0,i*.00001)) for i in range(4)]
        out,_,stats=robust_trace(rows,[0,1,90,91],[2]*4,field=True)
        self.assertEqual(stats['longGaps'],1)
        self.assertNotEqual(out[1][0],out[2][0])

    def test_compression_span(self):
        rows=[(0, Point(0,i*.00001)) for i in range(100)]
        out,_,_=robust_trace(rows,list(range(100)),[3]*100,field=True)
        kept=simplify([p for _,p in out],field=True)
        self.assertEqual([p.ms for p in kept],[0,30000,60000,90000,99000])
