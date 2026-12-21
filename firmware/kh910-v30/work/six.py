import os
import serial,serial.tools.list_ports,struct,time,sys
assert any(p.device==os.environ.get('AYAB_PORT','COM5') and (p.serial_number or '').lower()==os.environ['AYAB_SERIAL'].lower() for p in serial.tools.list_ports.comports())
with serial.Serial(os.environ.get('AYAB_PORT','COM5'),115200,timeout=1) as s:
 time.sleep(.4)
 s.reset_input_buffer()
 def ask(cmd):
  s.write(bytes([192,cmd,192]))
  assert s.read()==b'\xc0'
  raw=s.read_until(b'\xc0',65)
  assert raw.endswith(b'\xc0')
  r=raw[:-1].replace(b'\xdb\xdc',b'\xc0').replace(b'\xdb\xdd',b'\xdb')
  assert r[0]==cmd+1 or cmd==3
  return r
 assert ask(3)==bytes.fromhex('c306000003')+b'bench-no-io'+bytes(6)
 if 'bus' in sys.argv:
  a=ask(240)
  print(a.hex())
  assert a==bytes.fromhex('f12001')
  b=ask(244)
  print(b.hex())
  assert b[:10]==bytes.fromhex('f50120ffff0000000000') and b[12]==3
 else:
  prev=None
  for i in range(600 if 'button' in sys.argv else 5):
   r=ask(242)
   assert len(r)==9 and r[1]==1
   values=struct.unpack('<HHHB',r[2:])
   if 'button' not in sys.argv or prev!=values[-1]:print(i,values,flush=True)
   prev=values[-1]
   time.sleep(.05 if 'button' in sys.argv else .3)
