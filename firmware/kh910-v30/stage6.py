"""Read-only Stage 6 checks on the original native USB device."""
import os, sys, time, subprocess
from serial.tools.list_ports import comports
import serial

def identify():
    ports = [p for p in comports() if p.vid==0x303a and
             (p.serial_number or '').replace(':','').lower()=='1c2904cb0bfc']
    if len(ports)!=1:
        raise SystemExit("Expected one original V30 USB serial 1C:29:04:CB:0B:FC")
    p=ports[0]
    os.environ.update(AYAB_PORT=p.device,AYAB_SERIAL=p.serial_number)
    print(p.device,p.serial_number,flush=True)
    return p.device

def ask(s,cmd):
    s.write(bytes([192,cmd,192]))
    if s.read()!=b'\xc0':
        raise RuntimeError('SLIP timeout or unexpected data')
    raw=s.read_until(b'\xc0',65)
    r=raw[:-1].replace(b'\xdb\xdc',b'\xc0').replace(b'\xdb\xdd',b'\xdb')
    if not raw.endswith(b'\xc0') or not r or r[0]!=cmd+1:
        raise RuntimeError('Invalid SLIP frame')
    return r

def inspect(s):
    if ask(s,240)!=bytes.fromhex('f12001'):
        raise RuntimeError('No ACK at 0x20')
    r=ask(s,244)
    if len(r)!=13 or r[:3]!=bytes.fromhex('f50120') or not r[12]&1:
        raise RuntimeError('Register read failed')
    for name,val in zip('IODIRA IODIRB IOCON GPINTENA GPINTENB GPPUA GPPUB'.split(),r[3:10]):
        print(name,hex(val))
    if r[12]!=3 or r[3:5]!=b'\xff\xff' or r[5]&128:
        raise RuntimeError('Cannot confirm 16 inputs in BANK=0')
    for name,val in zip('AB',r[10:12]):
        print(' '.join(f'GP{name}{i}={(val>>i)&1}' for i in range(8)))
    print('Snapshot only. Individual channel transitions unverified.')

def button(s):
    end=time.monotonic()+60
    sequence=[1,0,1]
    count=0
    while time.monotonic()<end:
        r=ask(s,242)
        if len(r)!=9 or r[1]!=1:
            raise RuntimeError('Invalid snapshot')
        value=(r[8]>>3)&1
        count=count+1 if value==sequence[0] else 0
        if count==3:
            print('USER',sequence.pop(0),flush=True)
            count=0
            if not sequence:
                return
        time.sleep(.04)
    raise TimeoutError('No complete stable release-press-release sequence')

if __name__=='__main__':
    port=identify()
    if sys.argv[1:]==['install']:
        subprocess.run([sys.executable,'install_usb.py','--install'],check=True)
    elif sys.argv[1:]==['status']:
        subprocess.run([sys.executable,'work/client.py','status'],check=True)
    elif sys.argv[1:] in (['bus'],['button']):
        with serial.Serial(port,115200,timeout=2) as s:
            time.sleep(.4)
            s.reset_input_buffer()
            (inspect if sys.argv[1]=='bus' else button)(s)
    else:
        raise SystemExit('Choose status, install, bus or button')
