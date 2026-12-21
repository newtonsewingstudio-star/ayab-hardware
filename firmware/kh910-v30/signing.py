from pathlib import Path
import ctypes as c
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives import serialization as ser
root=Path(__file__).resolve().parent
class Blob(c.Structure):
 _fields_=[('size',c.c_uint32),('data',c.c_void_p)]
def protect(data,encrypt):
 buf=c.create_string_buffer(data)
 src=Blob(len(data),c.addressof(buf));out=Blob()
 fn=getattr(c.windll.crypt32,'CryptProtectData' if encrypt else 'CryptUnprotectData')
 if not fn(c.byref(src),None,None,None,None,1,c.byref(out)):raise c.WinError()
 try:return c.string_at(out.data,out.size)
 finally:c.windll.kernel32.LocalFree(c.c_void_p(out.data))
def load(create=False):
 path=root/'work'/'ota-key.dpapi'
 if create and not path.exists():
  k=ec.generate_private_key(ec.SECP256R1())
  with path.open('xb') as f:f.write(protect(k.private_bytes(ser.Encoding.DER,ser.PrivateFormat.PKCS8,ser.NoEncryption()),True))
 return ser.load_der_private_key(protect(path.read_bytes(),False),None)
if __name__=='__main__':
 import sys
 if sys.argv[1:] != ['--new-usb-key']:raise SystemExit('Use --new-usb-key only for an intentional USB rekey')
 pub=load(True).public_key().public_bytes(ser.Encoding.DER,ser.PublicFormat.SubjectPublicKeyInfo)
 (root/'src'/'ota_pub.h').write_text('static const unsigned char pub[]={'+','.join(map(str,pub))+'};\n')
