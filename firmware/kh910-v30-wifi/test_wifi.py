import hashlib,espota,os
from unittest.mock import MagicMock,patch
from wifi_update import check,root
f=root/'.pio/build/esp32s3_usb/firmware.bin'
pw=check(f)
nonce=os.urandom(32).hex()
server,invite,auth,conn=[MagicMock() for _ in range(4)]
invite.recv.return_value=('AUTH '+nonce).encode()
def verify(msg,addr):
 _,cnonce,resp=msg.decode().split()
 salt=nonce+':'+cnonce
 h=(root/'src/ota_config.h').read_text().split('"')[1]
 key=hashlib.pbkdf2_hmac('sha256',h.encode(),salt.encode(),10000).hex()
 assert hashlib.sha256((key+':'+salt).encode()).hexdigest()==resp
auth.sendto.side_effect=verify
auth.recv.return_value=b'OK'
server.accept.return_value=(conn,('127.0.0.1',3232))
data=bytearray()
conn.sendall.side_effect=data.extend
conn.recv.side_effect=lambda n: b'OK' if len(data)==f.stat().st_size else b'1024'
with patch.object(espota,'create_socket',side_effect=[server,invite,auth]):
 rc=espota.main(['-i','127.0.0.1','-a',pw,'-f',str(f)])
assert auth.sendto.call_count==1 and data==f.read_bytes() and rc==0
print('Simulated OTA passed',len(data))
