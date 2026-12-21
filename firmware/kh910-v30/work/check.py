import os
import serial,time,serial.tools.list_ports
def crc(data):
 c=0
 for x in data:
  c^=x
  for _ in range(8): c=(c>>1)^(140 if c&1 else 0)
 return bytes([c])
def frame(p):
 return b'\xc0'+p.replace(b'\xdb',b'\xdb\xdd').replace(b'\xc0',b'\xdb\xdc')+b'\xc0'
for _ in range(20):
 if any(p.device==os.environ.get('AYAB_PORT','COM5') and (p.serial_number or '').lower()==os.environ['AYAB_SERIAL'].lower() for p in serial.tools.list_ports.comports()):break
 time.sleep(.5)
else:raise RuntimeError('board unavailable')
with serial.Serial(os.environ.get('AYAB_PORT','COM5'),115200,timeout=2) as s:
 time.sleep(1)
 s.reset_input_buffer()
 def check(req,res):
  s.write(frame(req))
  r=s.read(len(frame(res)))
  print(req.hex(),r.hex(),r)
  assert r==frame(res)
 info=bytes.fromhex('c306000003')+b'bench-no-io'+bytes(6)
 check(b'\x03',info)
 for cmd,reply in [('0500','c5ef'),('0100c700','c1ef')]:
  p=bytes.fromhex(cmd)
  check(p+crc(p),bytes.fromhex(reply))
 check(b'\x04',bytes.fromhex('c4ef'))
 check(b'\x03',info)
