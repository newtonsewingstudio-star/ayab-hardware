from pathlib import Path
import hashlib,socket,sys,time,espota
root=Path(__file__).resolve().parent
def check(file):
 pw=(root/'work/ota-password.txt').read_text().strip()
 data=Path(file).read_bytes()
 if not (1024<len(data)<=0x1d0000 and data[0]==233 and data[3]>>4==2 and data[12:14]==b'\x09\x00' and data[23]==1 and hashlib.sha256(data[:-32]).digest()==data[-32:] and hashlib.sha256(pw.encode()).hexdigest().encode() in data and b'AYAB-V30-0000' in data):
  raise ValueError('Wrong firmware, password or image format')
 return pw
def find():
 with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as s:
  s.bind(('',49106))
  end=time.monotonic()+15
  while time.monotonic()<end:
   s.settimeout(max(.1,end-time.monotonic()))
   data,addr=s.recvfrom(512)
   if data.startswith(b'AYAB-V30-0000 '):return addr[0]
 raise TimeoutError('Board not found')
if __name__=='__main__':
 f=Path(sys.argv[1]) if len(sys.argv)>1 else root/'.pio/build/esp32s3_usb/firmware.bin'
 pw=check(f)
 print('Verified image',f.stat().st_size)
 if '--send' in sys.argv:
  ip=find()
  print('Found AYAB at',ip)
  sys.exit(espota.main(['-i',ip,'-P','49108','-a',pw,'-f',str(f)]))
