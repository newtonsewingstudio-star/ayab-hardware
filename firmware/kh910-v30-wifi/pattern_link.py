"""V30 simulation transport. Authenticated SLIP, no machine commands."""
import hashlib, hmac, ipaddress, socket, struct, time
from pathlib import Path
import sliplib

ROOT=Path(__file__).resolve().parent
PORT=49110

def crc(data):
    v=0
    for b in data:
        v^=b
        for _ in range(8):
            v=(v>>1)^(140 if v&1 else 0)
    return bytes([v])

def checked(data):return data+crc(data)
def index(i):return struct.pack('<H',i)

def discover():
    with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as s:
        try:s.bind(('',49106))
        except OSError:raise OSError('Close the carriage monitor or enter the board IP.')
        end=time.monotonic()+6
        while time.monotonic()<end:
            s.settimeout(max(.1,end-time.monotonic()))
            try:data,addr=s.recvfrom(512)
            except TimeoutError:break
            if data.startswith(b'AYAB-V30-0000 '):return addr[0]
    raise TimeoutError('No V30 telemetry. Check power and Wi-Fi or enter the board IP.')

class Link:
    def __init__(self,ip='',key=None):
        self.ip=ip.strip() or discover()
        addr=ipaddress.IPv4Address(self.ip)
        if addr.is_loopback or addr.is_unspecified or addr.is_multicast or not addr.is_private:
            raise ValueError('Use a local board IP')
        self.key=key if key is not None else (ROOT/'work/simulation.key').read_bytes()
        if len(self.key)!=32:raise ValueError('Wrong key length')
        self.seq=0
        self.driver=sliplib.Driver()
        self.sock=socket.create_connection((self.ip,PORT),timeout=5)
        try:
            self.sock.setsockopt(socket.IPPROTO_TCP,socket.TCP_NODELAY,1)
            self.nonce=b''
            while len(self.nonce)<32:
                self.nonce+=self.receive(32-len(self.nonce))
        except Exception:
            self.close()
            raise

    def close(self):self.sock.close()

    def receive(self,n):
        b=self.sock.recv(n)
        if not b:raise ConnectionError('Session closed. Check the board and the private pattern key.')
        return b

    def tag(self,side,msg):
        return hmac.digest(self.key,self.nonce+side+struct.pack('<I',self.seq)+msg,'sha256')

    def exchange(self,msg):
        if not 1<=len(msg)<=64:raise ValueError('Invalid packet length')
        self.sock.sendall(self.driver.send(msg+self.tag(b'C',msg)))
        size=0
        end=time.monotonic()+5
        while time.monotonic()<end:
            part=self.receive(256)
            size+=len(part)
            if size>196:raise ValueError('Oversized reply')
            frames=self.driver.receive(part)
            if not frames:continue
            if len(frames)!=1 or not 33<=len(frames[0])<=96:raise ValueError('Bad reply')
            data,tag=frames[0][:-32],frames[0][-32:]
            if not hmac.compare_digest(self.tag(b'S',data),tag):
                raise ValueError('Board authentication failed')
            self.seq+=1
            if data[0]==0xee:raise ValueError('Board rejected frame '+data.hex())
            return data
        raise TimeoutError('Board stalled')

class Local:
    """Software-only emulator of the transfer endpoint for offline previews."""
    ip='Local simulation'
    def __init__(self):
        self.phase='info'
        self.rows=[]
        self.cursor=0

    def close(self):pass

    def exchange(self,p):
        if p==b'\x0c':
            self.__init__()
            return b'\xcc\0'
        if self.phase=='info' and p==b'\x03':
            self.phase='init'
            return b'\xc3\x06\x01\0\0'+b'v30-sim-only'.ljust(17,b'\0')
        if self.phase=='init' and p==checked(b'\x05\0'):
            self.phase='state'
            return b'\xc5\0'
        if self.phase=='state' and p==b'p':
            self.phase='start'
            return bytes([132]+[0]*8+[1])
        if self.phase=='start' and len(p)==5 and p[0]==1 and p[1]<p[2]<200 and p[3]<4 and crc(p)==b'\0':
            self.allowed=((1<<(p[2]-p[1]+1))-1)<<p[1]
            self.phase='request'
            return b'\xc1\0'
        if self.phase=='request' and p==b'p':
            self.phase='load'
            return b'\x82\0'
        if self.phase=='load' and len(p)==30 and p[:3]==bytes([66,len(self.rows)%256,0]) and p[3]<2 and crc(p)==b'\0':
            value=int.from_bytes(p[4:29],'little')
            if value & ~self.allowed or len(self.rows)>=1024:raise ValueError('Outside simulation limits')
            self.rows.append(value)
            if p[3]:
                self.phase='play'
                return b'\xf2'+index(len(self.rows))
            if len(self.rows)==1024:raise ValueError('Missing final flag')
            return bytes([130,len(self.rows)%256])
        if self.phase=='play' and p==b'q'+index(self.cursor):
            i=self.cursor
            self.cursor+=1
            last=self.cursor==len(self.rows)
            if last:self.phase='done'
            v=self.rows[i]
            return b'\xf1'+index(i)+bytes([1-i%2,v.bit_count(),last])+v.to_bytes(25,'little')
        raise ValueError('Invalid simulation sequence')

def expect(reply,wanted):
    if reply!=wanted:raise ValueError('Unexpected response to simulation request')

def run(link,chart,report=lambda *a:None,track=None):
    """AYAB Desktop 1.0.0 field order, one mask per pass. Return verified masks."""
    masks=chart.masks
    tx=link.exchange
    try:
        info=tx(b'\x03')
        if len(info)!=22 or info[:2]!=b'\xc3\x06' or info[5:].rstrip(b'\0') not in (b'v30-sim-only',b'v31-sim-only',b'v32-sim-only'):
            raise ValueError('Expected V30 simulation endpoint')
        if track and not info[5:].startswith((b'v31-sim-only',b'v32-sim-only')):
            raise ValueError('Carriage rehearsal requires V31. V30 supports verification only.')
        expect(tx(checked(b'\x05\0')),b'\xc5\0')
        state=tx(b'p')
        if len(state)!=10 or state[:2]!=b'\x84\0':raise ValueError('Simulator not ready')
        expect(tx(checked(bytes([1,chart.offset,chart.offset+chart.width-1,0]))),b'\xc1\0')
        req=tx(b'p')
        for i,row in enumerate(masks):
            expect(req,bytes([130,i%256]))
            req=tx(checked(bytes([66,i%256,0,i+1==len(masks)])+row))
            report('Sending',i+1)
        expect(req,b'\xf2'+index(len(masks)))
        result=[]
        for i,row in enumerate(masks):
            reply=tx(b'q'+index(i))
            expected=b'\xf1'+index(i)+bytes([1-i%2,int.from_bytes(row,'little').bit_count(),i+1==len(masks)])+row
            if reply!=expected:raise ValueError(f'Simulated pass {i+1} did not match')
            result.append(reply[6:])
            report('Checking',i+1)
        if track:track(tx)
        expect(tx(b'\x0c'),b'\xcc\0')
        return tuple(result)
    finally:link.close()

