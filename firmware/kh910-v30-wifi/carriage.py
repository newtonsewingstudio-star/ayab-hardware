"""Passive KH910 motion telemetry, replay and analysis. No device commands."""
import csv
import hashlib
import socket
import time
from collections import deque
from pathlib import Path

ROOT = Path(__file__).resolve().parent
WORK = ROOT / 'work'
FIELDS = 'ms epoch plus minus invalid belt abp left leftMin leftMax right rightMin rightMax samples maxGapMs kl kEdges lEdges'.split()
COUNTERS = 'plus minus invalid belt kEdges lEdges samples'.split()

def decode(values):
    if len(values) != len(FIELDS) or not all(v and v.isascii() and v.isdigit() and len(v)<=10 for v in values):
        return None
    r = dict(zip(FIELDS, map(int,values)))
    if max(r.values())>4294967295 or r['kl']>3 or r['abp']>7 or not r['samples']:
        return None
    for side in ('left','right'):
        if not 0 <= r[side+'Min'] <= r[side] <= r[side+'Max'] <= 4095:
            return None
    return r

class Receiver:
    def __init__(self):
        data = (ROOT/'.pio/build/esp32s3_usb/firmware.bin').read_bytes()
        if data[-32:] != hashlib.sha256(data[:-32]).digest() or b'V30-MOTION-1' not in data:
            raise ValueError('Local motion image is missing or invalid')
        self.digest = data[-32:].hex()
        self.ip = ''
        self.until = 0
        self.sock = socket.socket(socket.AF_INET,socket.SOCK_DGRAM)
        try:
            self.sock.bind(('',49106))
            self.sock.setblocking(False)
        except OSError:
            self.sock.close()
            raise

    def poll(self):
        for _ in range(100):
            try:
                data, peer = self.sock.recvfrom(2048)
            except BlockingIOError:
                return
            now = time.monotonic()
            a = data.decode('ascii','replace').split()
            if now < self.until and peer[0] != self.ip:
                continue
            if len(a)==6 and a[0]=='V30-STATUS-1':
                if a[3]==self.digest and a[2] in ('ota_0','ota_1'):
                    self.ip, self.until = peer[0], now+3
                else:
                    self.until=0
            elif now<self.until and a[:1]==['V30-MOTION-1']:
                row = decode(a[1:])
                if row:
                    yield row

    def close(self):
        self.sock.close()

class Motion:
    def __init__(self):
        self.prev = None
        self.trace = deque(maxlen=151)
        self.turns = self.gaps = self.sign = self.mixed = self.total = 0
        self.direction = 'Waiting'

    def put(self,r):
        old = self.prev
        if old and r['ms']<=old['ms'] and old['ms']-r['ms']<1500 and r['epoch']<=old['epoch']:
            return False
        if old and (old['epoch']!=r['epoch'] or r['ms']<old['ms'] or
                    any(r[k]<old[k] for k in COUNTERS)):
            self.__init__()
            old=None
        if old:
            dt=r['ms']-old['ms']
            if dt>350:
                self.gaps+=1
            p,n=r['plus']-old['plus'],r['minus']-old['minus']
            if p and n:
                self.mixed+=1
                self.direction='Mixed'
            elif p or n:
                sign=1 if p else -1
                if self.sign and self.sign!=sign:
                    self.turns+=1
                self.sign=sign
                self.direction='Positive' if p else 'Negative'
            else:
                self.direction='Still'
        self.prev=r
        self.total+=1
        self.trace.append(r)
        return True

class Recorder:
    def __init__(self):
        WORK.mkdir(exist_ok=True)
        self.path=WORK/('pass-'+time.strftime('%Y%m%d-%H%M%S')+f'-{time.time_ns()%1000000:06d}.csv')
        self.f=self.path.open('x',newline='')
        self.w=csv.DictWriter(self.f,fieldnames=FIELDS)
        self.w.writeheader()
        self.count=0

    def add(self,r):
        self.w.writerow(r)
        self.f.flush()
        self.count+=1

    def close(self):
        self.f.close()

def replay(path):
    with open(path,newline='',encoding='utf-8-sig') as f:
        rows=csv.reader(f)
        if next(rows,None)!=FIELDS:
            raise ValueError('Choose a V30 motion CSV')
        found=False
        for line,values in enumerate(rows,2):
            r=decode(values)
            if not r:
                raise ValueError(f'Invalid motion data on row {line}')
            found=True
            yield r
        if not found:
            raise ValueError('The recording contains no motion reports')

def demo():
    lo,hi=4095,0
    for i in range(101):
        p=min(40,max(0,i-5))*10
        n=min(40,max(0,i-55))*10
        left=3000 if p-n<25 else 380
        lo,hi=min(lo,left),max(hi,left)
        k=int(i>=43)+int(i>=57)
        l=int(i>=44)+int(i>=56)
        belt=(p+n)//20
        yield dict(zip(FIELDS,[i*200,0,p,n,0,belt,4*(belt%2),left,lo,hi,
                               0,0,0,1+i*180,3,3-(k%2)-2*(l%2),k,l]))

