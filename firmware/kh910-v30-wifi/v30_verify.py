"""Send only to the original Rev B after matching telemetry and the LAN neighbor."""
import socket, time, sys, subprocess, struct, hashlib
from wifi_update import check, espota, root
from verify_wifi import hear
build=root/'.pio/build/esp32s3_usb'
f=build/'firmware.bin'
def validate():
    password=check(f)
    data=f.read_bytes()
    table=(build/'partitions.bin').read_bytes()
    layout=[struct.unpack_from('<HBBII',table,32*i) for i in range(4)]
    if layout!=[(0x50aa,1,2,0x9000,0x5000),(0x50aa,1,0,0x5e000,8192),(0x50aa,0,16,0x60000,0x1d0000),(0x50aa,0,17,0x230000,0x1d0000)]:
        raise ValueError('Partition mismatch')
    if data[2]!=2 or any(x not in data for x in [b'bench-no-io',b'V30-STATUS-1',b'ayab-client']):
        raise ValueError('Expected DIO bench firmware')
    print('4MB DIO, two OTA slots, expected digest',data[-32:].hex(),flush=True)
    return password,data[-32:].hex()

def observe(ip,digest,seconds):
    with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as s:
        s.bind(('',49106))
        s.settimeout(2)
        end=time.monotonic()+seconds
        last=None
        matched=0
        raw=False
        while time.monotonic()<end:
            try: data,addr=s.recvfrom(512)
            except socket.timeout:continue
            if addr[0]!=ip:continue
            a=data.decode('ascii','ignore').split()
            if len(a)==9 and a[0]=='AYAB-V30-0000' and all(x.isdigit() for x in a[1:]):
                if not raw: print('Raw telemetry',a[1:],flush=True)
                raw=True
            if len(a)!=6 or a[0]!='V30-STATUS-1' or a[3]!=digest or a[2] not in ('ota_0','ota_1'):continue
            if last!=a[4:]:
                print('Verified image',a[2],'uptime ms',a[1],'press/release',a[4:],flush=True)
                last=a[4:]
            matched+=1
            if matched>=3 and raw and '--monitor' not in sys.argv:return
        if matched<3 or not raw:raise SystemExit('Missing matching image status or telemetry')

if __name__=='__main__':
    pw,digest=validate()
    if '--send' not in sys.argv and '--monitor' not in sys.argv:sys.exit()
    ip,up=hear(15)
    mac=subprocess.check_output(['powershell.exe','-NoProfile','-Command',f'(Get-NetNeighbor -IPAddress {ip}).LinkLayerAddress'],text=True)
    if mac.strip().upper()!='PRIVATE-MAC-REQUIRED':raise SystemExit('Unexpected neighbor')
    print('Original board',ip,up,flush=True)
    if '--send' in sys.argv:
        if up<30000:raise SystemExit('Wait for stable boot')
        rc=espota.main(['-i',ip,'-P','49108','-a',pw,'-f',str(f)])
        print('OTA sender result',rc,flush=True)
    observe(ip,digest,60)

