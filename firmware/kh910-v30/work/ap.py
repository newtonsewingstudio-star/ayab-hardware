import os
import serial,serial.tools.list_ports,time,re
assert any(p.device==os.environ.get('AYAB_PORT','COM5') and (p.serial_number or '').lower()==os.environ['AYAB_SERIAL'].lower() for p in serial.tools.list_ports.comports())
with serial.Serial(os.environ.get('AYAB_PORT','COM5'),115200,timeout=3) as s:
 time.sleep(.5)
 s.reset_input_buffer()
 s.write(bytes([192,224,192]))
 assert s.read()==bytes([192])
 r=s.read_until(bytes([192]),120)
 print(r)
 assert re.fullmatch(rb'AP=1 IP=192\.168\.4\.1 clients=\d+ hits=\d+ key=[0-9a-f]{16}\xc0',r)
