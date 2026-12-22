"""Studio home and guided navigation."""
from pathlib import Path
import tkinter as tk
from tkinter import simpledialog
from PIL import Image,ImageTk,ImageDraw
import json
from loom import textile,layout

PREFS=Path(__file__).parent/'work'/'studio-display.json'
CATEGORIES=['Fair Isle','Checks','Diagonals','Wide bands','Vertical stripes','Mirror symmetry','Sparse motifs','Lace','Studio Originals']
PAIRS=[['#15584e','#fff0ce'],['#a94c39','#ffe8cd'],['#354d78','#cfdef0'],['#775672','#f3dbe0'],['#996421','#ffedb5'],['#426553','#dbe9c6']]

def prefs():
    try:return json.loads(PREFS.read_text(encoding='utf8'))
    except (OSError,ValueError):return {}

def update(**changes):
    v=prefs()
    v.update(changes)
    PREFS.write_text(json.dumps(v),encoding='utf8')

def pattern(k):
    def pixel(x,y):
        a,b=abs(x%16-7.5),abs(y%16-7.5)
        return [(a==b or a<1 or b<1 or a+b==6) and a+b<9 or a+b>13,((x>>2)+(y>>2))%2,(x+y)%9<4,
          a+b in (6,7) or a+b<3 or b>7 or a+b>=13,x%7<3,a+b%4<4 or a+b==9,a+b<2 or a+b>13,
          abs(x%8-3.5)+abs(y%8-3.5)==3,a+b in (7,8,3) or a+b>=14][k]
    return [''.join('#' if pixel(x,y) else '.' for x in range(48)) for y in range(32)]

