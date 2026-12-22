"""Shared V32 commissioning logic. No actuator commands."""
import json, os, struct, time, uuid, threading
from pathlib import Path
from pattern_link import Link,ROOT

PROFILE=ROOT/'work'/'kh910-calibration.json'
LOG=ROOT/'work'/'kh910-virtual-tests.jsonl'
WIRE=struct.Struct('<B6I8H')
STEPS=[
 'Place the carriage near the middle, clear of both Hall sensors. Hold still to record a baseline.',
 'Move past the left Hall sensor, then align your reference mark with needle 1.',
 'Move steadily right from needle 1 to needle 200. Stop at the same reference mark.',
 'Move steadily left back to needle 1. Do not reverse mid-pass.',
 'Move all the way past the right Hall sensor. Stop and check both responses.',
 'Review the measurements. Save only if you used the same reference at both ends.',
 'Calibration complete. Align with needle 1 and press Zero here before tracking position.']
ACTIONS=['Record baseline','Mark needle 1','Mark needle 200','Confirm return','Check sensors','Save calibration','Start again']

def read_profile():
    try:
        v=json.loads(PROFILE.read_text(encoding='utf8'))
        if (v['board']=='KH910-0000' and v['sign'] in (-1,1) and 199<=v['edges']<=1000000
            and abs(v['edges']-v['return'])<=max(2,v['edges']*.01) and min(v['hall'])>=64
            and v['pitch']==v['edges']/199):return v
    except (OSError,ValueError,KeyError,TypeError):pass

def write_profile(v):
    tmp=PROFILE.with_suffix('.'+uuid.uuid4().hex+'.tmp')
    tmp.write_text(json.dumps(v,indent=2),encoding='utf8')
    os.replace(tmp,PROFILE)

def stamp():
    return time.strftime('%Y-%m-%d %H:%M:%S')

