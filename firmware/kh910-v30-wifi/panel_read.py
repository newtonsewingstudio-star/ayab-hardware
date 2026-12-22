"""Read bench indicator results. No commands are sent."""
from v30_verify import validate
import socket,sys,time
ip=sys.argv[1]
_,digest=validate()
with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as s:
    s.bind(('',49106))
    s.settimeout(3)
    end=time.monotonic()+45
    verified=False
    last=None
    while time.monotonic()<end:
        try:data,addr=s.recvfrom(512)
        except socket.timeout:continue
        if addr[0]!=ip:continue
        a=data.decode('ascii','ignore').split()
        if len(a)==6 and a[0]=='V30-STATUS-1':
            verified=a[3]==digest
        if verified and len(a)==7 and a[0]=='V30-PANEL-1' and all(i.isdigit() for i in a[1:]):
            ms,run,step,mask,chirps,errors=map(int,a[1:])
            if last!=(run,step):
                print(ms,'run',run,'step',step,'LED low mask',mask,'PWM pulses',chirps,'errors',errors,flush=True)
                last=(run,step)
            if run and step==9:
                if (mask,chirps,errors)!=(7,2,0):raise SystemExit('Indicator driver error')
                print('Sequence complete. Light and sound require observation.')
                break
    else:raise SystemExit('No completed sequence for this image')

