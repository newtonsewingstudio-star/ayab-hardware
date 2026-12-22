"""V31 carriage rehearsal. No physical outputs."""
import struct,time,threading,queue
from pattern_link import Link,run,expect

LABELS=['Idle','Tracking','Complete','Stopped by USER','Encoder fault','Unexpected reversal','Motion timeout','Lost heartbeat','Beyond measured travel','Measuring']
PACKET=struct.Struct('<BBHHIHBHH25s')

def decode(frame,chart,span):
    if len(frame)!=PACKET.size:raise ValueError('Invalid telemetry length')
    code,state,n,h,travel,pos,sign,l,r,bits=PACKET.unpack(frame)
    if code!=243 or not 1<=state<len(LABELS) or h!=chart.height or n>h or pos>200 or sign>1:
        raise ValueError('Invalid tracking report')
    if (state==2)!=(n==h):raise ValueError('Incorrect pass total')
    if span and (travel>=span or not pos):raise ValueError('Invalid travel')
    if state in (1,2):
        # At a boundary the board retains the last completed mask.
        i=n if travel else max(0,n-1)
        crossed=travel*200//span if travel else (200 if n else 0)
        mask=(1<<crossed)-1
        if i%2:mask<<=200-crossed
        if int.from_bytes(bits,'little')!=int.from_bytes(chart.masks[i],'little')&mask:
            raise ValueError('Virtual selection mismatch')
    return dict(status=LABELS[state],finished=n,total=h,travel=travel,position=pos,
                direction=('Left' if n%2 else 'Right') if span and n<h else '—',
                polarity='+' if sign else '-',left=l,right=r,
                selected=[j+1 for j in range(200) if bits[j//8]&(1<<(j%8))],active=state in (1,9))

def follow(tx,chart,span,positive,publish,cancel):
    if type(span)!=int or (span!=0 and not 200<=span<=1000000) or type(positive)!=bool:
        raise ValueError('Enter the measured edge count (200–1000000).')
    if cancel.is_set():raise InterruptedError()
    expect(tx(struct.pack('<BIB',114,span,positive)),b'\xf2\x00')
    while not cancel.is_set():
        data=decode(tx(b's'),chart,span)
        publish(data)
        if not data['active']:return
        if cancel.wait(.12):break
    raise InterruptedError()

def window(app):
    import tkinter as tk
    from tkinter import ttk
    if app.busy:return
    app.pause()
    top=tk.Toplevel(app.win)
    top.title('V31 + V32   /   Carriage rehearsal')
    top.grab_set()
    top.configure(bg='#f7f5ed')
    def label(text):
        tk.Label(top,text=text,bg='#f7f5ed',fg='#193e39',font=('Segoe UI',11),justify='left').pack(anchor='w',padx=18,pady=5)
    label('Carriage rehearsal   •   V31 / V32   •   Outputs disabled')
    label('Measure one full left-to-right pass. Stop at the far end.\nReturn to the left before tracking. Use the same endpoints each pass.\nPosition is estimated. A reversal or excess travel stops the test.')
    bar=ttk.Frame(top)
    bar.pack(fill='x',padx=18,pady=10)
    span=tk.StringVar(value='')
    sign=tk.StringVar(value='+')
    ttk.Label(bar,text='Full travel in edges').pack(side='left')
    ttk.Entry(bar,textvariable=span,width=10).pack(side='left')
    ttk.Combobox(bar,textvariable=sign,values=['+','-'],width=3,state='readonly').pack(side='left')
    status=tk.StringVar(value='Ready. USER on the board also stops a rehearsal.')
    view=tk.Canvas(top,width=620,height=60,bg='#193e39')
    view.pack(padx=18)
    tk.Label(top,textvariable=status,justify='left',height=4,bg='#f7f5ed',wraplength=610).pack()
    events=queue.Queue()
    cancel=threading.Event()
    active=False
    def start(measure):
        nonlocal active
        if active:return
        try:
            w=0 if measure else int(span.get())
            if not measure and not 200<=w<=1000000:raise ValueError()
        except ValueError:
            status.set('Measure first, or enter 200–1000000 edges.');return
        positive=sign.get()=='+'
        ip=app.ip.get()
        chart=app.chart
        active=True
        cancel.clear()
        status.set('Finding board. Wait for Tracking or Measuring before moving.')
        def worker():
            try:
                def progress(stage,n):
                    if cancel.is_set():raise InterruptedError()
                    events.put(f'{stage} {n} / {chart.height} • Keep carriage still')
                run(Link(ip),chart,progress,lambda tx:follow(tx,chart,w,positive,events.put,cancel))
            except InterruptedError:events.put('Stopped. Return to the left before starting another test.')
            except Exception as e:events.put('Stopped. '+str(e))
            finally:events.put(None)
        threading.Thread(target=worker,daemon=True).start()
    def poll():
        nonlocal active
        while not events.empty():
            d=events.get()
            if d is None:active=False;continue
            if isinstance(d,str):status.set(d);continue
            if not d['position'] and d['travel']:
                span.set(str(d['travel']));sign.set(d['polarity'])
            status.set('{status}   •   {finished} / {total} passes   •   {direction}   •   {travel} edges\nEstimated position {position}   •   Hall L {left} / R {right}   •   '.format(**d)+str(len(d['selected']))+' virtual selections')
            view.delete('all')
            for j in range(1,201):
                x=8+j*3
                view.create_line(x,15,x,50,width=2,fill='#98e3c2' if j in d['selected'] else '#4f736c')
            if d['position']:
                x=8+3*d['position']
                view.create_line(x,4,x,56,width=3,fill='#ff9966')
        top.after(80,poll)
    for txt,fn in [('Measure',lambda:start(True)),('Track chart',lambda:start(False)),('Stop',cancel.set)]:
        ttk.Button(bar,text=txt,command=fn).pack(side='left',padx=4)
    top.protocol('WM_DELETE_WINDOW',lambda:(cancel.set(),top.destroy()))
    poll()