class Bench:
    def __init__(self,demo=False,ip=''):
        self.demo=demo
        self.link=None
        self.stage=0
        self.profile=None if demo else read_profile()
        self.zero=None
        self.prev=None
        self.hall=[0,0]
        self.last='Outputs disabled'
        self.sequence=0
        self.passed=[]
        self.channel=0
        self.needle=1
        self.demo_zero=None
        self.direction='Stationary'
        self.motion=0
        self.p=self.m=0
        self.history=[]
        self.start=time.monotonic()
        self.session=uuid.uuid4().hex[:8]
        if not demo:
            self.link=Link(ip)
            try:
                info=self.link.exchange(b'\x03')
                if len(info)!=22 or info[5:].rstrip(b'\0')!=b'v32-sim-only' or info[4]!=3:
                    raise ValueError('V32 with verified recovery is required.')
            except Exception:
                self.close()
                raise
    def close(self):
        if self.link:self.link.close()
    def log(self,msg):
        self.last=msg
        entry=dict(time=stamp(),session=self.session,source='Demo' if self.demo else 'V32',event=msg)
        self.history=([entry['time'][11:]+'  '+msg]+self.history)[:4]
        with LOG.open('a',encoding='utf8') as f:f.write(json.dumps(entry)+'\n')
    def capture(self,ch,advance):
        if self.demo:
            l=r=1800
            if advance:
                if self.stage==1:self.m+=440;l=2690
                if self.stage==2:self.p+=796
                if self.stage==3:self.m+=796
                if self.stage==4:self.p+=836;r=2630
            if self.stage==6 and self.demo_zero is not None:
                # Continuous simulated passes once the demo reference is set.
                edge=int((time.monotonic()-self.demo_zero)*180)
                lap,part=divmod(edge,1592)
                self.p=self.start_p+lap*796+min(796,part)
                self.m=self.start_m+lap*796+max(0,part-796)
                l=2690 if part<30 else l
                r=2630 if abs(part-796)<30 else r
            data=WIRE.pack(247,int((time.monotonic()-self.start)*1000),self.p,self.m,0,0,0,l,r,2250,l,l,r,r,(1<<ch)>>1)
        else:data=self.link.exchange(bytes([119,ch]))
        if len(data)!=WIRE.size:raise ValueError('Incomplete board report')
        code,ms,p,m,bad,key,release,l,r,power,ll,lh,rl,rh,bits=WIRE.unpack(data)
        if code!=247 or max(l,r,power,ll,lh,rl,rh)>4095:raise ValueError('Invalid ADC report')
        if bits!=(1<<ch)>>1:
            self.log('Fault • virtual channel mismatch '+str(ch))
            raise ValueError(self.last)
        return dict(ms=ms,p=p,m=m,bad=bad,key=key,release=release,left=l,right=r,power=power,ll=ll,lh=lh,rl=rl,rh=rh)
    def advance(self,d):
        step=self.stage
        if step==0:
            self.base=[d['left'],d['right']]
            self.hall=[0,0]
            self.zero=None
        elif step==1:
            if self.hall[0]<64:raise ValueError('No clear left Hall response. Pass the left sensor again.')
            self.left=d
        elif step in (2,3):
            ref=self.left if step==2 else self.right
            p=d['p']-ref['p'];m=d['m']-ref['m']
            if min(p,m)!=0 or not 199<=p+m<=1000000:raise ValueError('Expected one continuous traverse. Reset and repeat.')
            if step==2:
                self.edges=p+m
                self.sign=1 if p else -1
                self.right=d
            else:
                if (p-m)*self.sign>=0 or abs((p+m)-self.edges)>max(2,self.edges*.01):
                    raise ValueError('Return distance or direction disagrees. Reset and repeat.')
                self.back=p+m
                self.hall[1]=0
        elif step==4:
            if self.hall[1]<64:raise ValueError('No clear right Hall response. Pass the right sensor again.')
        elif step==5:
            self.profile=dict(board='Demo' if self.demo else 'KH910-0000',sign=self.sign,edges=self.edges,
                pitch=self.edges/199,**{'return':self.back},hall=self.hall[:],date=stamp())
            if not self.demo:write_profile(self.profile)
            self.log('Demo complete • no settings saved' if self.demo else 'Calibration saved on desktop')
        self.stage=(step+1)%len(STEPS)
        if self.stage==0:self.demo_zero=None
        if self.stage!=6:self.last='Step recorded' if self.stage else 'Ready'
    def poll(self,op='poll',value=0):
        now=time.monotonic()
        if op=='sequence':
            self.sequence=1;self.next=0;self.passed=[]
            self.log('Starting virtual channels 1–16')
        if op in ('stop','reset','single','map'):
            self.sequence=self.channel=0
        if op=='stop':self.log('Virtual sequence stopped')
        if op=='reset':
            self.demo_zero=None;self.stage=0;self.zero=None;self.hall=[0,0];self.last='Wizard reset. Saved settings retained.'
        ch=0
        if op in ('single','map'):
            if type(value)!=int or not 1<=value<=(16 if op=='single' else 200):raise ValueError('Out of range')
            if op=='map':self.needle=value
            ch=value if op=='single' else (value-1)%16+1
        elif self.sequence and now>=self.next:
            ch=self.sequence
        d=self.capture(ch,op=='advance')
        fault=False
        if self.prev:
            q=self.prev
            p=d['p']-q['p'];m=d['m']-q['m']
            fault=any(d[k]!=q[k] for k in ('bad','key','release')) or min(p,m)<0 or d['ms']<q['ms']
            if p or m:
                sign=self.profile['sign'] if self.profile else None
                self.direction='Mixed' if p and m else (('Right' if (p-m)*sign>0 else 'Left') if sign else ('Encoder +' if p else 'Encoder −'))
                self.motion=now
            elif now-self.motion>.45:self.direction='Stationary'
        self.prev=d
        if fault:
            self.zero=None;self.stage=0;self.sequence=self.channel=0
            self.log('Stopped • USER, encoder error or counter reset. Recheck position.')
        else:
            if 1<=self.stage<=4:
                for i,(lo,hi) in enumerate([('ll','lh'),('rl','rh')]):
                    self.hall[i]=max(self.hall[i],abs(d[lo]-self.base[i]),abs(d[hi]-self.base[i]))
            if ch:
                self.channel=ch
                self.log(('Needle '+str(value)+' → ' if op=='map' else '')+'Virtual channel '+str(ch)+' verified')
                if self.sequence:
                    self.passed.append(ch)
                    self.next=now+.35
                    self.sequence=(ch+1)%17
                    if not self.sequence:self.log('All 16 virtual channel masks verified')
            if op=='advance':
                try:self.advance(d)
                except ValueError as exc:self.log('Check • '+str(exc))
            if op=='zero' and self.profile:
                if self.demo:
                    self.demo_zero=now;self.start_p=self.p;self.start_m=self.m
                self.zero=d['p']-d['m'];self.last='Reference set at needle 1'
        position=None
        if self.profile and self.zero is not None:
            k=1+round((d['p']-d['m']-self.zero)*self.profile['sign']/self.profile['pitch'])
            if 1<=k<=200:position=k
        pitch=(self.edges/199 if self.stage in (3,4,5) else (self.profile or {}).get('pitch'))
        report=f"{self.direction}  ·  +{d['p']} / −{d['m']} edges  ·  {d['bad']} invalid  ·  Needle {position or '—'}"
        sensors=f"Hall L {d['left']}   R {d['right']}   •   Power ADC {d['power']}   •   Hall changes {self.hall[0]} / {self.hall[1]}"
        details=f"{pitch:.3f} edges per needle" if pitch else 'No calibration yet'
        if self.stage in (4,5):details+=f'   •   Out {self.edges} / back {self.back}'
        elif self.profile:details+='   •   '+self.profile['date']
        if self.stage==5 and self.demo:action='Finish demo'
        else:action=ACTIONS[self.stage]
        step=STEPS[self.stage]
        if self.demo:step='Demo • '+('Use Zero here to animate a simulated pass.' if self.stage==6 else 'Press the next step to simulate this reading. '+step)
        return dict(source='DEMO • artificial readings' if self.demo else 'Connected • V32 • '+self.link.ip,
            status=report,sensors=sensors,details=details,stage=self.stage,step=step,action=action,
            channel=self.channel,sequence=self.sequence,position=position,passed=self.passed[:],last=self.last,
            ready=bool(self.profile),history=self.history[:],raw=d)

