"""KH910 passive carriage monitor. No control or update functions."""
import time
import tkinter as tk
from tkinter import filedialog, messagebox
from carriage import Motion, Receiver, Recorder, WORK, demo, replay

BG='#101c28'
PANEL='#192d3d'
TXT='#f3f7fa'
MUTED='#aec5d3'
TEAL='#58dfc2'
GOLD='#ffca70'

class Monitor:
    def __init__(self,win):
        self.win=win
        win.title('KH910   /   Carriage monitor')
        win.geometry('1000x675')
        win.minsize(850,610)
        win.configure(bg=BG)
        self.rx=self.rec=self.source=None
        self.mode=''
        self.notice=tk.StringVar()
        self.banner=tk.StringVar()
        def label(parent,text,size,color,**opts):
            return tk.Label(parent,text=text,font=('Segoe UI',size,'bold'),fg=color,
                            bg=parent['bg'],anchor='w',**opts)
        top=tk.Frame(win,bg=BG)
        top.pack(fill='x',padx=24,pady=(18,6))
        label(top,'KH910   /   Carriage monitor',19,TXT).pack(side='left')
        label(top,'REV B   •   V30     /     RECEIVE ONLY',10,TEAL).pack(side='right')
        bar=tk.Frame(win,bg=BG)
        bar.pack(fill='x',padx=24,pady=8)
        for name,fn in [('Live Wi-Fi',self.live),('Open CSV',self.open_file),('Simulate pass',self.simulate),('Record CSV',self.record)]:
            b=tk.Button(bar,text=name,command=fn,bg=PANEL,fg=TXT,activebackground=TEAL,
                        font=('Segoe UI',10,'bold'),relief='flat',padx=13,pady=5,cursor='hand2')
            b.pack(side='left',padx=(0,7))
            self.record_button=b
        label(bar,'',10,GOLD,textvariable=self.banner).pack(side='right')
        tiles=tk.Frame(win,bg=BG)
        tiles.pack(fill='x',padx=24,pady=8)
        self.values=[]
        for i,name in enumerate(['MOTION','NET EDGES','REVERSALS','INVALID A/B']):
            tiles.columnconfigure(i,weight=1,uniform='equal')
            card=tk.Frame(tiles,bg=PANEL)
            card.grid(row=0,column=i,sticky='ew',padx=(0,5))
            label(card,name,9,MUTED).pack(fill='x',padx=14,pady=(10,0))
            value=label(card,'—',19,TXT)
            value.pack(fill='x',padx=14,pady=(0,9))
            self.values.append(value)
        self.graph=tk.Canvas(win,bg=PANEL,highlightthickness=0)
        self.graph.pack(fill='both',expand=True,padx=24,pady=6)
        self.details=label(win,'',10,TXT,justify='left',height=3)
        self.details.pack(fill='x',padx=24,pady=4)
        label(win,'',10,MUTED,textvariable=self.notice).pack(fill='x',padx=24,pady=(4,16))
        self.graph.bind('<Configure>',lambda e:self.draw())
        self.live()
        win.protocol('WM_DELETE_WINDOW',self.close)
        self.timer=win.after(50,self.tick)

    def stop_rec(self):
        if self.rec:
            self.rec.close()
            self.notice.set(f'Saved {self.rec.count} reports in work / {self.rec.path.name}')
            self.rec=None
        self.record_button.config(text='Record CSV',bg=PANEL,fg=TXT)

    def switch(self,mode):
        self.stop_rec()
        if self.rx:self.rx.close()
        if self.source:self.source.close()
        self.rx=self.source=None
        self.mode=mode
        self.m=Motion()
        self.origin=None
        self.next=self.last=0
        self.banner.set(mode)
        self.notice.set('Positive and negative indicate encoder polarity. Physical direction is uncalibrated.')
        self.record_button.config(state='disabled')
        self.draw()

    def live(self):
        self.switch('LIVE')
        try:self.rx=Receiver()
        except (OSError,ValueError) as e:
            self.banner.set('OFFLINE')
            self.notice.set('Close other telemetry listeners and retry Live Wi-Fi. '+str(e)[:70])

    def simulate(self):
        self.switch('SIMULATION')
        self.source=demo()

    def open_file(self):
        path=filedialog.askopenfilename(initialdir=WORK,filetypes=[('Motion CSV','*.csv')])
        if path:self.play(path)

    def play(self,path):
        self.switch('REPLAY')
        self.source=replay(path)

    def record(self):
        if self.rec:
            self.stop_rec()
        elif self.rx and time.monotonic()-self.last<2:
            try:self.rec=Recorder()
            except OSError as e:
                messagebox.showerror('Cannot record',str(e))
                return
            self.m=Motion()
            self.origin=None
            self.record_button.config(text='Stop recording',bg=GOLD,fg=BG)
            self.notice.set('Recording in work / '+self.rec.path.name)

    def display_row(self,r):
        raw=r
        if not self.m.put(r):
            return False
        if self.m.total==1:
            self.origin=raw
        rel=raw.copy()
        for k in ('plus','minus','invalid','belt','kEdges','lEdges'):
            rel[k]-=self.origin[k]
        self.m.trace[-1]=rel
        return True

    def advance(self):
        now=time.monotonic()
        if self.rx:
            for r in self.rx.poll():
                if self.display_row(r):
                    self.last=now
                    if self.rec:self.rec.add(r)
            fresh=now-self.last<2 and self.last>0
            self.banner.set(('LIVE   '+self.rx.ip) if fresh else 'WAITING FOR BOARD')
            self.record_button.config(state='normal' if fresh or self.rec else 'disabled')
        elif self.source and now>=self.next:
            r=next(self.source,None)
            if r is None:
                self.source=None
                self.banner.set(self.mode+'   /   END')
            else:
                self.display_row(r)
                self.next=now+0.195
        self.draw()

    def tick(self):
        try:self.advance()
        except (OSError,ValueError,UnicodeError) as e:
            self.switch('STOPPED')
            self.notice.set(str(e)[:100])
        self.timer=self.win.after(50,self.tick)

    def draw(self):
        g=self.graph
        g.delete('all')
        w,h=g.winfo_width(),g.winfo_height()
        m=self.m
        r=m.trace[-1] if m.trace else None
        stale=self.mode=='LIVE' and time.monotonic()-self.last>2
        values=['—']*4 if not r else ['Stale' if stale else m.direction,
            str(r['plus']-r['minus']),str(m.turns),str(r['invalid'])]
        for widget,val in zip(self.values,values):widget.config(text=val)
        if not r:
            self.details.config(text='')
            g.create_text(w/2,h/2,text='Waiting for reports   •   Choose Simulate pass to preview',fill=MUTED,font=('Segoe UI',12))
            return
        self.details.config(text=(
            f"A {r['abp']&1}    B {(r['abp']>>1)&1}    Belt {r['abp']>>2}   ({r['belt']} edges)      K {r['kl']&1}   ({r['kEdges']} edges)      L {r['kl']>>1}   ({r['lEdges']} edges)      Epoch {r['epoch']}\n"
            f"Board range   •   Left Hall {r['left']}  [{r['leftMin']}–{r['leftMax']}]      Auxiliary ADC {r['right']}  [{r['rightMin']}–{r['rightMax']}]      Longest sample gap {r['maxGapMs']} ms\n"
            f"Positive {r['plus']}      Negative {r['minus']}      Mixed intervals {m.mixed}      Report gaps {m.gaps}      Reports {m.total}"))
        for i,(name,color) in enumerate([('NET ENCODER EDGES',TEAL),('LEFT HALL   /   ADC',GOLD)]):
            y=i*h/2
            rows=list(m.trace)
            vals=[a['left'] if i else a['plus']-a['minus'] for a in rows]
            lo,hi=(0,4095) if i else (min(0,min(vals)),max(1,max(vals)))
            g.create_text(18,y+17,text=name,fill=color,anchor='w',font=('Segoe UI',9,'bold'))
            g.create_text(w-18,y+17,text='Last 30 seconds',fill=MUTED,anchor='e')
            top,bottom=y+35,y+h/2-15
            for level,num in [(top,hi),(bottom,lo)]:
                g.create_line(70,level,w-18,level,fill='#345061')
                g.create_text(59,level,text=str(num),anchor='e',fill=MUTED)
            prev=None
            for row,val in zip(rows,vals):
                x=w-18-(r['ms']-row['ms'])*(w-88)/30000
                if x<70:continue
                yy=bottom-(val-lo)*(bottom-top)/(hi-lo)
                if prev and row['ms']-prev[2]<=350:
                    g.create_line(prev[0],prev[1],x,yy,fill=color,width=2)
                prev=(x,yy,row['ms'])
            if prev:g.create_oval(x-3,yy-3,x+3,yy+3,fill=color,outline='')

    def close(self):
        self.win.after_cancel(self.timer)
        self.switch('CLOSED')
        self.win.destroy()

if __name__=='__main__':
    app=tk.Tk()
    Monitor(app)
    app.mainloop()

