"""Persistent V31/V32 Wi-Fi installation and recovery. Default operation only checks the board."""
from pathlib import Path
import argparse,hashlib,subprocess,time,socket
from wifi_update import root,check,espota
from pattern_link import Link,expect
from verify_wifi import hear
from v30_verify import observe

OLD=root/'work/V30-frozen'
NEW=root/'V31/.pio/build/v31_wifi'
NEW32=root/'V32/.pio/build/v32_wifi'
HASH32='2e93fc791c08a1be06d072405abb1118752fa1cb947d544b343c5efd94cfb9f5'
HASH30='d707f4ebb058ccddf6290a2c7047cea77a48b8db440875f30680c380cfe47060'
HASH31='a2902977f93646bfe9d0db5c6ecd884d90c9658278c042af704d805e5d5994b4'
def verified(folder,want):
    f=folder/'firmware.bin'
    pw=check(f)
    data=f.read_bytes()
    if hashlib.sha256(data).hexdigest()!=want or data[2]!=2:raise ValueError('Unexpected firmware image')
    if hashlib.sha256((folder/'partitions.bin').read_bytes()).hexdigest()!='9ad8fae710174ee706accec9fa6b9254e018ba4e6753486f9cde1ed5dc2fa9dd':
        raise ValueError('Partition mismatch')
    return data[-32:].hex(),pw

def board(ip,old,new,d32):
    with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as sock:
        sock.bind(('',49106));sock.settimeout(2)
        end=time.monotonic()+8
        while time.monotonic()<end:
            data,peer=sock.recvfrom(512)
            a=data.decode('ascii','ignore').split()
            if peer[0]!=ip or len(a)!=6 or a[0]!='V30-STATUS-1':continue
            if a[2:4]==['ota_0',old]:version=30
            elif a[2:4]==['ota_1',new]:version=31
            elif a[2:4]==['ota_1',d32]:version=32
            else:raise ValueError('Unknown slot or build. Stopping.')
            break
        else:raise TimeoutError('No boot status')
    link=Link(ip)
    try:
        info=link.exchange(b'\x03')
        if len(info)!=22 or info[:2]!=b'\xc3\x06' or info[5:].rstrip(b'\0')!=f'v{version}-sim-only'.encode():raise ValueError('Unexpected endpoint')
        if version>=31 and info[4]!=3:raise ValueError('Boot or recovery slot not confirmed.')
        mac=subprocess.check_output(['powershell.exe','-NoProfile','-Command',f'(Get-NetNeighbor -IPAddress {ip}).LinkLayerAddress'],text=True)
        if mac.strip().upper()!='PRIVATE-MAC-REQUIRED':raise ValueError('Original Rev B neighbor required')
        print('Authenticated Rev B',ip,'V'+str(version),a[2], 'Default boot confirmed, V30 recovery verified' if version>=31 else 'V30 stable image',flush=True)
        return version,link
    except BaseException:
        link.close();raise

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('action',choices=['check','install32','install','restart','return-v30','files'],nargs='?',default='check')
    action=parser.parse_args().action
    old,pw=verified(OLD,HASH30)
    new,_=verified(NEW,HASH31)
    d32,_=verified(NEW32,HASH32)
    print('Verified all three images and partition tables',flush=True)
    if action=='files':return
    ip,up=hear(10)
    version,link=board(ip,old,new,d32)
    try:
        if action=='check':return
        if action=='return-v30':
            if version==30:return
            expect(link.exchange(b'\x75'),b'\xf5\0')
        elif action=='restart':
            if version<31:raise ValueError('Restart test requires V31 or V32')
            expect(link.exchange(b'\x76'),b'\xf6\0')
        elif version!=30 or up<30000:raise ValueError('Installation requires stable V30 in slot 0')
    finally:link.close()
    expected={'return-v30':30,'install':31,'install32':32,'restart':version}[action]
    if action in ('install','install32'):
        folder=NEW32 if expected==32 else NEW
        if espota.main(['-i',ip,'-P','49108','-a',pw,'-f',str(folder/'firmware.bin')]):raise SystemExit('OTA failed. Check status before retrying.')
    if action=='restart':
        end=time.monotonic()+40
        while time.monotonic()<end:
            _,uptime=hear(12,ip)
            if uptime<up:
                print('Restart verified, uptime ms',up,'to',uptime,flush=True)
                break
        else:raise TimeoutError('No confirmed restart')
    observe(ip,{30:old,31:new,32:d32}[expected],60)
    version,link=board(ip,old,new,d32)
    link.close()
    if version!=expected:raise ValueError('Reboot mismatch')
if __name__=='__main__':main()

