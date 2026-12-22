import tkinter as tk, time, sys
from types import SimpleNamespace
from studio import Studio
from stitch import sample
errors=[]
root=tk.Tk()
root.report_callback_exception=lambda *args:errors.append(args)
root.attributes('-alpha',0)
app=Studio(root)
root.update()
print('Window',root.winfo_width(),root.winfo_height(),'chart',app.canvas.winfo_width(),app.canvas.winfo_height(),flush=True)
assert app.canvas.winfo_width()>500 and app.canvas.winfo_height()>300
orig=app.chart
x,y,s,top,n=app.grid
app.paint(SimpleNamespace(x=x+2,y=y+2,type=tk.EventType.ButtonPress))
assert app.chart!=orig
app.undo()
assert app.chart==orig
app.transform('mirror')
app.transform('invert')
app.transform('flip')
app.undo()
app.set_chart(sample('Blank',200,1024),'Tall')
app.jump(1010)
root.update()
assert app.pos==1010 and app.grid[3]<=13<app.grid[3]+app.grid[4]
app.set_chart(sample('Herringbone',40,20),'Herringbone')
for wifi in [False,True] if '--board' in sys.argv else [False]:
    app.start(wifi)
    end=time.monotonic()+30
    while app.busy and time.monotonic()<end:
        root.update()
        time.sleep(.02)
    print(app.target.get(),app.status.get(),flush=True)
    assert app.result==app.chart.masks,app.status.get()
    app.move(1)
    assert app.pos>=1 and not app.playing
    app.jump(19)
    root.update()
    assert app.pos==19
assert not errors,errors
root.destroy()
print('PASS window, painting, undo, transforms, tall chart navigation, transfer and replay')
