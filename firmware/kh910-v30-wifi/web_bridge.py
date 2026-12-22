"""Stitch Studio LAN bridge. Serve only named assets and simulation jobs."""
import base64, hashlib, io, ipaddress, json, os, secrets, socket, threading, time
from pathlib import Path
from urllib.parse import urlsplit
import qrcode
from waitress import serve
from pattern_link import Link, run
from stitch import Chart

ROOT=Path(__file__).resolve().parent
WWW=ROOT/'web'
PRIVATE=ROOT/'work'
PORT=8765

def address():
    with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as s:
        s.connect(('192.0.2.1',80))
        ip=ipaddress.ip_address(s.getsockname()[0])
    if ip.is_loopback or not ip.is_private or ip.is_link_local:
        raise RuntimeError('Connect to your trusted Wi-Fi first.')
    return str(ip)

def token():
    PRIVATE.mkdir(exist_ok=True)
    path=PRIVATE/'studio-pair.key'
    if not path.exists():
        with path.open('x',encoding='ascii') as f:f.write(secrets.token_urlsafe(32))
    value=path.read_text(encoding='ascii').strip()
    if len(value)!=43:raise ValueError('Invalid pairing file')
    return value

def qr(url):
    b=io.BytesIO()
    qrcode.make(url,box_size=10,border=4).save(b,format='PNG')
    return b.getvalue()

def document():
    return (WWW/'index.html').read_text(encoding='utf8').replace('/*STYLE*/',
        (WWW/'studio.css').read_text(encoding='utf8')+'\n'+(WWW/'transform.css').read_text(encoding='utf8')).replace('/*SCRIPT*/',
        (WWW/'transform.js').read_text(encoding='utf8')+'\n;'+(WWW/'studio.js').read_text(encoding='utf8')).encode()

