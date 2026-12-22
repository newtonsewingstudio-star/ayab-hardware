import time,threading,unittest
from stitch import sample
from pattern_link import run,Local
from rehearsal import follow,decode,PACKET
import web_bridge

class Mock31(Local):
    def exchange(self,p):
        if p==b'\x03':return super().exchange(p).replace(b'v30-',b'v31-')
        if p[0]==114 and self.phase=='done':
            self.n=0
            self.phase='tracking'
            return b'\xf2\0'
        if p==b's' and self.phase=='tracking':
            self.n+=1
            return PACKET.pack(243,2 if self.n==len(self.rows) else 1,self.n,len(self.rows),0,
                    200 if self.n%2 else 1,1,987,2300,self.rows[self.n-1].to_bytes(25,'little'))
        return super().exchange(p)

class Tests(unittest.TestCase):
    def test_v30(self):
        chart=sample()
        with self.assertRaisesRegex(ValueError,'requires V31'):run(Local(),chart,track=lambda _:None)
        self.assertEqual(run(Local(),chart),chart.masks)
    def test_signed_path_mock(self):
        chart=sample('Checker',48,4)
        seen=[]
        run(Mock31(),chart,track=lambda tx:follow(tx,chart,800,True,seen.append,threading.Event()))
        self.assertEqual([v['finished'] for v in seen],[1,2,3,4])
        self.assertEqual(seen[-1]['status'],'Complete')
    def test_bad_mask(self):
        with self.assertRaisesRegex(ValueError,'selection mismatch'):
            decode(PACKET.pack(243,1,1,32,0,200,1,0,0,bytes(25)),sample(),800)
    def test_web(self):
        from unittest.mock import patch
        site=object.__new__(web_bridge.Site)
        site.cancel=threading.Event()
        site.job={}
        site.lock=threading.Lock()
        site.last=time.monotonic()
        with patch.object(web_bridge,'Link',Mock31):
            site.simulate(sample('Checker',48,2),800,True)
        self.assertEqual(site.job['motion']['status'],'Complete')
    def test_stop(self):
        flag=threading.Event()
        flag.set()
        with self.assertRaises(InterruptedError):follow(None,sample(),800,True,None,flag)
    def test_partial(self):
        chart=sample('Checker',200,4)
        for n in range(4):
            row=int.from_bytes(chart.masks[n],'little')
            mask=row & (((1<<100)-1)<<(100 if n%2 else 0))
            self.assertEqual(len(decode(PACKET.pack(243,1,n,4,400,100,1,0,0,mask.to_bytes(25,'little')),chart,800)['selected']),mask.bit_count())
if __name__=='__main__':unittest.main()

