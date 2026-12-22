"""Observe cached boot snapshot on the previously identified V30 board."""
import socket, time, sys
from v30_verify import validate

def decode(packet):
    _,when,address,ack,raw=packet
    print('Sample time (ms)',when,'address 0x'+address,'ACK',ack,'frame',raw)
    if address!='20' or ack!='1':
        raise SystemExit('No confirmed response at 0x20')
    r=bytes.fromhex(raw)
    if len(r)!=13 or r[:3]!=bytes.fromhex('f50120') or not r[12]&1:
        raise SystemExit('Configuration unavailable')
    for name,v in zip('IODIRA IODIRB IOCON GPINTENA GPINTENB GPPUA GPPUB'.split(),r[3:10]):
        print(name,f'0x{v:02X}')
    if r[12]!=3 or r[3:8]!=bytes.fromhex('ffff000000'):
        raise SystemExit('GPIO read skipped or failed')
    print('GPIOA GPIOB',r[10:12].hex(), 'snapshot only')

if __name__=='__main__':
    ip=sys.argv[1]
    _,digest=validate()
    with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as s:
        s.bind(('',49106))
        s.settimeout(3)
        end=time.monotonic()+25
        verified=False
        while time.monotonic()<end:
            try: data,peer=s.recvfrom(512)
            except socket.timeout:continue
            if peer[0]!=ip:continue
            a=data.decode('ascii','ignore').split()
            if len(a)==6 and a[0]=='V30-STATUS-1':
                verified=a[3]==digest
                if verified:print('Running',a[2],a[1])
            if verified and len(a)==5 and a[0]=='V30-MCP-1':
                decode(a)
                break
        else:raise SystemExit('No matching boot report')