class Site:
    def __init__(self,ip):
        self.ip=ip
        self.net=ipaddress.ip_network(ip+'/24',strict=False)
        self.key=token()
        self.url=f'http://{ip}:{PORT}/'
        self.auth=self.url+'#pair='+self.key
        self.png=qr(self.auth)
        (PRIVATE/'studio-pair.png').write_bytes(self.png)
        self.lock=threading.Lock()
        self.job={}
        self.cancel=threading.Event()
        self.last=0
        self.setup_id=self.bench=None
        self.setup_lock=threading.Lock()

    def simulate(self,chart,travel=None,positive=True):
        def update(stage,n):
            if self.cancel.is_set():raise InterruptedError()
            with self.lock:self.job.update(stage=stage,n=n)
        try:
            link=Link()
            if self.cancel.is_set():
                link.close()
                raise InterruptedError()
            def publish(data):
                with self.lock:
                    if time.monotonic()-self.last>2.0:raise InterruptedError()
                    self.job.update(stage=data['status'],motion=data)
            def track(tx):
                from rehearsal import follow
                follow(tx,chart,travel,positive,publish,self.cancel)
            masks=run(link,chart,update,track if travel is not None else None)
            if self.cancel.is_set():raise InterruptedError()
            with self.lock:
                self.job.update(stage='Verified',n=chart.height,done=True,
                    masks=[row.hex() for row in masks])
        except Exception as exc:
            if isinstance(exc,InterruptedError):msg='Cancelled'
            elif isinstance(exc,FileNotFoundError):msg='Private simulation key missing on desktop.'
            elif isinstance(exc,TimeoutError):msg='No response. Check board power and Wi-Fi.'
            elif 'telemetry' in str(exc) or 'monitor' in str(exc):msg='Close the carriage monitor on the PC, then retry.'
            elif 'requires V31' in str(exc):msg='Carriage rehearsal requires V31.'
            else:msg='Transfer stopped. Check the paired simulator and try again.'
            with self.lock:self.job.update(done=True,stage='Stopped',error=msg)

    def setup_request(self,body,reply):
        from machine32 import Bench
        op=body.get('op')
        if op not in ('live','demo','poll','advance','single','sequence','map','reset','zero','stop','close'):
            raise ValueError()
        with self.lock:
            if op in ('live','demo'):
                if (self.job and not self.job.get('done')) or self.setup_id:
                    return reply({'error':'A session is already active. Close it or wait for timeout.'},status='409 Conflict')
                self.setup_id=secrets.token_hex(16)
                self.setup_last=time.monotonic()
            elif not self.setup_id or body.get('id')!=self.setup_id:
                return reply({'error':'Session ended. Reconnect.'},status='409 Conflict')
            owner=self.setup_id
        if not self.setup_lock.acquire(False):
            return reply({'error':'Busy. Retry.'},status='409 Conflict')
        try:
            def clear():
                if self.bench:self.bench.close()
                self.bench=None
                self.setup_id=None
            if op in ('live','demo'):
                self.bench=Bench(op=='demo')
                op='poll'
                def expire():
                    with self.setup_lock:
                        if owner!=self.setup_id:return
                        if time.monotonic()-self.setup_last>4:
                            clear();return
                        again=threading.Timer(2,expire)
                        again.daemon=True
                        again.start()
                expire_timer=threading.Timer(2,expire)
                expire_timer.daemon=True
                expire_timer.start()
            if op=='close':
                clear();return reply({'ok':True})
            self.setup_last=time.monotonic()
            return reply(dict(id=owner,**self.bench.poll(op,body.get('value',0))))
        except Exception as e:
            clear()
            return reply({'error':str(e) if isinstance(e,ValueError) else 'Board unavailable. Check Wi-Fi and close other monitors.'},status='409 Conflict')
        finally:self.setup_lock.release()

    def __call__(self,e,start):
        def reply(value,kind='application/json',status='200 OK',extra=None):
            data=value if isinstance(value,bytes) else json.dumps(value).encode()
            hdr=[('Content-Type',kind),('Content-Length',str(len(data))),
                 ('Cache-Control','no-store'),('X-Content-Type-Options','nosniff'),
                 ('X-Frame-Options','DENY'),('Referrer-Policy','no-referrer'),
                 ('Content-Security-Policy',"default-src 'self'; img-src 'self' blob: data:; style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")]
            start(status,hdr+(extra or []))
            return [data]
        def deny():return reply({'error':'Pair with the desktop QR code first.'},status='403 Forbidden')
        remote=ipaddress.ip_address(e['REMOTE_ADDR'])
        host=e.get('HTTP_HOST','')
        local=remote.is_loopback and host in (f'127.0.0.1:{PORT}',f'localhost:{PORT}')
        if not local and (remote not in self.net or host!=f'{self.ip}:{PORT}'):return deny()
        path=e['PATH_INFO']
        method=e['REQUEST_METHOD']
        if method=='GET':
            if path in ('/','/offline'):
                return reply(document(),'text/html; charset=utf-8',extra=[] if path=='/' else
                    [('Content-Disposition','attachment; filename="Stitch-Studio-Offline.html"')])
            if path=='/pair' and local:
                image=base64.b64encode(self.png).decode()
                return reply(f"""<!doctype html><meta charset=utf-8><title>Pair Stitch Studio</title>
                <style>body{{background:#f6f3ec;color:#183e37;text-align:center;font:18px Segoe UI;margin:6vh auto;max-width:570px}}
                h1{{font:42px Georgia}}img{{width:min(350px,78vw);border-radius:18px}}a{{color:#105748}}p{{line-height:1.55}}</style>
                <h1>Stitch Studio</h1><p>Scan with your tablet on the same Wi-Fi to enable pattern simulation. Keep this QR code private.</p>
                <img alt="Private pairing QR code" src="data:image/png;base64,{image}"><p>{self.url}</p>
                <a href="/#pair={self.key}">Open on this computer</a>""".encode(),'text/html; charset=utf-8')
            if path=='/catalog':return reply((PRIVATE/'catalog.json.gz').read_bytes(),extra=[('Content-Encoding','gzip')])
            if path=='/sw.js':return reply((WWW/'sw.js').read_bytes(),'text/javascript')
            if path=='/icon.png':return reply((WWW/'icon.png').read_bytes(),'image/png')
            if path=='/manifest.webmanifest':
                return reply(dict(name='Stitch Studio',short_name='Stitch Studio',start_url='/',display='standalone',
                    background_color='#f5f3ec',theme_color='#17473f',icons=[dict(src='/icon.png',sizes='512x512',type='image/png')]),'application/manifest+json')
        if path not in ('/api/setup32','/api/check','/api/run','/api/status','/api/cancel'):
            return reply({},status='404 Not Found')
        if not secrets.compare_digest(e.get('HTTP_AUTHORIZATION','').encode(),('Bearer '+self.key).encode()):return deny()
        if method!='POST' or e.get('HTTP_ORIGIN')!='http://'+host or e.get('CONTENT_TYPE')!='application/json':return deny()
        try:
            n=int(e.get('CONTENT_LENGTH') or 0)
            if not 0<n<230000:raise ValueError()
            body=json.loads(e['wsgi.input'].read(n))
            if not isinstance(body,dict):raise ValueError()
            if path=='/api/setup32':return self.setup_request(body,reply)
            if path=='/api/check':return reply({'ok':True})
            with self.lock:
                if path=='/api/run':
                    if self.setup_id or (self.job and not self.job.get('done')):
                        return reply({'error':'Another simulation is running.'},status='409 Conflict')
                    if not isinstance(body.get('rows'),list):raise ValueError()
                    chart=Chart(tuple(body['rows']))
                    travel=body.get('travel')
                    positive=body.get('positive',True)
                    if travel is not None and (type(travel)!=int or (travel!=0 and not 200<=travel<=1000000) or type(positive)!=bool):raise ValueError()
                    self.job={'id':secrets.token_hex(16),'stage':'Finding board','n':0,'done':False}
                    self.cancel.clear()
                    self.last=time.monotonic()
                    threading.Thread(target=self.simulate,args=(chart,travel,positive),daemon=True).start()
                    return reply(self.job)
                if not self.job or body.get('id')!=self.job['id']:return deny()
                self.last=time.monotonic()
                if path=='/api/cancel':self.cancel.set()
                return reply(self.job)
        except (ValueError,TypeError,UnicodeError,RecursionError):
            return reply({'error':'Invalid chart or request.'},status='400 Bad Request')

if __name__=='__main__':
    site=Site(address())
    print('Stitch Studio',site.url,flush=True)
    serve(site,listen=f'127.0.0.1:{PORT} {site.ip}:{PORT}',threads=4,connection_limit=40,
          max_request_body_size=240000,max_request_header_size=8192,channel_timeout=30)

