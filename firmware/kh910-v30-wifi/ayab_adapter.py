"""Serial-like adapter for AYAB Desktop 1.0.0 Communication(serial=...).
Simulation only. No COM driver or physical control path.
"""
import sliplib
from pattern_link import index,expect

class SimSerial:
    def __init__(self,link):
        self.link=link
        self.is_open=True
        self.rx=bytearray()
        self.slip=sliplib.Driver()
        self.masks=[]
        self.verified=0

    @property
    def in_waiting(self):return len(self.rx)

    def read(self,n=1):
        out=bytes(self.rx[:n])
        del self.rx[:n]
        return out

    def close(self):
        self.is_open=False
        self.link.close()

    def write(self,raw):
        if not self.is_open:raise OSError('Closed')
        for packet in self.slip.receive(bytes(raw)):
            if not packet or packet[0] not in (3,5,1,66,12):
                raise ValueError('Unsupported simulator command')
            if packet[0]==3:
                self.masks=[]
                self.verified=0
            if packet[0]==66:
                if len(packet)!=30 or packet[2]!=0:
                    raise ValueError('Only 200-bit, color-index 0 masks are supported')
                self.masks.append(packet[4:29])
            reply=self.link.exchange(packet)
            if reply[:1]==b'\xf2':
                expect(reply,b'\xf2'+index(len(self.masks)))
                for i,row in enumerate(self.masks):
                    result=self.link.exchange(b'q'+index(i))
                    expect(result,b'\xf1'+index(i)+bytes([1-i%2,int.from_bytes(row,'little').bit_count(),i+1==len(self.masks)])+row)
                    self.verified+=1
                continue
            self.rx.extend(self.slip.send(reply))
            if packet[0] in (1,5):
                self.rx.extend(self.slip.send(self.link.exchange(b'p')))
        return len(raw)

