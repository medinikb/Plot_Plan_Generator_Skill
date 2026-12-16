import unittest, sys, copy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from access_checks import validate_access
class AccessTests(unittest.TestCase):
    def setUp(self):
        self.b=[(0,0),(100,0),(100,100),(0,100)]
        self.r=[[(20,-10),(20,50),(80,50),(80,-10)]]
        self.g=[{'id':'G1','role':'ENTRY','width_m':8,'opening_m':[(16,0),(24,0)]},{'id':'G2','role':'EXIT','width_m':8,'opening_m':[(76,0),(84,0)]}]
    def test_valid(self):
        self.assertTrue(validate_access(self.b,self.r,self.g,8)['connected_road_geometry'])
    def test_missing_exit(self):
        with self.assertRaises(AssertionError): validate_access(self.b,self.r,self.g[:1],8)
    def test_wrong_role(self):
        self.g[1]['role']='ENTRY'
        with self.assertRaises(AssertionError): validate_access(self.b,self.r,self.g,8)
    def test_wrong_width(self):
        self.g[1]['width_m']=9
        with self.assertRaises(AssertionError): validate_access(self.b,self.r,self.g,8)
    def test_extra_crossing(self):
        self.r.append([(50,50),(50,110)])
        with self.assertRaises(AssertionError): validate_access(self.b,self.r,self.g,8)
    def test_disconnected(self):
        self.r=[[(20,-10),(20,30)],[(80,-10),(80,30)]]
        with self.assertRaises(AssertionError): validate_access(self.b,self.r,self.g,8)
