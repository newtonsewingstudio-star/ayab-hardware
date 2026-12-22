"""Chart composition and local stockinette visualization."""
import tkinter as tk
from tkinter import ttk,colorchooser
from PIL import Image,ImageTk,ImageColor
from math import sin,cos,sqrt,pi
from stitch import Chart

MODES=['Above','Below','Left','Right','Overlay','Repeat only']

def combine(base, motif, mode, across, down, x, y):
    w,h=len(motif[0])*across,len(motif)*down
    W,H=len(base[0]),len(base)
    if mode in ('Above','Below'):
        size=max(W,x+w),H+h+y
        bx,by=0,h+y if mode=='Above' else 0
        if mode=='Below':y+=H
    elif mode in ('Left','Right'):
        size=W+w+x,max(H,y+h)
        bx,by=w+x if mode=='Left' else 0,0
        if mode=='Right':x+=W
    elif mode=='Overlay':
        size=max(W,x+w),max(H,y+h)
        bx=by=0
    else:
        base=[]
        size=x+w,y+h
        bx=by=0
    W,H=size
    if W>200 or H>1024:raise ValueError(f'{W} × {H} exceeds 200 stitches or 1024 rows')
    result=[['.']*W for _ in range(H)]
    for j,row in enumerate(base):result[j+by][bx:bx+len(row)]=row
    for j,row in enumerate(motif*down):
        for i,c in enumerate(row*across):
            if c=='#':result[y+j][x+i]=c
    return Chart(tuple(map(''.join,result)))

def relief():
    # Two curved legs, a shaded crown and fine twisted plies.
    tile=Image.new('RGBA',(64,52))
    for j in range(52):
        t=(j+.5)/52
        for i in range(64):
            x=(i+.5)/64-.5
            side=1 if x>0 else -1
            u=(abs(x)-(.36-.24*t+.025*sin(2*pi*t)))/.213
            light=-.6
            if abs(u)<1:
                z=sqrt(1-u*u)
                wave=2*pi*(3.4*t+u*.88)
                light=(-.44+.62*z-.16*u*side+.052*cos(wave)+.026*sin(6*wave)
                       -.26*abs(2*t-1)**5)
            tile.putpixel((i,j),((255,)*3 if light>0 else (0,)*3)+(int(abs(light)*255),))
    return tile

def textile(lines,colors,scale):
    w,h=len(lines[0]),len(lines)
    a,b=max(1,round(w*scale)),max(1,round(h*scale*.8125))
    if scale<5:
        im=Image.new('RGB',(w,h))
        pal=list(map(ImageColor.getrgb,colors))
        im.putdata([pal[c=='.'] for row in lines for c in row])
        return im.resize((a,b),Image.Resampling.NEAREST)
    tex=relief()
    tiles={}
    for c,color in zip('#.',colors):
        tile=Image.new('RGB',tex.size,color)
        tile.paste(tex,mask=tex.getchannel('A'))
        tiles[c]=tile.resize((scale,round(scale*.8125)),Image.Resampling.LANCZOS)
    dy=tiles['#'].height
    im=Image.new('RGB',(scale*w,dy*h))
    for j,row in enumerate(lines):
        for i,c in enumerate(row):im.paste(tiles[c],(i*scale,j*dy))
    return im

