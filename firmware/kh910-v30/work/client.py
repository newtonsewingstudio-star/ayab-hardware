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
import socket,sys,tkinter as tk
from tkinter import ttk
def device():
 assert any(p.device==os.environ.get('AYAB_PORT','COM5') and (p.serial_number or '').lower()==os.environ['AYAB_SERIAL'].lower() for p in serial.tools.list_ports.comports())
 s=serial.Serial(os.environ.get('AYAB_PORT','COM5'),115200,timeout=2)
 time.sleep(.35)
 s.reset_input_buffer()
 return s
def ask(s,p):
 s.write(frame(p))
 if s.read()!=b'\xc0':raise ValueError()
 raw=s.read_until(b'\xc0',65)
 if not raw.endswith(b'\xc0'):raise ValueError()
 return raw[:-1].replace(b'\xdb\xdc',b'\xc0').replace(b'\xdb\xdd',b'\xdb')
def status(s):
 r=ask(s,b'\xe0')
 assert len(r)==10 and r[:2]==b'\xe1\x01' and r[3]==1
 return r[2],socket.inet_ntoa(r[4:8]),r[8]
if 'status' in sys.argv:
 with device() as s:print('STA only',status(s))
 sys.exit()
root=tk.Tk()
root.title('AYAB V30 | Wi-Fi setup')
root.attributes('-topmost',True)
f=ttk.Frame(root,padding=24);f.pack()
def label(t):ttk.Label(f,text=t).pack(anchor='w',pady=5)
label('Connect AYAB to your home Wi-Fi (2.4 GHz)')
label('Network name')
ssid=ttk.Entry(f,width=45);ssid.pack();ssid.focus_set()
label('Wi-Fi password')
pw=ttk.Entry(f,show='*',width=45);pw.pack()
label('Sent over USB and saved on the board after connection.\nUse a trusted network. Machine outputs remain disabled.')
msg=tk.StringVar(value='Leave USB connected during setup.')
ttk.Label(f,textvariable=msg,wraplength=380).pack(pady=10)
def setup():
 a,b=ssid.get().encode(),pw.get().encode()
 if not (0<len(a)<=32 and 8<=len(b)<=63):
  msg.set('Check the network name and password length.');return
 btn.config(state='disabled');msg.set('Connecting...');root.update_idletasks()
 try:
  with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as u:
   u.connect(('192.0.2.1',49106));host=socket.inet_aton(u.getsockname()[0])
  with device() as s:
   status(s)
   def send(p):
    if ask(s,p+crc(p))!=b'\xe5\x00':raise ValueError()
   for i,data in enumerate((a,b)):
    for j in range(0,len(data),48):send(bytes([226,i,j])+data[j:j+48])
   send(bytes([228])+host)
   pw.delete(0,'end')
  root.after(2000,check,20)
 except Exception:
  msg.set('Cannot configure the selected port. Check USB and retry.');btn.config(state='normal')
def listen(ip):
 try:
  sock=socket.socket(socket.AF_INET,socket.SOCK_DGRAM)
  sock.bind(('',49106));sock.setblocking(False)
 except OSError:
  msg.set('Connected at '+ip+'. Local receiver unavailable.');return
 last=time.monotonic()
 def receive():
  nonlocal last
  for _ in range(10):
   try:data,addr=sock.recvfrom(160)
   except BlockingIOError:break
   if addr[0]!=ip:continue
   items=data.split()
   if len(items)!=9 or items[0]!=b'AYAB-V30-0BFC' or not all(v.isdigit() for v in items[1:]):continue
   ms,l,r,p,a,b,bp,u=map(int,items[1:])
   if not getattr(receive,'seen',False):print('Wireless data received',ip,flush=True);receive.seen=True
   last=time.monotonic()
   msg.set(f'Live via Wi-Fi at {ip}  |  {ms//1000} s\nHall L/R  {l} / {r}    Power sense  {p}\nEncoder  {a} / {b} / {bp}    USER  {"Released" if u else "Pressed"}')
  if time.monotonic()-last>6:msg.set('Board IP '+ip+' | Waiting for wireless readings')
  root.after(300,receive)
 receive()

def check(count):
 try:
  with device() as s:state,ip,saved=status(s)
  if state==3 and saved and ip!='0.0.0.0':
   msg.set('Connected and saved. Board IP '+ip+'. You may close this window.');print('Connected',ip,flush=True);listen(ip);return
 except Exception:pass
 if count:root.after(1200,check,count-1)
 else:msg.set('Connection unconfirmed. Check the network name and password, then retry.');btn.config(state='normal')
btn=ttk.Button(f,text='Connect board',command=setup);btn.pack()
root.bind('<Return>',lambda e:btn.invoke())
root.mainloop()

