"""One-shot bench sender. Only the selected board IP is accepted."""
import hashlib,struct,socket,time,sys,ipaddress
from signing import load,root,ec,ser
from cryptography.hazmat.primitives import hashes
build=root/'work/usb/esp32s3_usb'
magic=b'AYABV30\x01'
def image():
 data=(build/'firmware.bin').read_bytes()
 key=load()
 pub=key.public_key().public_bytes(ser.Encoding.DER,ser.PublicFormat.SubjectPublicKeyInfo)
 if not (1024<len(data)<=0x1d0000 and data[0]==233 and data[3]>>4==2 and data[12:14]==b'\x09\x00' and data[23]==1 and hashlib.sha256(data[:-32]).digest()==data[-32:] and pub in data and b'bench-no-io' in data and b'ayab-client' in data):
  raise ValueError('Invalid image, wrong board or wrong signing key')
 return data,key
def envelope(data,key,challenge):
 if len(challenge)!=40 or challenge[:8]!=magic:raise ValueError('Wrong protocol')
 meta=struct.pack('<I',len(data))+hashlib.sha256(data).digest()
 sig=key.sign(challenge+meta,ec.ECDSA(hashes.SHA256()))
 return meta+bytes([len(sig)])+sig
def read(s,n):
 buf=b''
 while len(buf)<n:
  part=s.recv(n-len(buf))
  if not part:raise EOFError()
  buf+=part
 return buf
def offer(s,data,key,expected_slot=None,slots=None):
 hello=read(s,73)
 if hello[:8]!=magic or hello[40] not in (16,17):raise ValueError('Unknown client')
 if slots is not None:slots.append(hello[40])
 if expected_slot is not None and (hello[40]!=expected_slot or hello[41:]!=data[-32:]):
  raise RuntimeError('Reboot reported unexpected slot or image. No automatic retry.')
 if hello[41:]==data[-32:]:return 'current'
 s.sendall(envelope(data,key,hello[:40])+data)
 if read(s,2)!=b'OK':raise ValueError('No confirmation')
 return 'staged'
def main(target):
 ip=ipaddress.IPv4Address(target)
 if not ip.is_private or ip.is_loopback or ip.is_unspecified:raise ValueError('Use the board LAN address')
 data,key=image()
 with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as route:
  route.connect((target,49106));local=route.getsockname()[0]
 with socket.socket() as listener:
  listener.bind((local,49107));listener.listen(2)
  print('Waiting for',target,'on',local,flush=True)
  expected=None
  end=time.monotonic()+150
  while time.monotonic()<end:
   listener.settimeout(max(1,end-time.monotonic()))
   s,addr=listener.accept()
   with s:
    if addr[0]!=target:continue
    s.settimeout(100)
    slots=[]
    result=offer(s,data,key,expected,slots)
    print('Reported slot',slots[0]-16,flush=True)
    if result=='current':
     print('Reboot confirmed in alternate slot' if expected else 'Already current, no replacement');return
    expected=slots[0]^1
    print('Staged. Waiting for reboot.',flush=True)
  raise TimeoutError('Reboot unconfirmed')
if __name__=='__main__':main(sys.argv[1])
