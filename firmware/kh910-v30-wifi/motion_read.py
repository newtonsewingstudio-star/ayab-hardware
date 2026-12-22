"""Save raw motion reports from the selected bench board without sending commands."""
import argparse, csv, socket, time
from v30_verify import validate, root

fields='ms epoch plus minus invalid belt abp left leftMin leftMax right rightMin rightMax samples maxGapMs kl kEdges lEdges'.split()

def parse(a):
    if len(a)!=19 or a[0]!='V30-MOTION-1' or not all(v.isdecimal() for v in a[1:]):return
    r=dict(zip(fields,map(int,a[1:])))
    if r['kl']>3 or r['abp']>7 or not r['samples']:return
    for side in ('left','right'):
        if not 0<=r[side+'Min']<=r[side]<=r[side+'Max']<=4095:return
    return r

def capture(ip,seconds):
    _,digest=validate()
    path=root/'work'/time.strftime('motion-%Y%m%d-%H%M%S.csv')
    with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as s,path.open('x',newline='') as f:
        s.bind(('',49106))
        s.settimeout(1)
        w=csv.DictWriter(f,fieldnames=fields)
        w.writeheader()
        end=time.monotonic()+seconds
        verified=0
        count=0
        while time.monotonic()<end:
            try:data,peer=s.recvfrom(512)
            except socket.timeout:continue
            if peer[0]!=ip:continue
            a=data.decode('ascii','replace').split()
            if len(a)==6 and a[0]=='V30-STATUS-1':
                verified=time.monotonic()+3 if a[3]==digest else 0
            if time.monotonic()>verified:continue
            r=parse(a)
            if not r:continue
            count+=1
            w.writerow(r)
            if count%5==1:
                f.flush()
                print(r,'net',r['plus']-r['minus'],flush=True)
        if not count:raise SystemExit('No verified motion telemetry')
        print(count,'reports in',path)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('ip')
    p.add_argument('--seconds',type=int,default=120)
    args=p.parse_args()
    capture(args.ip,args.seconds)