def layout(app,motif,name,parent=None):
    if app.busy:return
    app.pause()
    win=tk.Toplevel(parent or app.win)
    win.title('Layout designer • '+name)
    win.grab_set()
    if parent is None:
        def choose():
            win.destroy()
            app.library()
        ttk.Button(win,text='Choose another pattern from library',command=choose).pack(pady=5)
    base=app.chart.lines
    mode=ttk.Combobox(win,values=MODES,state='readonly')
    mode.set('Repeat only' if parent is None else 'Below')
    ttk.Label(win,text='Position relative to current chart').pack(pady=6)
    mode.pack()
    bar=ttk.Frame(win)
    bar.pack(padx=16,pady=10)
    fields=[]
    for i,label in enumerate(['Across','Down','Shift right','Shift down']):
        ttk.Label(bar,text=label).grid(row=0,column=i)
        v=tk.StringVar(value='1' if i<2 else '0')
        ttk.Spinbox(bar,from_=int(i<2),to=1024,width=10,textvariable=v).grid(row=1,column=i,padx=6)
        fields.append(v)
    ttk.Label(win,text='Offsets use stitches and rows. Overlay adds dark stitches.').pack()
    pic=tk.Label(win,width=540,height=340,bg='#eeeae1')
    pic.image=ImageTk.PhotoImage(Image.new('RGB',(1,1),'#eeeae1'))
    pic.config(image=pic.image)
    pic.pack(padx=16,pady=8)
    status=ttk.Label(win)
    status.pack()
    def apply():
        app.remember()
        app.set_chart(win.output,app.name,True)
        win.destroy()
        if parent:parent.destroy()
        if getattr(getattr(app,'guide',None),'active',False):app.guide.colors()
    ok=ttk.Button(win,text='Apply layout',command=apply)
    ok.pack(pady=12)
    def refresh(*_):
        try:
            vals=[int(v.get()) for v in fields]
            if min(vals[:2])<1 or min(vals)<0:raise ValueError()
            out=combine(base,motif.lines,mode.get(),*vals)
        except ValueError as err:
            status.config(text=str(err) or 'Enter valid whole numbers')
            ok.config(state='disabled')
            return
        win.output=out
        scale=min(28,540/out.width,410/out.height)
        pic.image=ImageTk.PhotoImage(textile(out.lines,getattr(app,'yarns',['#175849','#ffefce']),int(scale) if scale>=1 else scale))
        pic.config(image=pic.image)
        status.config(text=f'{out.width} stitches × {out.height} rows')
        ok.config(state='normal')
    for v in fields:v.trace_add('write',refresh)
    mode.bind('<<ComboboxSelected>>',refresh)
    refresh()