def window(app):
    import tkinter as tk
    from tkinter import ttk
    import queue
    if app.busy:return
    app.pause()
    top=tk.Toplevel(app.win)
    top.title('Machine setup   /   V32')
    top.grab_set()
    top.configure(bg='#f7f5ed',padx=18,pady=10)
    def row():
        f=tk.Frame(top,bg='#f7f5ed')
        f.pack(fill='x',pady=4)
        return f
    def label(text='',big=False):
        b=tk.Label(top,text=text,bg='#f7f5ed',fg='#163b35',font=('Segoe UI',13 if big else 10,'bold' if big else 'normal'),justify='left',wraplength=720)
        b.pack(anchor='w',pady=2)
        return b
    def btn(p,name,fn):
        b=ttk.Button(p,text=name,command=fn)
        b.pack(side='left',padx=3)
        return b
    label('Machine setup   /   Outputs disabled',True)
    modes=row()
    fields={k:label() for k in ['source','status','sensors','details']}
    bed=tk.Canvas(top,width=720,height=46,bg='#163b35',highlightthickness=0)
    bed.pack(pady=5)
    label('Calibration   ·   Use the same carriage reference mark',True)
    step=label()
    controls=row()
    controls2=row()
    label('Virtual solenoids   ·   Provisional repeating map, 1–16',True)
    strip=row()
    tests=row()
    last=label()
    history=label()
    history.config(height=4)
    commands=queue.Queue()
    feedback=queue.Queue()
    stop=threading.Event()
    connected=False
    def send(op,value=0):
        if connected and commands.empty():commands.put((op,value))
    advance=btn(controls,'Record baseline',lambda:send('advance'))
    btn(controls,'Reset wizard',lambda:send('reset'))
    zero=btn(controls,'Zero here at needle 1',lambda:send('zero'))
    lamps=[]
    for i in range(1,17):
        b=tk.Button(strip,text=str(i),width=4,relief='flat',command=lambda j=i:send('single',j))
        b.pack(side='left',padx=2)
        lamps.append(b)
    btn(tests,'Run 1–16',lambda:send('sequence'))
    btn(tests,'Stop',lambda:send('stop'))
    needle=tk.StringVar(value='1')
    ttk.Spinbox(tests,from_=1,to=200,textvariable=needle,width=5).pack(side='left',padx=6)
    def mapping():
        try:
            n=int(needle.get())
            if not 1<=n<=200:raise ValueError()
            send('map',n)
        except ValueError:last.config(text='Enter a needle from 1 to 200.')
    btn(tests,'Map needle',mapping)
    def worker(demo,ip,flag,cmd,out):
        bench=None
        try:
            bench=Bench(demo,ip)
            while not flag.is_set():
                try:action=cmd.get(timeout=.15)
                except queue.Empty:action=('poll',0)
                if not flag.is_set():out.put(bench.poll(*action))
        except Exception as exc:out.put(str(exc))
        finally:
            if bench:bench.close()
    def start(demo):
        nonlocal stop,commands,feedback,connected
        stop.set()
        connected=False
        stop=threading.Event()
        commands=queue.Queue()
        feedback=queue.Queue()
        for b in fields.values():b.config(text='')
        bed.delete('all')
        for b in lamps:b.config(bg='#dde7e1')
        fields['source'].config(text='Connecting…')
        step.config(text='Wait for the first readings.')
        last.config(text='');history.config(text='')
        threading.Thread(target=worker,args=(demo,app.ip.get(),stop,commands,feedback),daemon=True).start()
    btn(modes,'Connect to V32',lambda:start(False))
    btn(modes,'Try demo',lambda:start(True))
    btn(modes,'Close',lambda:top.destroy())
    top.bind('<Destroy>',lambda e:stop.set() if e.widget==top else None)
    def refresh():
        nonlocal connected
        d=None
        while not feedback.empty():d=feedback.get()
        if isinstance(d,str):
            connected=False
            fields['source'].config(text='Disconnected • '+d)
            for name in ['status','sensors','details']:fields[name].config(text='')
            bed.delete('all')
            for b in lamps:b.config(bg='#dde7e1')
            step.config(text='Reconnect to restart the wizard.')
        elif d:
            connected=True
            for k,b in fields.items():b.config(text=d[k])
            step.config(text=str(d['stage']+1)+' / 7   '+d['step'])
            advance.config(text=d['action'])
            zero.config(state='normal' if d['ready'] else 'disabled')
            last.config(text=d['last'])
            history.config(text='\n'.join(d['history']))
            for i,b in enumerate(lamps,1):b.config(bg='#ef9969' if i==d['channel'] else '#8ed1bc' if i in d['passed'] else '#dde7e1')
            bed.delete('all')
            for j in range(1,201):
                x=10+3.5*(j-1)
                bed.create_line(x,7,x,26,fill='#9fd9bc' if (j-1)%16+1==d['channel'] else '#567a72',width=2)
                if j in (1,50,100,150,200):bed.create_text(x,36,text=str(j),fill='white')
                if j==d['position']:bed.create_line(x,2,x,30,fill='#ff9059',width=4)
        top.after(80,refresh)
    fields['source'].config(text='Choose Connect for live readings or Try demo for synthetic data.')
    refresh()

