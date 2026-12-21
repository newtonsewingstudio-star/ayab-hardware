"""Visual library for the local Stitch World collections."""
import tkinter as tk
from tkinter import ttk
import gzip,json,base64,io
from pathlib import Path
from PIL import Image,ImageTk
from stitch import Chart

ROOT=Path(__file__).parent
BOOKS=['Book I','Book II','Book III','Extras','KH910','Superba']
DIRS=['StitchWorld','StitchWorld2','StitchWorld3','StitchWorldExtras','KH910','Superba']
INK='#183b38'
PAPER='#f5f3ea'
TEAL='#146255'

def chart(record):
    b,n,w,h,pal,data,_=record
    return Chart(tuple(''.join('#' if c!='0' or len(pal)==1 else '.' for c in data[i:i+w])*(2 if w==1 else 1)
                       for i in range(0,len(data),w)))

def picture(record,width=180,height=118,mask=False):
    b,n,w,h,pal,data,_=record
    if not pal:
        img=Image.open(io.BytesIO(base64.b64decode(data))).convert('RGB')
        img.thumbnail((width,height))
        dst=Image.new('RGB',(width,height),PAPER)
        dst.paste(img,((width-img.width)//2,(height-img.height)//2))
        return dst
    if mask or len(pal)==2:
        pal=['#ffefce' if i==0 and len(pal)>1 else '#18544e' for i in range(len(pal))]
    colors=[bytes.fromhex(c[1:]) for c in pal]
    im=Image.frombytes('RGB',(w,h),b''.join(colors[int(c)] for c in data))
    scale=min(width/w,height/h)
    if scale>=2:
        scale=min(12,int(scale))
        tile=im.resize((w*scale,h*scale),Image.Resampling.NEAREST)
        out=Image.new('RGB',(width,height),'#f5f4ed')
        for x in range(0,width,tile.width):
            for y in range(0,height,tile.height):out.paste(tile,(x,y))
        return out
    out=Image.new('RGB',(width,height),'#eeeee6')
    tile=im.resize((max(1,round(w*scale)),max(1,round(h*scale))),Image.Resampling.NEAREST)
    out.paste(tile,((width-tile.width)//2,(height-tile.height)//2))
    return out

class Gallery:
    def __init__(self,app):
        self.app=app
        self.all=json.loads(gzip.decompress((ROOT/'work/catalog.json.gz').read_bytes()))
        win=self.win=tk.Toplevel(app.win)
        win.title('Stitch Studio  /  Pattern library')
        win.configure(bg=PAPER)
        win.geometry(f'{min(1050,win.winfo_screenwidth()-40)}x{min(790,win.winfo_screenheight()-90)}')
        win.minsize(780,560)
        bar=tk.Frame(win,bg=INK)
        bar.pack(fill='x')
        tk.Label(bar,text='Patterns',font=('Georgia',19,'bold'),bg=INK,fg='white').pack(side='left',padx=20,pady=14)
        self.unique=tk.BooleanVar()
        ttk.Checkbutton(bar,text='Hide duplicates',variable=self.unique,command=self.filter).pack(side='right',padx=8)
        self.query=tk.StringVar()
        tk.Entry(bar,textvariable=self.query,width=9,font=('Segoe UI',12)).pack(side='right',padx=(4,18))
        tk.Label(bar,text='Pattern no.',bg=INK,fg='white').pack(side='right')
        self.book=ttk.Combobox(bar,values=['All books']+BOOKS,state='readonly',width=14,font=('Segoe UI',11))
        self.book.current(0)
        self.book.pack(side='right',padx=18)
        self.book.bind('<<ComboboxSelected>>',self.filter)
        self.query.trace_add('write',self.filter)
        nav=tk.Frame(win,bg=PAPER)
        nav.pack(side='bottom',fill='x',padx=14,pady=10)
        self.prev=self.button(nav,'‹ Previous',lambda:self.turn(-1))
        self.prev.pack(side='left')
        self.next=self.button(nav,'Next ›',lambda:self.turn(1))
        self.next.pack(side='right')
        self.status=tk.Label(nav,bg=PAPER,fg=INK,font=('Segoe UI',11))
        self.status.pack(pady=7)
        self.grid=tk.Frame(win,bg=PAPER)
        self.grid.pack(fill='both',expand=True,padx=10,pady=(8,0))
        for i in range(4):self.grid.columnconfigure(i,weight=1,uniform='c')
        for i in range(3):self.grid.rowconfigure(i,weight=1,uniform='r')
        self.page=0
        self.pending=None
        self.grid.bind('<Configure>',self.resize)
        win.bind('<Right>',lambda e:self.turn(1))
        win.bind('<Left>',lambda e:self.turn(-1))
        win.bind('<MouseWheel>',lambda e:self.turn(-1 if e.delta>0 else 1))
        win.bind('<Escape>',lambda e:win.destroy())
        self.filter()

    def button(self,parent,text,cmd):
        return tk.Button(parent,text=text,command=cmd,bg=TEAL,fg='white',font=('Segoe UI',11,'bold'),
                         relief='flat',cursor='hand2',padx=14,pady=5)

    def resize(self,event):
        if self.pending:self.win.after_cancel(self.pending)
        self.pending=self.win.after(100,self.render)

    def filter(self,*args):
        b=self.book.current()-1
        q=self.query.get().strip().lstrip('#')
        self.items=[r for r in self.all if (not self.unique.get() or not r[6]) and (b<0 or r[0]==b) and (not q or str(r[1])==q.lstrip('0'))]
        self.page=0
        self.render()

    def turn(self,d):
        n=self.page+d
        if 0<=n*12<len(self.items):
            self.page=n
            self.render()

    def caption(self,r):
        size='Photo only' if not r[4] else ('Blank source' if r[:2]==[5,493] else f'{r[2]} × {r[3]}')
        return f'{BOOKS[r[0]]} #{r[1]:03} · '+('Duplicate' if r[6] else size)

    def render(self):
        if not self.grid.winfo_exists():return
        for child in self.grid.winfo_children():child.destroy()
        start=self.page*12
        rows=self.items[start:start+12]
        self.prev.config(state='normal' if start else 'disabled')
        self.next.config(state='normal' if start+12<len(self.items) else 'disabled')
        self.status.config(text=f'{start+1}–{start+len(rows)} of {len(self.items):,}    •    Click a swatch to enlarge' if rows else 'No matches. Clear the number or choose All books.')
        w=max(130,self.grid.winfo_width()//4-26)
        h=max(64,self.grid.winfo_height()//3-58)
        for i,r in enumerate(rows):
            im=ImageTk.PhotoImage(picture(r,w,h))
            b=tk.Button(self.grid,image=im,compound='top',relief='flat',bg='white',fg=INK,
                        activebackground='#d4e9df',font=('Segoe UI',10,'bold'),cursor='hand2',
                        text=self.caption(r),
                        command=lambda rec=r:self.detail(rec))
            b.image=im
            b.grid(row=i//4,column=i%4,padx=5,pady=5,sticky='nsew')

    def detail(self,r):
        win=tk.Toplevel(self.win)
        name=f'{BOOKS[r[0]]} #{r[1]:03}'
        win.title(name)
        win.configure(bg=PAPER)
        win.transient(self.win)
        win.grab_set()
        tk.Label(win,text=name,font=('Georgia',17,'bold'),fg=INK,bg=PAPER).pack(pady=10)
        im=ImageTk.PhotoImage(picture(r,530,min(390,win.winfo_screenheight()-260)))
        lab=tk.Label(win,image=im,bg=PAPER)
        lab.image=im
        lab.pack(padx=18)
        if not r[4] or r[:2]==[5,493]:
            msg='Photo reference only. No digital stitch chart.' if not r[4] else 'The publisher supplied an empty white chart.'
            tk.Label(win,text=msg,bg=PAPER,fg=INK).pack(pady=8)
            self.button(win,'Back to gallery',win.destroy).pack(pady=10)
            return
        if r[6]:tk.Label(win,text='Exact match to '+r[6],bg=PAPER,fg=TEAL).pack()
        tk.Label(win,text=f'{r[2]} stitches × {r[3]} rows   •   {len(r[4])} source colors   •   Repeats shown for small designs',bg=PAPER,fg=INK).pack(pady=8)
        def open_it():
            win.grab_release()
            if self.app.allow():
                self.app.set_chart(chart(r),name)
                self.win.destroy()
                self.app.win.lift()
            elif win.winfo_exists():win.grab_set()
        self.button(win,'Open two-tone chart',open_it).pack(side='right',padx=16,pady=12)
        self.button(win,'Back to gallery',win.destroy).pack(side='left',padx=16,pady=12)
        win.bind('<Escape>',lambda e:win.destroy())