def fabric(rows,colors,w,h,s):
    unit=round(s*.8125)
    swatch=[(rows[i%len(rows)]*(1+w//(len(rows[0])*s)))[:w//s+1] for i in range(h//unit+1)]
    return textile(swatch,colors,s).crop((0,0,w,h))

def rounded(img,r=16,bottom=True):
    w,h=img.size
    mask=Image.new('L',(w*2,h*2))
    ImageDraw.Draw(mask).rounded_rectangle((0,0,w*2-1,h*2-1+(0 if bottom else 2*r)),2*r,fill=255)
    result=img.copy()
    result.putalpha(mask.resize(img.size,Image.Resampling.LANCZOS))
    return result

def logo():
    im=Image.new('RGBA',(100,100))
    d=ImageDraw.Draw(im)
    d.ellipse((7,16,84,92),outline='#afe1c3',width=5)
    for points in [(14,35,39,36,60,50,77,73),(28,23,58,32,78,53),(13,55,36,57,55,74,62,87),(22,73,35,68),(66,37,92,6),(72,43,96,22)]:
        d.line(points,fill='#afe1c3',width=5,joint='curve')
    return ImageTk.PhotoImage(im.resize((38,38),Image.Resampling.LANCZOS))

def yarn_bar(g,parent):
    bar=tk.Frame(parent,bg=g.paper)
    bar.pack(fill='x',pady=3)
    def setpair(pair):
        g.a.yarns=pair[:]
        g.page('colors')
    for pair in PAIRS:
        im=Image.new('RGB',(36,36),pair[0])
        ImageDraw.Draw(im).polygon([(0,36),(36,0),(36,36)],fill=pair[1])
        b=tk.Button(bar,bg=g.paper,bd=0,activebackground=g.paper,cursor='hand2',command=lambda pair=pair:setpair(pair))
        b.image=ImageTk.PhotoImage(rounded(im,18))
        b.config(image=b.image)
        b.pack(side='left',padx=7)

def attach(g,step):
    a=g.a
    f=g.frame
    dark=prefs().get('dark',False)
    bg,card,ink,sub,hero,key=('#152724','#223a34','#f2f1e8','#bed0c7','#29463e','#93d9bf') if dark else ('#f7f6f1','#ffffff','#183b35','#526861','#e0ece3','#15594e')
    g.paper=bg
    f.config(bg=bg)
    nav='#123e38'
    rail=tk.Frame(f,bg=nav,width=186)
    rail.pack(side='left',fill='y')
    rail.pack_propagate(False)
    def button(p,name,fn,color=card,fg=ink):
        b=tk.Button(p,text=name,command=fn,font=('Segoe UI',10,'bold'),bg=color,fg=fg,
            activebackground='#b4d9c8',activeforeground='#123e38',relief='flat',bd=0,
            padx=13,pady=9,cursor='hand2')
        return b
    def text(p,t,b=bg,c=ink,font=('Segoe UI',11),**opts):
        return tk.Label(p,text=t,bg=b,fg=c,font=font,anchor='w',justify='left',**opts)
    brand=button(rail,' Stitch Studio',g.home,nav,'#fff6dc')
    brand.image=logo()
    brand.config(image=brand.image,compound='left',font=('Georgia',15),padx=3)
    brand.pack(fill='x',pady=(14,20))
    pages=['home','discover','design','recent','preview','machine','settings']
    active=step if step in pages else 'design'
    for i,(name,code) in enumerate(zip(['Home','Discover','Design','My Projects','Knit','Machine','Settings'],[0xe80f,0xe707,0xe70f,0xe8b7,0xe768,0xe772,0xe713])):
        p=pages[i]
        color='#276259' if p==active else nav
        r=tk.Frame(rail,bg=color)
        r.pack(fill='x',padx=11,pady=2)
        cmd=lambda p=p:g.page(p)
        ic=text(r,chr(code),color,'#e1eee6',('Segoe MDL2 Assets',14),cursor='hand2')
        ic.pack(side='left',padx=(13,6))
        ic.bind('<Button-1>',lambda e,fn=cmd:fn())
        b=button(r,name,cmd,color,'#f4fbf3')
        b.config(anchor='w',padx=5,pady=12,font=('Segoe UI',11,'bold' if p==active else 'normal'))
        b.pack(fill='x',expand=True)
    button(rail,'↗   Advanced Mode',g.advanced,nav,'#e1eee6').pack(side='bottom',pady=18,fill='x')
    area=tk.Frame(f,bg=bg)
    area.pack(fill='both',expand=True,padx=26,pady=(17,9))
    top=tk.Frame(area,bg=bg)
    top.pack(fill='x',pady=(0,15))
    text(top,['Studio home','Discover','Design','My Projects','Knit','Machine','Settings'][pages.index(active)],font=('Georgia',23)).pack(side='left')
    button(top,'＋  New pattern',g.create,'#b64d34','white').pack(side='right')
    button(top,'Import',g.open).pack(side='right',padx=10)
    if step in ('draw','colors','size'):
        import transform_window
        button(top,'Transform Studio',lambda:transform_window.launch(a),'#15594e','white').pack(side='right')
    foot=tk.Frame(area,bg=bg)
    foot.pack(side='bottom',fill='x',pady=(6,0))
    tk.Label(foot,textvariable=g.notice,bg=bg,fg=sub).pack(side='left')
    button(foot,'Save a copy',g.export).pack(side='right')
    text(foot,'Simulation only  ·  Outputs off',bg,sub,('Segoe UI',10)).pack(side='right',padx=14)
    if step not in ('home','discover','design','recent','machine','settings'):return area
    panel=tk.Canvas(area,bg=bg,highlightthickness=0)
    panel.pack(fill='both',expand=True)
    def scroll(e):
        if panel.winfo_exists() and e.widget.winfo_toplevel()==a.win and panel.yview()!=(0.,1.):panel.yview_scroll(-int(e.delta/120),'units')
    binding=a.win.bind('<MouseWheel>',scroll,add='+')
    panel.bind('<Destroy>',lambda e:a.win.unbind('<MouseWheel>',binding) if e.widget==panel else None)
    def show_library(tag=None,collection=None):
        g.browse()
        gallery=a.gallery
        def refresh(e):
            if e.widget==gallery.win and g.active and g.step=='discover':a.win.after_idle(lambda:g.page('discover') if g.step=='discover' else None)
        gallery.win.bind('<Destroy>',refresh,add='+')
        if tag in gallery.types:gallery.kind.current(gallery.types.index(tag))
        if collection:
            gallery.collection=collection
            gallery.unique.set(False)
            gallery.win.title('Stitch Studio  /  '+collection)
        gallery.filter()
    def redraw(event):
        if event.width<200:return
        for child in panel.winfo_children():child.destroy()
        panel.delete('all')
        W=event.width-3
        y=0
        panel.photos=[]
        def at(b,x,y,anchor='nw'):panel.create_window(x,y,window=b,anchor=anchor)
        def image(im,x,y):
            ph=ImageTk.PhotoImage(im)
            panel.photos.append(ph)
            return panel.create_image(x,y,image=ph,anchor='nw')
        def title(t,link='',fn=None):
            nonlocal y
            panel.create_text(1,y+17,text=t,font=('Georgia',17),anchor='w',fill=ink)
            if link:at(button(panel,link+'  →',fn,bg,key),W,y+17,'e')
            y+=44
        def project():
            nonlocal y
            h=204
            w=int(.43*W)
            im=Image.new('RGB',(W,h),hero)
            tile=fabric(a.chart.lines,a.yarns,w+120,h+190,13)
            tile=rounded(tile).rotate(-12,resample=Image.Resampling.BICUBIC,expand=True)
            im.paste(tile,(W-w-35,-103),tile)
            image(rounded(im,20),0,y)
            panel.create_text(26,y+30,text='C U R R E N T   P R O J E C T',anchor='w',fill=key,font=('Segoe UI',9,'bold'))
            from tkinter.font import Font
            font=Font(family='Georgia',size=23)
            name=a.name
            while len(name)>1 and font.measure(name+'…')>W*.5:name=name[:-1]
            panel.create_text(25,y+70,text=name+('…' if name!=a.name else ''),anchor='w',fill=ink,font=('Georgia',23))
            panel.create_text(26,y+105,text=f'{a.chart.width} stitches × {a.chart.height} rows',anchor='w',fill=sub,font=('Segoe UI',11))
            at(button(panel,'Continue design',g.colors,'#15594e','white'),26,y+137)
            at(button(panel,'▷   Knit',lambda:g.page('preview')),189,y+137)
            y+=h+12
        def tiles(entries,cols,project_mode=False):
            nonlocal y
            gap=14
            w=(W-gap*(cols-1))//cols
            h=max(78,min(116,event.height//6))
            length=h+(64 if project_mode else 43)
            for i,item in enumerate(entries):
                x=(i%cols)*(w+gap)
                yy=y+(i//cols)*(length+gap)
                if project_mode:
                    name=item['name']
                    rows,colors=item['rows'],item['colors']
                    fn=lambda item=item:g.resume(item)
                else:
                    name=item
                    rows,colors=pattern(i),PAIRS[[0,1,2,4,5,3,2,0,1][i]]
                    fn=lambda item=item:show_library(item)
                im=Image.new('RGB',(w,length),card)
                im.paste(fabric(rows,colors,w,h,8 if project_mode else 10))
                base=image(rounded(im,14),x,yy)
                limit=(w-18)//9
                label=panel.create_text(x+12,yy+h+20,text=name if len(name)<=limit else name[:limit-1]+'…',anchor='w',font=('Segoe UI',11,'bold'),fill=ink)
                targets=[base,label]
                if project_mode:targets.append(panel.create_text(x+12,yy+h+43,text=f'{len(rows[0])} stitches × {len(rows)} rows',anchor='w',font=('Segoe UI',9),fill=sub))
                for target in targets:
                    panel.tag_bind(target,'<Button-1>',lambda e,fn=fn:fn())
                    panel.tag_bind(target,'<Enter>',lambda e:panel.config(cursor='hand2'))
                    panel.tag_bind(target,'<Leave>',lambda e:panel.config(cursor=''))
            y+=((len(entries)+cols-1)//cols)*(length+gap)
        def option(name,desc,label,fn):
            nonlocal y
            image(rounded(Image.new('RGB',(W,104),card)),0,y)
            panel.create_text(20,y+26,text=name,font=('Segoe UI',13,'bold'),anchor='w',fill=ink)
            panel.create_text(20,y+65,text=desc,width=W-230,font=('Segoe UI',10),anchor='w',fill=sub)
            at(button(panel,label,fn,'#15594e','white'),W-16,y+52,'e')
            y+=118
        if step=='home':
            project()
            title('Explore patterns','View all',lambda:g.page('discover'))
            tiles(CATEGORIES[:4],4)
            title('Recent projects','My Projects',lambda:g.page('recent'))
            tiles(g.recent[:3],3,True)
        elif step=='recent':
            title('Recently opened','Open file',g.open)
            tiles(g.recent,3,True)
            panel.create_text(2,y+9,text='Six recent projects on this computer. Save a copy to keep a project or move it to another device.',fill=sub,anchor='w')
            y+=28
        elif step=='discover':
            at(button(panel,'Browse all patterns',show_library,'#15594e','white'),0,y)
            at(button(panel,'♥  Favorites',lambda:show_library(collection='Favorites')),185,y)
            y+=48
            title('Browse by style')
            tiles(CATEGORIES,4)
            names=[n for n in prefs().get('lists',{}) if n!='Favorites']
            if names:
                title('My collections')
                for n in names:
                    at(button(panel,n,lambda n=n:show_library(collection=n)),0,y)
                    y+=48
        elif step=='machine':
            import machine32,rehearsal
            option('Machine setup','Check the sensors, calibrate travel or try the 16 virtual channels. Physical outputs stay disabled.','Open setup',lambda:machine32.window(a))
            option('Carriage rehearsal','Track the current chart using a measured full pass.','Rehearse',lambda:rehearsal.window(a))
            option('Pattern transfer','Send a chart over Wi-Fi to verify the pattern on the board.','Review chart',lambda:g.page('preview'))
        elif step=='settings':
            def appearance():
                update(dark=not dark)
                g.page(step)
            option('Appearance','Choose the studio color scheme for this computer.','Light mode' if dark else 'Dark mode',appearance)
            option('Advanced Mode','Open the complete stitch editor with your current project.','Open editor',g.advanced)
            option('Save a copy','Keep the chart and yarn colors together in a .stitch file.','Save a copy',g.export)
        else:
            project()
            import transform_window
            option('Transform Studio','Stretch, rotate, layer and draw. Explore variations without changing the original.','Transform Studio',lambda:transform_window.launch(a))
            option('Stitch editor','Draw, mirror, flip and edit individual stitches.','Edit stitch grid',g.advanced)
            option('Layout & repeats','Combine designs or change the repeat count.','Open layout',lambda:layout(a,a.chart,a.name))
            option('Start from an image','Drop a file onto Studio, or import a design from your computer.','Import',g.open)
        panel.configure(scrollregion=(0,0,W,max(y,event.height)),yscrollincrement=24)
        if y>event.height+20:
            panel.create_line(W+1,0,W+1,y,fill=hero,width=2)

    panel.bind('<Configure>',redraw)
    return None