def viewer(app,simulate=False):
    app.pause()
    lines=app.chart.lines
    h,w=len(lines),len(lines[0])
    win=tk.Toplevel(app.win)
    win.title('Virtual machine • Local simulation' if simulate else 'Stockinette preview')
    win.grab_set()
    win.geometry('900x680')
    bar=ttk.Frame(win)
    bar.pack(fill='x',pady=8)
    if not hasattr(app,'yarns'):app.yarns=['#175849','#ffefce']
    def yarn(i):
        color=colorchooser.askcolor(app.yarns[i],parent=win)[1]
        if color:
            app.yarns[i]=color
            buttons[i].config(bg=color)
            rebuild()
    buttons=[]
    for i in range(2):
        b=tk.Button(bar,text='Yarn '+str(i+1),bg=app.yarns[i],fg='white' if i==0 else 'black',command=lambda i=i:yarn(i))
        b.pack(side='left',padx=6)
        buttons.append(b)
    zoom=tk.StringVar(value='Fit')
    z=ttk.Combobox(bar,values=['Fit','12 px','24 px','40 px'],textvariable=zoom,state='readonly',width=9)
    z.pack(side='right',padx=8)
    status=ttk.Label(bar)
    status.pack(pady=5)
    frame=ttk.Frame(win)
    frame.pack(fill='both',expand=True)
    c=tk.Canvas(frame,bg='#eae7df',highlightthickness=0)
    for axis in 'xy':
        sb=ttk.Scrollbar(frame,orient='horizontal' if axis=='x' else 'vertical',command=getattr(c,axis+'view'))
        sb.pack(side='bottom' if axis=='x' else 'right',fill=axis)
        c.config(**{axis+'scrollcommand':sb.set})
    c.pack(fill='both',expand=True)
    pos=tk.IntVar(value=1 if simulate else h)
    speed=tk.IntVar(value=5)
    task=None
    def show(*_):
        if not hasattr(c,'photo'):return
        n=pos.get()
        a,b=c.photo.width(),c.photo.height()
        x=max(0,(c.winfo_width()-a)//2)
        y=max(46,(c.winfo_height()-b)//2)
        c.delete('all')
        c.config(scrollregion=(0,0,max(a,c.winfo_width()),max(y+b+10,c.winfo_height())))
        c.create_image(x,y,anchor='nw',image=c.photo)
        status.config(text=f'{w} stitches × {h} rows')
        if simulate:
            edge=y+b-round(b*n/h)
            c.create_rectangle(x,y,x+a,edge,fill='#eae7df',outline='')
            c.create_rectangle(x,edge-15,x+a,edge,fill='#193b38',outline='')
            for j,ch in enumerate(lines[-n]):
                if ch=='#':c.create_line(x+(j+.5)*a/w,edge-13,x+(j+.5)*a/w,edge-2,fill='#a7efcf')
            end=x+a if n%2 else x
            c.create_rectangle(max(0,end-32 if n%2 else end),edge-35,end if n%2 else end+32,edge-15,fill='#d76a40',outline='')
            status.config(text=f'Pass {n} / {h}   {"→" if n%2 else "←"}   {lines[-n].count("#")} selected')
            c.yview_moveto(max(0,edge-70)/max(y+b+10,c.winfo_height()))
    def rebuild(*_):
        scale=min(48,(c.winfo_width()-4)/w,(c.winfo_height()-60)/(h*.82)) if zoom.get()=='Fit' else int(zoom.get().split()[0])
        scale=max(.01,scale)
        # Bound the backing image for long projects.
        scale=min(scale,(12000000/(w*h))**.5)
        c.photo=ImageTk.PhotoImage(textile(lines,app.yarns,int(scale) if scale>=1 else scale))
        show()
    z.bind('<<ComboboxSelected>>',rebuild)
    c.bind('<Configure>',rebuild)
    def stop():
        nonlocal task
        if task:win.after_cancel(task)
        task=None
        play.config(text='Play')
    def step(delta):
        stop()
        pos.set(max(1,min(h,pos.get()+delta)))
        show()
    def tick():
        nonlocal task
        if pos.get()>=h:return stop()
        pos.set(pos.get()+1)
        show()
        task=win.after(1000//speed.get(),tick)
    def toggle():
        nonlocal task
        if task:return stop()
        if pos.get()==h:step(-h)
        play.config(text='Pause')
        task=win.after(1000//speed.get(),tick)
    if simulate:
        controls=ttk.Frame(win)
        controls.pack(fill='x',pady=10)
        status.config(font=('Segoe UI',16,'bold'))
        def full():
            win.attributes('-fullscreen',not bool(win.attributes('-fullscreen')))
            expand.config(text='Exit full screen' if win.attributes('-fullscreen') else 'Full screen')
        expand=ttk.Button(controls,text='Full screen',command=full)
        expand.pack(side='left')
        win.bind('<Escape>',lambda e:full() if win.attributes('-fullscreen') else win.destroy())
        play=ttk.Button(controls,text='Play',command=toggle)
        play.pack(side='left')
        for label,v in [('Reset',-h),('Back',-1),('Next',1)]:
            ttk.Button(controls,text=label,command=lambda v=v:step(v)).pack(side='left')
        tk.Scale(controls,variable=speed,from_=1,to=20,orient='horizontal',label='Passes / sec').pack(side='right')
        tk.Scale(controls,variable=pos,from_=1,to=h,orient='horizontal',command=show).pack(fill='x',expand=True)
        if getattr(getattr(app,'guide',None),'active',False):
            win.after(250,toggle)
    ttk.Label(win,text='Two-color stockinette approximation   •   Local only').pack(pady=6)

