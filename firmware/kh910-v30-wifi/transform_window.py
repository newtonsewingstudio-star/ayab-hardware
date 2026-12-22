"""Open a local WebView2 editor in its own process, with no machine access."""
import sys,json,gzip,base64,subprocess,tempfile,os,re,uuid
from pathlib import Path
ROOT=Path(__file__).resolve().parent
WEB=ROOT/'web'

def validate(data):
    from stitch import Chart
    if data.get('format')!='stitch/1':raise ValueError('Invalid project format.')
    chart=Chart(tuple(data['rows']))
    layers=data['layers']
    if not 1<=len(layers)<=12:raise ValueError('Invalid layer count.')
    for layer in layers:
        c=Chart(tuple(layer['rows']))
        if (c.width,c.height)!=(chart.width,chart.height):raise ValueError('Invalid layer size.')
    return chart

def launch(app):
    from tkinter import messagebox
    if app.busy or getattr(app,'transforming',False):return
    app.pause()
    if hasattr(app,'guide'):app.guide.record()
    folder=Path(tempfile.mkdtemp(prefix='tx-',dir=ROOT/'work'))
    inp=folder/'input.json'
    out=folder/'saved.json'
    err=folder/'error.txt'
    data=dict(name=app.name,rows=app.chart.lines,colors=getattr(app,'yarns',['#175849','#ffefce']))
    if getattr(app,'tx_layers',None):data['layers']=app.tx_layers
    inp.write_text(json.dumps(data),encoding='utf8')
    before=(app.chart,app.name,tuple(data['colors']))
    app.transforming=True
    proc=subprocess.Popen([sys.executable,'-X','utf8',str(Path(__file__).resolve()),str(folder)],cwd=ROOT,creationflags=subprocess.CREATE_NO_WINDOW)
    def poll():
        if proc.poll() is None:
            app.win.after(200,poll)
            return
        app.transforming=False
        try:
            if out.exists():
                record=json.loads(out.read_text(encoding='utf8'))
                file=ROOT/'Projects'/record['file']
                project=json.loads(file.read_text(encoding='utf8'))
                chart=validate(project)
                if app.chart is before[0] and app.name==before[1] and tuple(getattr(app,'yarns',before[2]))==before[2] and not app.busy:
                    app.set_chart(chart,project['name'])
                    app.yarns=project['colors']
                    app.tx_layers=project['layers']
                    if hasattr(app,'guide'):
                        app.guide.record()
                        if app.guide.active:app.guide.home()
                messagebox.showinfo('New pattern saved','Saved a separate copy in\n'+str(file),parent=app.win)
            elif err.exists() or proc.returncode:
                messagebox.showerror('Transform Studio',err.read_text(encoding='utf8')[-600:] if err.exists() else 'The editor closed unexpectedly.')
        finally:
            for p in (inp,out,err):p.unlink(missing_ok=True)
            try:folder.rmdir()
            except OSError:pass
    poll()

class Bridge:
    def __init__(self,folder):self._folder=folder
    def initial(self):return json.loads((self._folder/'input.json').read_text(encoding='utf8'))
    def library(self):
        from stitch import sample
        data=json.loads(gzip.decompress((ROOT/'work/catalog.json.gz').read_bytes()))
        data=[r for r in data if r[4]]
        for i,name in enumerate(['Diamonds','Herringbone','Checker','Stars']):
            data.append([6,i+1,48,32,['#ffefce','#18544e'],''.join(sample(name).lines).replace('.','0').replace('#','1'),None,['Studio Originals']])
        return data
    def save_new(self,project):
        validate(project)
        name=re.sub(r'[^\w .()-]+','_',project['name'])[:60].strip(' .') or 'Pattern'
        path=ROOT/'Projects'
        path.mkdir(exist_ok=True)
        dest=path/(name+' - '+uuid.uuid4().hex[:8]+'.stitch')
        with dest.open('x',encoding='utf8') as f:json.dump(project,f)
        (self._folder/'saved.json').write_text(json.dumps(dict(file=dest.name)),encoding='utf8')
        return True
    def finish(self):
        import webview
        webview.windows[0].destroy()

def page():
    src=(WEB/'transform.js').read_text(encoding='utf8')
    css=(WEB/'transform.css').read_text(encoding='utf8')
    texture=base64.b64encode((ROOT/'work/relief.png').read_bytes()).decode()
    return """<!doctype html><html><head><meta charset="utf-8"><style>body{background:#153e38;margin:0}"""+css+"""</style></head><body><script>"""+src+"""
    window.addEventListener('pywebviewready',async()=>{
      const api=window.pywebview.api,texture=new Image()
      texture.src='data:image/png;base64,"""+texture+"""'
      await texture.decode()
      const books=['Book I','Book II','Book III','Extras','KH910','Superba','Studio Originals']
      openTransform(await api.initial(),{texture,library:()=>api.library(),title:r=>r[0]===6?['Diamonds','Herringbone','Checker','Stars'][r[1]-1]:books[r[0]]+' · '+String(r[1]).padStart(3,'0'),save:data=>api.save_new(data),close:()=>api.finish()})
    })
    </script></body></html>"""

if __name__=='__main__':
    folder=Path(sys.argv[1])
    try:
        import webview
        window=webview.create_window('Transform Studio   /   Stitch Studio',html=page(),js_api=Bridge(folder),width=1190,height=816,min_size=(775,540))
        webview.start(gui='edgechromium',private_mode=True)
    except Exception:
        import traceback
        (folder/'error.txt').write_text(traceback.format_exc(),encoding='utf8')
        raise

