"""Standalone stitch editor and Wi-Fi simulator. No hardware control interface."""
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog, ttk
from pathlib import Path
import queue, threading, time, hashlib, json
from stitch import Chart,sample
from pattern_link import Link, Local, run, ROOT

INK='#142d36'
BLUE='#20434d'
PAPER='#f4f2e9'
WHITE='#fffef8'
SEA='#00766c'
MINT='#91e4cc'
RED='#c94d34'
MUTED='#49636b'
GRID='#d2dcd6'

class Studio:
    def __init__(self,win):
        self.win=win
        win.geometry('1100x760')
        win.minsize(965,670)
        win.configure(bg=PAPER)
        self.events=queue.Queue()
        self.cancel=threading.Event()
        self.busy=False
        self.history=[]
        self.chart=None
        self.dirty=False
        self.pos=0
        self.playing=False
        self.drawing=False
        self.result=None
        self.ip=tk.StringVar()
        self.status=tk.StringVar(value='Choose a pattern or draw on the chart.')
        self.metric=tk.StringVar()
        self.passname=tk.StringVar()
        self.source=tk.StringVar()
        self.target=tk.StringVar(value='Local preview')
        self.speed=tk.IntVar(value=5)
        self.controls=[]
        def box(parent,bg,**opts):return tk.Frame(parent,bg=bg,**opts)
        def label(parent,text='',size=10,color=INK,bold=False,**opts):
            return tk.Label(parent,text=text,bg=parent['bg'],fg=color,anchor='w',
                            font=('Segoe UI',size,'bold' if bold else 'normal'),**opts)
        def button(parent,name,cmd,bg=WHITE,fg=INK,**opts):
            b=tk.Button(parent,text=name,command=cmd,bg=bg,fg=fg,
                        activebackground=MINT,activeforeground=INK,disabledforeground='#91a2a1',
                        cursor='hand2',relief='flat',bd=0,padx=11,pady=7,font=('Segoe UI',10,'bold'))
            b.pack(**opts)
            self.controls.append(b)
            return b
        head=box(win,INK)
        head.pack(fill='x')
        label(head,'Stitch Studio',19,WHITE,True).pack(side='left',padx=(22,16),pady=13)
        label(head,'KH910   /   V32 tools',10,MINT,True).pack(side='left')
        label(head,'SIMULATION ONLY     •     MACHINE OUTPUTS OFF',10,MINT,True).pack(side='right',padx=22)
        main=box(win,PAPER)
        main.pack(fill='both',expand=True,padx=20,pady=16)
        side=box(main,WHITE,width=282)
        side.pack(side='right',fill='y',padx=(16,0))
        side.pack_propagate(False)
        left=box(main,PAPER)
        left.pack(fill='both',expand=True)
        tools=box(left,PAPER)
        tools.pack(fill='x',pady=(0,11))
        for name,cmd in [('New',self.new),('Open',self.open),('Save',self.save),('Undo',self.undo),
                         ('Mirror',lambda:self.transform('mirror')),('Flip',lambda:self.transform('flip')),
                         ('Invert',lambda:self.transform('invert'))]:
            button(tools,name,cmd,side='left',padx=(0,4))
        button(tools,'Patterns',self.library,SEA,WHITE,side='right',padx=3)
        import transform_window
        button(tools,'Transform',lambda:transform_window.launch(self),SEA,WHITE,side='right',padx=2)
        from loom import layout,viewer
        design=box(left,PAPER)
        design.pack(fill='x',pady=(0,6))
        for text,action in [('Layout / repeat',lambda:layout(self,self.chart,self.name)),('Fabric preview',lambda:viewer(self)),('Virtual machine',lambda:viewer(self,True))]:
            button(design,text,action,SEA,WHITE,side='left',padx=(0,5))
        import rehearsal
        import machine32
        button(design,'Setup · V32',lambda:machine32.window(self),SEA,WHITE,side='right')
        button(design,'Carriage',lambda:rehearsal.window(self),WHITE,INK,side='left')
        label(left,textvariable=self.metric,size=11,bold=True).pack(fill='x',pady=(0,7))
        frame=box(left,WHITE)
        frame.pack(fill='both',expand=True)
        self.canvas=tk.Canvas(frame,bg=WHITE,highlightthickness=0)
        self.scroll=ttk.Scrollbar(frame,orient='vertical',command=self.scroll_to)
        self.scroll.pack(side='right',fill='y')
        self.canvas.pack(fill='both',expand=True)
        self.canvas.bind('<Configure>',lambda e:self.draw())
        self.canvas.bind('<Button-1>',self.paint)
        self.canvas.bind('<B1-Motion>',self.paint)
        self.canvas.bind('<ButtonRelease-1>',lambda e:setattr(self,'drawing',False))
        self.canvas.bind('<MouseWheel>',lambda e:self.scroll_to('scroll',-int(e.delta/120)*3,'units'))
        label(left,'Click or drag to paint    /    Dark = selected    /    Pass 1 starts at the bottom',9,MUTED).pack(fill='x',pady=(7,2))
        label(left,'200-NEEDLE BED     /     SIMULATED SELECTION',9,MUTED,True).pack(fill='x',pady=(10,4))
        self.bed=tk.Canvas(left,bg=INK,height=66,highlightthickness=0)
        self.bed.pack(fill='x')
        self.bed.bind('<Configure>',lambda e:self.draw_bed())
        def title(t):
            label(side,t,10,SEA,True).pack(fill='x',padx=16,pady=(14,4))
        title('01    TRANSFER')
        label(side,'Board IP  •  blank for discovery',9,MUTED).pack(fill='x',padx=16)
        self.entry=tk.Entry(side,textvariable=self.ip,bg=PAPER,fg=INK,relief='flat',font=('Consolas',11))
        self.entry.pack(fill='x',padx=16,ipady=5,pady=6)
        button(side,'Send over Wi-Fi',lambda:self.start(True),SEA,WHITE,fill='x',padx=16,pady=3)
        button(side,'Test on this PC',lambda:self.start(False),PAPER,INK,fill='x',padx=16,pady=3)
        self.progress=ttk.Progressbar(side,maximum=100)
        self.progress.pack(fill='x',padx=16,pady=(10,5))
        label(side,textvariable=self.status,size=10,color=INK,wraplength=245,justify='left',height=3).pack(fill='x',padx=16)
        self.stop=button(side,'Cancel transfer',self.cancel.set,WHITE,RED,fill='x',padx=16)
        self.controls.remove(self.stop)
        self.stop.config(state='disabled')
        title('02    PASS REPLAY')
        label(side,textvariable=self.target,size=10,color=MUTED).pack(fill='x',padx=16)
        label(side,textvariable=self.passname,size=12,bold=True).pack(fill='x',padx=16,pady=4)
        line=box(side,WHITE)
        line.pack(fill='x',padx=16,pady=3)
        for t,fn in [('Back',lambda:self.move(-1)),('Play',self.toggle),('Next',lambda:self.move(1))]:
            b=button(line,t,fn,INK,WHITE,side='left',expand=True,fill='x',padx=1)
            if t=='Play':self.play=b
        self.slider=tk.Scale(side,from_=1,to=32,orient='horizontal',showvalue=False,
            command=self.seek,bg=WHITE,troughcolor=GRID,highlightthickness=0,bd=0)
        self.slider.pack(fill='x',padx=16,pady=4)
        label(side,'Replay speed  /  passes per second',9,MUTED).pack(fill='x',padx=16)
        tk.Scale(side,from_=1,to=20,variable=self.speed,orient='horizontal',bg=WHITE,
                 troughcolor=GRID,highlightthickness=0,bd=0).pack(fill='x',padx=16)
        label(side,'Two-tone chart   •   Bottom up\nOne virtual pass per row',9,MUTED,justify='left').pack(side='bottom',anchor='w',padx=16,pady=12)
        self.set_chart(sample(),'Diamonds')
        self.win.protocol('WM_DELETE_WINDOW',self.close)
        self.win.bind('<Control-z>',lambda e:self.undo())
        self.win.bind('<Control-s>',lambda e:self.save())
        self.tick_id=self.win.after(40,self.tick)
        self.head=head
        self.main=main

    def simple(self):
        from simple_mode import Guide
        Guide(self,self.head)

    def allow(self):
        return not self.busy and (not self.dirty or messagebox.askyesno('Unsaved chart','Discard changes to this chart?'))

    def set_chart(self,chart,name,edited=False):
        if not edited and hasattr(self,'guide'):
            import uuid
            if self.guide.pending:self.guide.record()
            self.guide.key=uuid.uuid4().hex
        self.tx_layers=None
        self.chart=chart
        self.name=name
        self.dirty=edited
        self.top=chart.height
        self.pos=0
        self.slider.configure(to=chart.height)
        if not edited:self.history.clear()
        self.invalidate()

    def invalidate(self):
        if hasattr(self,'guide'):self.guide.changed()
        self.result=None
        self.target.set('Local preview')
        self.progress['value']=0
        self.pause()
        self.status.set('Ready to test the current chart.')
        self.win.title('Stitch Studio   /   '+self.name+(' *' if self.dirty else ''))
        self.draw()

    def new(self):
        if not self.allow():return
        w=simpledialog.askinteger('New chart','Stitches across (2–200)',initialvalue=48,minvalue=2,maxvalue=200)
        if not w:return
        h=simpledialog.askinteger('New chart','Rows (1–1024)',initialvalue=32,minvalue=1,maxvalue=1024)
        if h:self.set_chart(sample('Blank',w,h),'Untitled')

    def library(self):
        from gallery import Gallery
        self.gallery=Gallery(self)

    def open(self,library=False,path=None):
        if not self.allow():return
        path=path or filedialog.askopenfilename(initialdir=str(ROOT/'Patterns'),title='Stitch World  •  Select a book and numbered chart' if library else 'Open chart',filetypes=[('Stitch charts and images','*.stitch *.txt *.png *.jpg *.jpeg *.bmp *.gif'),('All files','*')])
        if not path:return
        try:
            data=Chart.read(path)
            self.set_chart(data,(Path(path).parent.name+' ' if Path(path).parent.name.startswith('StitchWorld') else '')+Path(path).stem)
            if Path(path).suffix.lower()=='.stitch':
                import re
                document=json.loads(Path(path).read_text(encoding='utf-8-sig'))
                cols=document.get('colors')
                if document.get('layers'):self.tx_layers=document['layers']
                if isinstance(cols,list) and len(cols)==2 and all(re.fullmatch('#[0-9a-fA-F]{6}',str(v)) for v in cols):self.yarns=cols
        except Exception as e:messagebox.showerror('Cannot load chart',str(e))

    def save(self):
        if self.busy:return
        path=filedialog.asksaveasfilename(defaultextension='.stitch',initialfile=self.name+'.stitch',filetypes=[('Stitch chart','*.stitch')])
        if path:
            try:
                Path(path).write_text(json.dumps({'format':'stitch/1','rows':self.chart.lines,'layers':getattr(self,'tx_layers',None),'colors':getattr(self,'yarns',['#175849','#ffefce'])}),encoding='utf8')
            except OSError as e:
                messagebox.showerror('Cannot save',str(e))
                return
            self.dirty=False
            self.name=Path(path).stem
            self.win.title('Stitch Studio   /   '+self.name)


    def remember(self):
        self.history=(self.history+[self.chart])[-40:]
        self.dirty=True

    def transform(self,mode):
        self.remember()
        lines=self.chart.lines
        if mode=='mirror':lines=tuple(r[::-1] for r in lines)
        elif mode=='flip':lines=lines[::-1]
        else:lines=tuple(r.translate(str.maketrans('.#','#.')) for r in lines)
        self.tx_layers=None
        self.chart=Chart(lines)
        self.invalidate()

    def undo(self):
        if self.history and not self.busy:
            self.set_chart(self.history.pop(),self.name,True)

    def paint(self,e):
        if self.busy or not hasattr(self,'grid'):return
        x,y,s,top,num=self.grid
        j=int((e.x-x)//s)
        i=int((e.y-y)//s)+top
        if not (0<=j<self.chart.width and top<=i<top+num):return
        lines=list(self.chart.lines)
        if e.type==tk.EventType.ButtonPress or not self.drawing:
            self.remember()
            self.ink='.' if lines[i][j]=='#' else '#'
            self.drawing=True
        if lines[i][j]==self.ink:return
        lines[i]=lines[i][:j]+self.ink+lines[i][j+1:]
        self.tx_layers=None
        self.chart=Chart(tuple(lines))
        self.invalidate()

    def scroll_to(self,mode,n,unit=None):
        self.top=int(float(n)*self.chart.height) if mode=='moveto' else self.top+int(n)*(self.grid[4] if unit=='pages' else 1)
        self.draw()

    def draw(self):
        c=self.chart
        if not c:return
        w,h=self.canvas.winfo_width(),self.canvas.winfo_height()
        self.metric.set(f'{c.width} stitches   ×   {c.height} rows      /      Bed positions {c.offset+1}–{c.offset+c.width} of 200')
        if w<100 or h<80:return
        s=max(2,min(26,(w-66)//c.width,max(7,(h-22)//c.height)))
        num=min(c.height,max(1,(h-14)//s))
        self.top=max(0,min(c.height-num,self.top))
        self.scroll.set(self.top/c.height,(self.top+num)/c.height)
        x=(w-c.width*s)//2+10
        y=(h-num*s)//2
        self.grid=x,y,s,self.top,num
        cv=self.canvas
        cv.delete('all')
        cv.create_rectangle(x,y,x+s*c.width,y+s*num,fill='#e1e9e5',outline='')
        for i in range(self.top,self.top+num):
            y0=y+(i-self.top)*s
            row=c.lines[i]
            start=0
            while start<c.width:
                a=row.find('#',start)
                if a<0:break
                b=row.find('.',a)
                if b<0:b=c.width
                cv.create_rectangle(x+a*s,y0,x+b*s,y0+s,fill=BLUE,outline='')
                start=b
            if s>=6:cv.create_line(x,y0,x+s*c.width,y0,fill=WHITE)
            if (c.height-i)%5==0 or c.height-i==1:
                cv.create_text(x-7,y0+s/2,text=c.height-i,fill=MUTED,anchor='e',font=('Segoe UI',8))
        if s>=6:
            for j in range(c.width):
                cv.create_line(x+j*s,y,x+j*s,y+num*s,fill=WHITE)
        py=y+(c.height-1-self.pos-self.top)*s
        if y<=py<y+s*num:
            cv.create_rectangle(x-2,py,x+c.width*s+2,py+s,outline=RED,width=2)
        self.draw_bed()

    def draw_bed(self):
        if not self.chart:return
        b=self.bed
        b.delete('all')
        step=(b.winfo_width()-24)/200
        if step<=0:return
        row=self.chart.lines[-1-self.pos]
        mask=int.from_bytes(self.result[self.pos],'little') if self.result else int(row.replace('#','1').replace('.','0')[::-1],2)<<self.chart.offset
        for i in range(200):
            active=(mask>>i)&1
            x=12+i*step
            b.create_rectangle(x,9 if active else 27,x+max(1,step-1),42,fill=MINT if active else '#627a80',outline='')
        for i in (1,50,100,150,200):
            b.create_text(12+(i-1)*step,54,text=i,fill=WHITE,font=('Segoe UI',8))
        direction='→' if self.pos%2==0 else '←'
        self.passname.set(f'{self.pos+1} / {self.chart.height}   {direction}   {mask.bit_count()} selected')

    def pause(self):
        self.playing=False
        self.play.config(text='Play')

    def toggle(self):
        if self.playing:self.pause()
        else:
            if self.pos==self.chart.height-1:self.jump(0)
            self.playing=True
            self.play.config(text='Pause')
            self.next=time.monotonic()+1/self.speed.get()

    def jump(self,i):
        self.pos=max(0,min(i,self.chart.height-1))
        self.slider.set(self.pos+1)
        row=self.chart.height-1-self.pos
        if hasattr(self,'grid') and not self.top<=row<self.top+self.grid[4]:
            self.top=row-self.grid[4]//2
        self.draw()

    def seek(self,n):
        if int(n)-1!=self.pos:self.jump(int(n)-1)

    def move(self,step):
        self.pause()
        self.jump(self.pos+step)

    def lock(self,busy):
        self.busy=busy
        for b in self.controls+[self.entry,self.slider]:
            b.config(state='disabled' if busy else 'normal')
        self.stop.config(state='normal' if busy else 'disabled')

    def start(self,wifi):
        if self.busy:return
        self.invalidate()
        self.lock(True)
        self.cancel.clear()
        self.status.set('Looking for the board…' if wifi else 'Running local simulation…')
        ip=self.ip.get().strip()
        chart=self.chart
        def report(stage,n):
            if self.cancel.is_set():raise InterruptedError('Transfer cancelled.')
            self.events.put(('progress',stage,n))
        def work():
            try:
                link=Link(ip) if wifi else Local()
                if self.cancel.is_set():
                    link.close()
                    raise InterruptedError('Transfer cancelled.')
                result=run(link,chart,report)
                self.events.put(('done',wifi,link.ip,result))
            except Exception as e:self.events.put(('error',str(e)))
        threading.Thread(target=work,daemon=True).start()

    def tick(self):
        progress=None
        while True:
            try:msg=self.events.get_nowait()
            except queue.Empty:break
            if msg[0]=='progress':progress=msg
            elif msg[0]=='error':
                self.lock(False)
                self.status.set('Stopped. '+msg[1][:106])
            else:
                self.lock(False)
                _,wifi,ip,self.result=msg
                self.target.set('Wi-Fi   /   '+ip if wifi else 'Local simulation')
                self.progress['value']=100
                self.status.set(f'All {len(self.result)} passes matched. Replay uses the returned masks.')
                self.jump(0)
                if len(self.result)>1:self.toggle()
        if progress and self.busy:
            _,stage,n=progress
            self.progress['value']=(50 if stage=='Checking' else 0)+n*50/self.chart.height
            self.status.set(f'{stage} pass {n} of {self.chart.height}')
        if self.playing and time.monotonic()>=self.next:
            self.jump(self.pos+1)
            if self.pos==self.chart.height-1:self.pause()
            self.next=time.monotonic()+1/self.speed.get()
        self.tick_id=self.win.after(40,self.tick)

    def close(self):
        if self.busy:
            self.cancel.set()
            return
        if hasattr(self,'guide'):self.guide.record()
        if self.allow():
            self.win.after_cancel(self.tick_id)
            self.win.destroy()

if __name__=='__main__':
    try:
        from tkinterdnd2 import TkinterDnD,DND_FILES
        win=TkinterDnD.Tk()
    except (ImportError,RuntimeError):
        win=tk.Tk()
    app=Studio(win)
    app.simple()
    if hasattr(win,'drop_target_register') and win.tk.call('package','provide','tkdnd'):
        def dropped(e):
            paths=win.tk.splitlist(e.data)
            if not paths or win.grab_current() or app.busy:return
            before=app.chart
            app.open(path=paths[0])
            if app.guide.active and before is not app.chart:app.guide.colors()
        win.drop_target_register(DND_FILES)
        win.dnd_bind('<<Drop>>',dropped)
    win.mainloop()


