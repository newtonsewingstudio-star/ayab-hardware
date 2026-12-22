import unittest,tempfile
from pathlib import Path
from stitch import Chart,sample
from pattern_link import Local,run,checked,crc

class PatternTests(unittest.TestCase):
    def test_orientation(self):
        chart=Chart(('.'*199+'#','#'+'.'*199))
        self.assertEqual(chart.masks[0],bytes([1])+bytes(24))
        self.assertEqual(chart.masks[1],bytes(24)+bytes([128]))
        self.assertEqual(int.from_bytes(Chart(('#.',)).masks[0],'little'),1<<99)

    def test_bounds(self):
        for lines in [(),('.',),('..','...'),('#'*201,),('..',)*1025,('0x',)]:
            with self.assertRaises(ValueError):Chart(lines)

    def test_wrap(self):
        chart=sample('Diamonds',200,1024)
        self.assertEqual(run(Local(),chart),chart.masks)

    def test_save(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'test.stitch'
            c=sample()
            c.save(p)
            self.assertEqual(c,Chart.read(p))

    def test_png(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'test.png'
            im=Image.new('RGBA',(2,1),(0,0,0,0))
            im.putpixel((0,0),(0,0,0,255))
            im.save(p)
            self.assertEqual(Chart.read(p).lines,('#.',))

    def test_rejections(self):
        self.assertEqual(crc(b'123456789'),b'\xa1')
        for bad in [b'\x04',b'\x05\0\0',b'q\0\0']:
            with self.assertRaises(ValueError):Local().exchange(bad)
        for bad in [bytes(30),checked(bytes([66,1,0,1])+bytes(25)),
                    checked(bytes([66,0,0,1,1])+bytes(24))]:
            sim=Local()
            for pkt in [b'\x03',checked(b'\x05\0'),b'p',checked(bytes([1,20,40,0])),b'p']:
                sim.exchange(pkt)
            with self.assertRaises(ValueError):sim.exchange(bad)

    def test_corruption(self):
        class Fault(Local):
            def exchange(self,p):
                result=super().exchange(p)
                return result[:-1]+bytes([result[-1]^1]) if p[0]==113 else result
        with self.assertRaises(ValueError):run(Fault(),sample())

if __name__=='__main__':unittest.main()

