"""Guided local project workflow."""
import json, uuid
from pathlib import Path
import tkinter as tk
from tkinter import colorchooser, simpledialog
from PIL import ImageTk
from loom import textile,viewer
from stitch import Chart,sample

GREEN='#15594e'
INK='#193e39'
PAPER='#f7f5ed'
SOFT='#deeee5'
FILE=Path(__file__).parent/'work'/'recent-projects.json'

class Guide:
    def __init__(self,a,head):
        self.a=a
        a.guide=self
        a.yarns=['#175849','#ffefce']
        self.active=False
        self.pending=None
        self.recent=[]
        self.key=uuid.uuid4().hex
        self.frame=tk.Frame(a.win,bg=PAPER)
        self.btn(head,'Simple Mode',self.home,SOFT).pack(side='right',padx=8)
        self.notice=tk.StringVar(value='Saved on this computer')
        try:
            if FILE.exists():
                self.recent=json.loads(FILE.read_text(encoding='utf8'))
                if self.recent:self.restore(self.recent[0])
        except (ValueError,KeyError,OSError,TypeError):
            self.recent=[]
            self.notice.set('Could not read recent projects. Save a copy.')
        self.home()

    def changed(self):
        if self.pending:self.a.win.after_cancel(self.pending)
        self.pending=self.a.win.after(400,self.record)

    def record(self):
        if self.pending:self.a.win.after_cancel(self.pending)
        self.pending=None
        a=self.a
        item=dict(key=self.key,name=a.name,rows=list(a.chart.lines),colors=a.yarns[:])
        if getattr(a,'tx_layers',None):item['layers']=a.tx_layers
        self.recent=([item]+[r for r in self.recent if r['key']!=self.key])[:6]
        try:
            tmp=FILE.with_suffix('.tmp')
            tmp.write_text(json.dumps(self.recent),encoding='utf8')
            tmp.replace(FILE)
            self.notice.set('Saved on this computer')
        except OSError:self.notice.set('Could not autosave. Use Save a copy.')

    def restore(self,r):
        chart=Chart(tuple(r['rows']))
        if self.pending:self.record()
        self.a.yarns=r['colors'][:]
        self.a.set_chart(chart,r['name'])
        self.a.tx_layers=r.get('layers')
        self.key=r['key']
        self.base=chart

    def btn(self,p,text,fn,bg='white'):
        return tk.Button(p,text=text,command=fn,font=('Segoe UI',11,'bold'),bg=bg,
            fg='white' if bg==GREEN else INK,relief='flat',bd=0,padx=14,pady=10,
            cursor='hand2',activebackground='#bddcd1')

    def home(self):
        if self.a.busy:return
        self.a.pause()
        self.a.head.pack_forget()
        self.a.main.pack_forget()
        self.a.win.focus_set()
        self.a.win.bind('<Control-z>',lambda e:self.undo() if self.step in ('draw','colors') else None)
        self.a.win.bind('<Control-s>',lambda e:self.export())
        self.active=True
        self.base=self.a.chart
        self.page('home')

    def advanced(self):
        self.active=False
        self.frame.place_forget()
        self.a.head.pack(fill='x')
        self.a.main.pack(fill='both',expand=True,padx=20,pady=16)
        self.a.win.bind('<Control-z>',lambda e:self.a.undo())
        self.a.win.bind('<Control-s>',lambda e:self.a.save())
        self.a.draw()

    def page(self,step):
        if step=='preview' and self.step not in ('size','preview'):self.base=self.a.chart
        self.step=step
        a=self.a
        f=self.frame
        f.place(x=0,y=0,relwidth=1,relheight=1)
        f.lift()
        for child in f.winfo_children():child.destroy()
        import studio_shell as shell
        self.record()
        area=shell.attach(self,step)
        if area is None:return
        PAPER=self.paper
        INK='#f2f1e8' if PAPER=='#152724' else '#193e39'
        content=tk.Frame(area,bg=PAPER)
        content.pack(fill='both',expand=True,pady=3)
        left=tk.Frame(content,bg=PAPER,width=375)
        left.pack(side='left',fill='y',padx=(0,26))
        left.pack_propagate(False)
        surface='#223a34' if PAPER=='#152724' else 'white'
        right=tk.Frame(content,bg=surface)
        right.pack(fill='both',expand=True)
        self.examples=[]
        self.caption=tk.Label(right,bg=surface,fg=INK,font=('Segoe UI',12,'bold'),wraplength=278)
        self.caption.pack(side='bottom',pady=16)
        self.pic=tk.Label(right,bg='#edeae0')
        self.pic.pack(fill='both',expand=True,padx=14,pady=(14,0))
        self.pic.bind('<Configure>',lambda e:self.preview())
        def line(t,size=11):
            tk.Label(left,text=t,bg=PAPER,fg=INK,wraplength=358,justify='left',font=('Georgia' if size>15 else 'Segoe UI',size)).pack(anchor='w',pady=6)
        def action(t,fn,bg='white'):
            b=self.btn(left,t,fn,bg)
            b.config(pady=5)
            if bg=='white' and surface!='white':b.config(bg=surface,fg=INK)
            b.pack(fill='x',pady=3)
            return b
        def nav(back,fn,title='Next'):
            row=tk.Frame(left,bg=PAPER)
            row.pack(side='bottom',fill='x',pady=5)
            self.btn(row,'Back',back).pack(side='left')
            self.btn(row,title,fn,GREEN).pack(side='right')
        if step=='draw':
            line('Draw a pattern',23)
            line('Click squares on the right to add or remove stitches.')
            self.pic.bind('<Button-1>',self.paint)
            action('Undo',self.undo)
            self.transforms(left)
            nav(self.home,self.colors,'Next  ·  Colors')
        elif step=='colors':
            line('1 of 3   /   Yarn')
            line('Pick your colors',23)
            shell.yarn_bar(self,left)
            for i,t in enumerate(['Pattern yarn','Background yarn']):
                b=action(t+'     '+a.yarns[i],lambda i=i:self.pick(i),a.yarns[i])
                b.config(fg='white' if sum(bytes.fromhex(a.yarns[i][1:]))<375 else '#193e39')
            action('Swap colors',self.swap)
            if (a.chart.width,a.chart.height)==(16,12):action('Edit squares',lambda:self.page('draw'))
            self.transforms(left)
            nav(self.home,lambda:self.page('size'),'Next  ·  Size')
        elif step=='size':
            line('2 of 3   /   Size')
            line('Repeat your pattern',23)
            line('Use 1 in both directions to keep the original size.')
            self.reps=[]
            self.valid=True
            for t,m in [('Across',200//self.base.width),('Down',1024//self.base.height)]:
                line(t)
                v=tk.StringVar(value=str((a.chart.width//self.base.width if not self.reps else a.chart.height//self.base.height) or 1))
                tk.Spinbox(left,from_=1,to=m,textvariable=v,font=('Segoe UI',15),width=10).pack(anchor='w')
                self.reps.append(v)
                v.trace_add('write',self.resize)
            nav(self.colors,lambda:self.valid and self.page('preview'),'Next  ·  Preview')
        else:
            line('3 of 3   /   Preview')
            line('Preview your pattern',24)
            line('Send this pattern to the board for verification, or watch a practice run here. Needle outputs are disabled.')
            action('Send over Wi-Fi',self.transfer,GREEN)
            action('Change colors or size',self.colors)
            action('Look closer',lambda:viewer(a))
            nav(lambda:self.page('size'),lambda:viewer(a,True),'Start simulation')
        self.record()

    def preview(self):
        a=self.a
        w,h=self.pic.winfo_width()-6,self.pic.winfo_height()-6
        if min(w,h)<8:return
        scale=min(48,w/a.chart.width,h/a.chart.height/.84)
        if self.step=='draw':
            from PIL import Image,ImageDraw
            s=max(1,min(w//a.chart.width,h//a.chart.height))
            im=Image.new('RGB',(s*a.chart.width,s*a.chart.height),'white')
            draw=ImageDraw.Draw(im)
            for j,row in enumerate(a.chart.lines):
                for i,c in enumerate(row):draw.rectangle((s*i,s*j,s*(i+1)-2,s*(j+1)-2),fill=a.yarns[c=='.'])
        else:im=textile(a.chart.lines,a.yarns,int(scale) if scale>=1 else scale)
        if self.examples:
            from PIL import ImageOps,Image
            source=im.convert('RGB')
            source.thumbnail((68,38),Image.Resampling.NEAREST)
            for button,op in self.examples:
                example=ImageOps.mirror(source) if op=='mirror' else ImageOps.flip(source) if op=='flip' else None
                if example is None:
                    from PIL import ImageColor
                    sums=[a+b for a,b in zip(*map(ImageColor.getrgb,a.yarns))]
                    example=source.point([max(0,min(255,total-k)) for total in sums for k in range(256)])
                button.image=ImageTk.PhotoImage(example)
                button.config(image=button.image,compound='top',pady=5)
        self.pic.image=ImageTk.PhotoImage(im)
        self.pic.config(image=self.pic.image)
        self.caption.config(text=f'{a.name}   ·   {a.chart.width} stitches × {a.chart.height} rows')

    def browse(self):
        self.record()
        self.a.library()
        self.a.gallery.win.grab_set()

    def create(self):
        name=simpledialog.askstring('New pattern','Name your pattern',initialvalue='My pattern',parent=self.a.win)
        if not name:return
        self.record()
        self.a.set_chart(sample('Blank',16,12),name[:50])
        self.page('draw')

    def paint(self,e):
        im=self.pic.image
        s=im.width()//16
        x=(e.x-(self.pic.winfo_width()-im.width())//2)//s
        y=(e.y-(self.pic.winfo_height()-im.height())//2)//s
        if 0<=x<16 and 0<=y<12:
            rows=list(self.a.chart.lines)
            row=rows[y]
            rows[y]=row[:x]+('#' if row[x]=='.' else '.')+row[x+1:]
            self.a.remember()
            self.a.set_chart(Chart(tuple(rows)),self.a.name,True)
            self.preview()

    def undo(self):
        if self.step=='draw' and self.a.history and (self.a.history[-1].width,self.a.history[-1].height)!=(16,12):return
        self.a.undo()
        self.base=self.a.chart
        self.preview()

    def transforms(self,p):
        row=tk.Frame(p,bg=self.paper)
        row.pack(fill='x',pady=6)
        for op,label in [('mirror','↔ Mirror'),('flip','↕ Flip'),('invert','◐ Invert')]:
            button=self.btn(row,label,lambda op=op:self.transform(op),SOFT)
            button.pack(side='left',expand=True,fill='x',padx=2)
            self.examples.append((button,op))

    def transform(self,op):
        self.a.transform(op)
        self.base=self.a.chart
        self.preview()

    def colors(self):
        self.base=self.a.chart
        self.page('colors')

    def resize(self,*_):
        try:
            x,y=[int(v.get()) for v in self.reps]
            if not (1<=x<=200//self.base.width and 1<=y<=1024//self.base.height):raise ValueError()
        except ValueError:
            self.valid=False
            self.caption.config(text='Use whole repeats within 200 stitches and 1024 rows.')
            return
        self.valid=True
        self.a.remember()
        self.a.set_chart(Chart(tuple(r*x for r in self.base.lines)*y),self.a.name,True)
        self.preview()

    def pick(self,i):
        value=colorchooser.askcolor(self.a.yarns[i],parent=self.a.win)[1]
        if value:
            self.a.yarns[i]=value
            self.page('colors')

    def swap(self):
        self.a.yarns.reverse()
        self.page('colors')

    def resume(self,r):
        self.restore(r)
        self.colors()

    def open(self):
        old=self.a.chart
        self.a.open()
        if old is not self.a.chart:self.colors()

    def transfer(self):
        a=self.a
        if a.busy:return
        win=tk.Toplevel(a.win)
        win.title('Send over Wi-Fi')
        win.transient(a.win)
        win.configure(bg=PAPER)
        win.grab_set()
        tk.Label(win,text='Board verification only  ·  No needle movement',bg=PAPER,fg=INK,font=('Segoe UI',12,'bold')).pack(padx=24,pady=14)
        tk.Label(win,textvariable=a.status,bg=PAPER,fg=INK,wraplength=400).pack(padx=16,pady=10)
        def close():
            if a.busy:
                a.cancel.set()
                button.config(text='Cancelling…',state='disabled')
            else:win.destroy()
        button=self.btn(win,'Cancel transfer',close,GREEN)
        button.pack(pady=14)
        win.protocol('WM_DELETE_WINDOW',close)
        def poll():
            if a.busy:win.after(60,poll)
            else:
                a.pause()
                button.config(text='Done',state='normal')
                if a.result:a.status.set(f'Board verified all {len(a.result)} rows over Wi-Fi.')
        a.start(True)
        poll()

    def export(self):
        self.a.save()
        self.record()
        self.page(self.step)

