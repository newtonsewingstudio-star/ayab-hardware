import os,hashlib
"""One-time USB installer for original board only. Default is offline validation."""
from update_board import image,build,root
import struct,subprocess,sys,time
from serial.tools.list_ports import comports
def validate():
 data,_=image()
 table=(build/'partitions.bin').read_bytes()
 layout=[struct.unpack_from('<HBBII',table,i*32) for i in range(4)]
 if layout!=[(0x50aa,1,2,0x9000,0x5000),(0x50aa,1,0,0x5e000,8192),(0x50aa,0,16,0x60000,0x1d0000),(0x50aa,0,17,0x230000,0x1d0000)]:raise ValueError('Partition mismatch')
 boot=(build/'bootloader.bin').read_bytes()
 if len(boot)>0x8000 or boot[3]>>4!=2:raise ValueError('Bootloader mismatch')
 print('4 MB image verified:',len(data),'bytes per slot available:',0x1d0000)
def install():
 if os.environ['AYAB_SERIAL'].replace(':','').lower()!='1c2904cb0bfc':
  raise RuntimeError('Not the original V30')
 ports=[p.device for p in comports() if (p.serial_number or '').lower()==os.environ['AYAB_SERIAL'].lower() and p.vid==0x303a]
 if ports!=[os.environ.get('AYAB_PORT','COM5')]:raise RuntimeError('Original board must be on the selected port')
 cmd=[sys.executable,'-m','esptool','--chip','esp32s3','--port',os.environ.get('AYAB_PORT','COM5'),'--baud','921600']
 backup=root/'work'/('before-ota-%d.bin'%time.time_ns())
 subprocess.run(cmd+['read-flash','0','0x400000',str(backup)],check=True)
 raw=backup.read_bytes()
 if len(raw)!=4194304 or (raw[0x8000:0x8c00]!=(build/'partitions.bin').read_bytes() and hashlib.sha256(raw[0x8000:0x8c00]).hexdigest()!='ec296463ef7006c5c5a6aa9c3d0d288d9c7f8e2556d0be79cbdd1b132a138ce7'):raise RuntimeError('Unexpected initial layout')
 time.sleep(3)
 blank=root/'work/empty-otadata.bin'
 blank.write_bytes(bytes([255])*8192)
 subprocess.run(cmd+['write-flash','--flash-size','4MB','0x0',str(build/'bootloader.bin'),'0x8000',str(build/'partitions.bin'),'0x5e000',str(blank),'0x60000',str(build/'firmware.bin')],check=True)
 time.sleep(3)
 for args in [['work/check.py'],['work/client.py','status'],['work/six.py']]:
  subprocess.run([sys.executable]+args,cwd=root,check=True)
if __name__=='__main__':
 validate()
 if sys.argv[1:]==['--install']:install()
