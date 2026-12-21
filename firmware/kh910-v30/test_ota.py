import socket,os,hashlib,concurrent.futures
from update_board import *
from cryptography.exceptions import InvalidSignature
def test(data,key):
 for current in (False,True):
  a,b=socket.socketpair()
  with a,b,concurrent.futures.ThreadPoolExecutor(1) as pool:
   a.settimeout(5);b.settimeout(5)
   challenge=magic+os.urandom(32)
   f=pool.submit(offer,a,data,key)
   b.sendall(challenge+b'\x10'+(data[-32:] if current else bytes(32)))
   if current:
    assert f.result()=='current'
    continue
   meta=read(b,36);sig=read(b,read(b,1)[0])
   key.public_key().verify(sig,challenge+meta,ec.ECDSA(hashes.SHA256()))
   for wrong in (magic+os.urandom(32)+meta,challenge+meta[:-1]+bytes([meta[-1]^1])):
    try:key.public_key().verify(sig,wrong,ec.ECDSA(hashes.SHA256()))
    except InvalidSignature:continue
    raise AssertionError()
   body=read(b,int.from_bytes(meta[:4],'little'))
   assert body==data and hashlib.sha256(body).digest()==meta[4:]
   b.sendall(b'OK')
   assert f.result()=='staged'
 for slot,digest,valid in [(16,data[-32:],False),(17,bytes(32),False),(17,data[-32:],True)]:
  a,b=socket.socketpair()
  with a,b:
   b.sendall(magic+os.urandom(32)+bytes([slot])+digest)
   try:result=offer(a,data,key,17)
   except RuntimeError:
    assert not valid
   else:
    assert valid and result=='current'
 print('PASS alternate slot and reboot digest checks')
 print('PASS transfer, digest, signature, altered metadata rejection, fresh challenge, already-current skip')
if __name__=='__main__':test(*image())
