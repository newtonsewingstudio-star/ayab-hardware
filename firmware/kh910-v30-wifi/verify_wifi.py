import socket,time,sys
from pathlib import Path
from wifi_update import check,espota,root
def hear(seconds,expected=None):
 end=time.monotonic()+seconds
 with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as s:
  s.bind(('',49106))
  while time.monotonic()<end:
   s.settimeout(max(.1,end-time.monotonic()))
   try: data,addr=s.recvfrom(512)
   except socket.timeout:break
   fields=data.split()
   if len(fields)==9 and fields[0]==b'AYAB-V30-0000' and fields[1].isdigit() and (not expected or addr[0]==expected):
    return addr[0],int(fields[1])
 raise SystemExit('No AYAB telemetry received')
if __name__=='__main__':
 f=root/'firmware.bin'
 pw=check(f)
 print('Listening for AYAB...')
 ip,up=hear(15)
 print('AYAB',ip,'uptime ms',up)
 if '--send' not in sys.argv:sys.exit()
 if up<30000:time.sleep((30000-up)/1000)
 start=time.monotonic()
 if espota.main(['-i',ip,'-P','49108','-a',pw,'-f',str(f)]):raise SystemExit('Upload failed')
 print('Waiting for reboot...')
 for _ in range(12):
  addr,new=hear(40,ip)
  if new<(time.monotonic()-start)*1000+1000:
   print('PASS - wireless transfer and reboot confirmed',addr,new)
   break
 else:raise SystemExit('Reboot not confirmed')
