import tempfile,time,unittest
from pathlib import Path
from unittest.mock import patch
import machine32 as m

class Tests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        patcher=patch.multiple(m,PROFILE=Path(tmp.name)/'test.json',LOG=Path(tmp.name)/'log.jsonl')
        patcher.start();self.addCleanup(patcher.stop)
        self.b=m.Bench(True)
        self.b.poll()
    def steps(self,n):
        for i in range(n):d=self.b.poll('advance')
        return d
    def test_demo(self):
        d=self.steps(6)
        self.assertEqual(d['stage'],6)
        self.assertEqual(self.b.profile['pitch'],4)
        self.assertFalse(m.PROFILE.exists())
        self.assertEqual(self.b.poll('zero')['position'],1)
    def test_bad_return(self):
        self.steps(3)
        self.b.m+=21
        self.assertIn('disagrees',self.steps(1)['last'])
        self.assertFalse(m.PROFILE.exists())
    def test_missing_hall(self):
        self.steps(1)
        self.b.base[0]=2690
        self.assertIn('left Hall',self.steps(1)['last'])
    def test_map(self):
        for i in range(1,201):self.assertEqual(self.b.poll('map',i)['channel'],(i-1)%16+1)
        for i in (0,17,-1):
            with self.assertRaises(ValueError):self.b.poll('single',i)
    def test_sequence(self):
        self.b.poll('sequence')
        for i in range(15):
            self.b.next=0
            d=self.b.poll()
        self.assertEqual(d['passed'],list(range(1,17)))
        self.assertEqual(self.b.poll('stop')['channel'],0)
        self.assertEqual(len(m.LOG.read_text(encoding='utf8').splitlines()),19)
    def test_saved(self):
        self.steps(6)
        v=self.b.profile
        v['board']='KH910-0000'
        m.write_profile(v)
        self.assertEqual(m.read_profile(),v)
        v['return']=100
        m.write_profile(v)
        self.assertIsNone(m.read_profile())
    def test_invalid(self):
        self.steps(2)
        self.b.prev['bad']+=1
        self.assertEqual(self.b.poll()['stage'],0)
    def test_wire(self):
        class Bad:
            def exchange(self,p):return m.WIRE.pack(247,*([0]*14))
        self.b.demo=False
        self.b.link=Bad()
        with self.assertRaisesRegex(ValueError,'mismatch'):self.b.poll('single',1)
if __name__=='__main__':unittest.main()

