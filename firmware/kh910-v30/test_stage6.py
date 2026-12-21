"""Synthetic SLIP responses only. No serial port opened."""
from unittest.mock import patch
from stage6 import button, inspect

class Fake:
    def __init__(self,*responses):
        self.responses=iter(responses)
    def write(self,frame):
        self.data=next(self.responses)
        assert frame==bytes([192,self.data[0]-1,192])
    def read(self):
        return b'\xc0'
    def read_until(self,*args):
        return self.data.replace(b'\xdb',b'\xdb\xdd').replace(b'\xc0',b'\xdb\xdc')+b'\xc0'

def test():
    ack=bytes.fromhex("f12001")
    regs=bytes.fromhex("f50120ffff0000000000c0db03")
    inspect(Fake(ack,regs))
    for fake in (Fake(ack[:-1]+b'\0'),Fake(ack,regs[:-1]+b'\x01')):
        try:
            inspect(fake)
        except RuntimeError:
            continue
        raise AssertionError("Accepted incomplete read")
    with patch("stage6.time.sleep"):
        button(Fake(*(b'\xf3\x01'+bytes(6)+bytes([v]) for v in [8,8,8,0,8,0,0,0,8,8,8])))
    print("PASS synthetic register reads, failed ACK, incomplete snapshot and USER bounce")

if __name__=="__main__":
    test()
