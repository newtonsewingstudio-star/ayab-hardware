/* Transform Studio • two-yarn chart operations, top row first */
const StitchTransforms=(()=>{
'use strict'
const grid=(w,h,fn)=>Array.from({length:h},(_,y)=>Array.from({length:w},(_,x)=>fn(x,y)?'#':'.').join(''))
const blank=(w,h)=>Array(h).fill('.'.repeat(w))
const mod=(x,w)=>((x%w)+w)%w
function check(w,h){
 if(!Number.isInteger(w)||!Number.isInteger(h)||w<1||h<1||w>200||h>1024)throw Error('That would make '+w+' × '+h+'. Use up to 200 stitches and 1,024 rows.')
}
function valid(r){
 if(!Array.isArray(r)||!r.length||typeof r[0]!=='string')throw Error('Choose a stitch chart.')
 check(r[0].length,r.length)
 if(r.some(s=>typeof s!=='string'||s.length!==r[0].length||/[^.#]/.test(s)))throw Error('Each row must contain the same number of stitches.')
 return r
}
function resize(a,w,h){
 check(w,h)
 return grid(w,h,(x,y)=>a[Math.floor((y+.5)*a.length/h)][Math.floor((x+.5)*a[0].length/w)]==='#')
}
function crop(a,s){return a.slice(s.y,s.y+s.h).map(r=>r.slice(s.x,s.x+s.w))}
function box(x,y,u,v){return {x:Math.min(x,u),y:Math.min(y,v),w:Math.abs(x-u)+1,h:Math.abs(y-v)+1}}
function put(a,b,x,y,transparent=false){
 const out=a.slice()
 b.forEach((r,j)=>{
   if(!out[y+j])return
   let row=[...out[y+j]]
   for(let i=0;i<r.length;i++)if(i+x>=0&&i+x<row.length&&(!transparent||r[i]==='#'))row[i+x]=r[i]
   out[y+j]=row.join('')
 })
 return out
}
function transform(a,op,opt={}){
 const w=a[0].length,h=a.length,W=opt.w,H=opt.h
 const cell=(x,y)=>a[mod(y,h)][mod(x,w)]==='#'
 const make=fn=>grid(w,h,fn)
 const double=()=>{check(2*w,2*h);return [2*w,2*h]}
 switch(op){
 case 'Mirror':return a.map(r=>[...r].reverse().join(''))
 case 'Flip':return a.slice().reverse()
 case 'Both':case '180°':return transform(a,'Mirror').reverse()
 case 'Invert':return make((x,y)=>!cell(x,y))
 case '90°':case '270°':
   check(h,w);return grid(h,w,(x,y)=>op==='90°'?cell(y,h-1-x):cell(w-1-y,x))
 case 'Double width':return resize(a,2*w,h)
 case 'Double height':return resize(a,w,2*h)
 case 'Compress':return resize(a,Math.max(2,Math.ceil(w/2)),Math.ceil(h/2))
 case 'Stretch':return resize(a,W,H)
 case 'Wrap shift':return make((x,y)=>cell(x-opt.dx,y-opt.dy))
 case 'Skew':return make((x,y)=>cell(x-Math.round((h-y-1)*opt.dx/Math.max(h-1,1)),y))
 case 'Diagonal':return make((x,y)=>cell(x-y,y))
 case 'Reflected':return make((x,y)=>cell(Math.min(x,w-1-x),y))
 case 'Quarter turn':return make((x,y)=>cell(Math.floor(y*w/h),h-1-Math.floor(x*h/w)))
 case 'Reverse diagonal':return make((x,y)=>cell(x+y,y))
 case 'Alternate rows':return make((x,y)=>cell(y%2?w-1-x:x,y))
 case 'Offset rows':return make((x,y)=>cell(x+(y%2)*Math.floor(w/2),y))
 case 'Offset columns':return make((x,y)=>cell(x,y+(x%2)*Math.floor(h/2)))
 case 'Negative bands':return make((x,y)=>cell(x,y)!==!!(Math.floor(y/3)%2))
 case 'Negative checks':return make((x,y)=>cell(x,y)!==!!((Math.floor(x/4)+Math.floor(y/4))%2))
 case 'Diamond fold':return make((x,y)=>cell(Math.abs(x-Math.floor(w/2))+Math.abs(y-Math.floor(h/2)),y))
 case 'Zigzag':return make((x,y)=>cell(x-Math.abs(y%12-6),y))
 case 'Pinwheel':return make((x,y)=>cell(x<w/2?x:w-1-x,y<h/2?y:h-1-y)!==((x<w/2)!==(y<h/2)))
 case 'Kaleidoscope':{
   const n=Math.max(w,h);check(n*2,n*2)
   const square=resize(a,n,n)
   return grid(n*2,n*2,(x,y)=>{
     const i=Math.min(x,2*n-1-x),j=Math.min(y,2*n-1-y)
     return square[Math.min(i,j)][Math.max(i,j)]==='#'
   })
 }
 case 'Seamless':return grid(...double(),(x,y)=>cell(Math.min(x,2*w-x-1),Math.min(y,2*h-y-1)))
 case 'Border':case 'Matching border':{
   const n=opt.border??2
   check(w+2*n,h+2*n)
   return grid(w+2*n,h+2*n,(x,y)=>{
    x-=n;y-=n
    if(x>=0&&x<w&&y>=0&&y<h)return cell(x,y)
    const k=Math.min(x+n,y+n,w+n-x-1,h+n-y-1)
    if(op==='Border')return k%2===0
    const u=x<0?-x-1:x>=w?2*w-x-1:x,v=y<0?-y-1:y>=h?2*h-y-1:y
    return !cell(u,v)
   })
 }
 case 'Tile':case 'Mirrored':case 'Half-drop':case 'Brick':case 'Checker invert':{
   const across=opt.across??2,down=opt.down??2
   check(w*across,h*down)
   return grid(w*across,h*down,(x,y)=>{
     const i=Math.floor(x/w)%2,j=Math.floor(y/h)%2
     if(op==='Mirrored')return cell(i?w-1-x:x,y)
     if(op==='Half-drop')return cell(x,y-i*Math.floor(h/2))
     if(op==='Brick')return cell(x-j*Math.floor(w/2),y)
     return cell(x,y)!==(op==='Checker invert'&&i!==j)
   })
 }
 default:throw Error('Unknown operation')
 }
}
const variations=['Mirror','Flip','180°','Invert','Diagonal','Reverse diagonal','Alternate rows','Offset rows','Offset columns','Negative bands','Negative checks','Reflected','Quarter turn','Diamond fold','Zigzag','Pinwheel']
function generate(a){
 const seen=new Set([a.join('')]),out=[]
 function add(title,rows){
   const k=rows.join('')
   if(!seen.has(k)){seen.add(k);out.push([title,rows])}
 }
 for(const op of variations)add(op,transform(a,op))
 for(let i=1;i<=40&&out.length<16;i++){
   const shift=transform(a,'Wrap shift',{dx:i,dy:Math.floor(i/3)})
   add('Shift '+i,shift)
   if(out.length<16)add('Inverse '+i,transform(shift,'Invert'))
 }
 return out
}
function merge(layers){
 const a=layers[0].rows
 let rows=blank(a[0].length,a.length)
 for(let layer of layers){
   if(!layer.visible)continue
   const b=layer.rows
   if(layer.mode==='Replace'){rows=b.slice();continue}
   rows=grid(a[0].length,a.length,(x,y)=>{
     const top=b[y][x]==='#',below=rows[y][x]==='#'
     return layer.mode==='Erase'?below&&!top:layer.mode==='XOR'?top!==below:top||below
   })
 }
 return rows
}
function floats(rows,max){
 const runs=[]
 rows.forEach((row,j)=>{
  for(let m of row.matchAll(/#+|\.+/g)){
    if(m[0].length<=max||m[0].length===row.length)continue
    runs.push({j,x:m.index,n:m[0].length,edge:!m.index||m.index+m[0].length===row.length})
  }
 })
 return runs
}
function gridEdit(rows,axis,index,count,remove){
 let w=rows[0].length,h=rows.length
 const ch=remove?-count:count
 if(index<0||index>(axis==='row'?h:w)-(remove?count:0))throw Error('Choose a position within this chart.')
 check(w+(axis==='col'?ch:0),h+(axis==='row'?ch:0))
 if(axis==='row'){
    let next=rows.slice()
    next.splice(index,remove?count:0,...(remove?[]:blank(w,count)))
    return next
 }
 return rows.map(r=>r.slice(0,index)+(remove?'':'.'.repeat(count))+r.slice(index+(remove?count:0)))
}
function shape(a,tool,x,y,u,v,ink,filled){
 const data=a.map(row=>[...row])
 function mark(i,j){if(i>=0&&i<a[0].length&&data[j])data[j][i]=ink}
 const s=box(x,y,u,v)
 if(tool==='Line'||tool==='Pen'){
   const n=Math.max(Math.abs(x-u),Math.abs(y-v),1)
   for(let i=0;i<=n;i++)mark(Math.round(x+(u-x)*i/n),Math.round(y+(v-y)*i/n))
 }else{
   function contains(i,j){
     if(i<0||j<0||i>=s.w||j>=s.h)return false
     const dx=Math.abs(2*i+1-s.w)/s.w,dy=Math.abs(2*j+1-s.h)/s.h
     if(tool==='Diamond')return dx+dy<=1+1e-8
     if(tool==='Circle')return dx*dx+dy*dy<=1
     return true
   }
   for(let j=0;j<s.h;j++)for(let i=0;i<s.w;i++)
     if(contains(i,j)&&(filled||!contains(i-1,j)||!contains(i+1,j)||!contains(i,j-1)||!contains(i,j+1)))mark(s.x+i,s.y+j)
 }
 return data.map(row=>row.join(''))
}
function gauge(w,h,st,rs,width,height,unit,fit){
 if(![st,rs].every(v=>Number.isFinite(v)&&v>0))throw Error('Enter a positive stitch and row gauge.')
 const length=unit==='cm'?10:10/2.54
 if(fit==='square')return [w,Math.round(h*rs/st)]
 if(fit==='fit')return [width,Math.round(h*width/w)]
 return [Math.round(width*st/length),Math.round(height*rs/length)]
}
return {grid,blank,valid,check,resize,box,crop,put,transform,generate,merge,floats,gridEdit,shape,gauge}
})()

function openTransform(input,host){
 const T=StitchTransforms
 const root=document.createElement('dialog')
 root.id='ts'
 document.body.append(root)
 const q=id=>root.querySelector('#t_'+id)
 const html=(id,s)=>q(id).innerHTML=s
 const on=(id,f)=>q(id).onclick=()=>guard(f)
 function guard(fn){
   try{message('');fn()}catch(e){message(e.message,true)}
 }
 function message(msg,err=false){q('note').textContent=msg;q('note').classList.toggle('bad',err)}
 const tabs=['Transform','Variations','Repeats','Edit','Layers','Gauge']
 root.innerHTML=`
 <div class="tsHead"><button id="t_close" aria-label="Close Transform Studio">×</button><div><b>Transform Studio</b><small id="t_source"></small></div>
 <div class="tsFlex push"><button id="t_undo">↶ Undo</button><button id="t_redo">↷ Redo</button><button id="t_save" class="strong">Save as new pattern</button></div></div>
 <div class="tsTabs">${tabs.map((t,i)=>'<button id="t_tab'+i+'">'+t+'</button>').join('')}</div>
 <div class="tsMain">
 <div class="tsStudio">
 <div class="tsFlex"><button id="t_chart">Chart</button><button id="t_knit">Fabric</button>
 <div class="tsFlex push"><button id="t_minus">−</button><button id="t_fit">Fit</button><button id="t_plus">+</button></div></div>
 <div class="tsBoard" id="t_board"><canvas id="t_canvas"></canvas></div>
 <div class="tsFlex"><span id="t_size"></span><button class="push" id="t_select">Select area</button><button id="t_all">Whole chart</button></div>
 <div id="t_note" role="status" aria-live="polite"></div>
 </div>
 <div id="t_tools"></div></div>
 <div class="tsFoot"><span id="t_status"></span><span class="push">Original preserved · 200 × 1,024 maximum</span></div>`
 q('source').textContent=input.name
 const colors=input.colors.slice()
 const makeLayer=(name,rows,mode='Add')=>({name,rows,mode,visible:true})
 let initial=[makeLayer('Original',input.rows.slice())]
 try{
   if(input.layers?.length&&input.layers.length<=12&&input.layers.every(l=>typeof l.name==='string'&&typeof l.visible==='boolean'&&['Add','Replace','Erase','XOR'].includes(l.mode)&&T.valid(l.rows).length===input.rows.length&&l.rows[0].length===input.rows[0].length)&&T.merge(input.layers).join()===input.rows.join())initial=structuredClone(input.layers)
 }catch{}
 let layers=initial,idx=layers.length-1,sel=null,past=[],future=[],tab=0,knit=true,zoom=0,tool='',drag=null,clip=null,ink='#',filled=false
 let pending=null,highlight=false,limit=5,dirty=false,saving=false
 const canvas=q('canvas'),board=q('board')
 const active=()=>layers[idx].rows
 const width=()=>active()[0].length,height=()=>active().length
 const target=()=>sel?T.crop(active(),sel):active()
 const snap=()=>({layers,idx,sel})
 function remember(){
   past.push(snap());if(past.length>36)past.shift()
   future=[];dirty=true
 }
 function undo(from,to){
   if(!from.length)return
   to.push(snap())
   ;({layers,idx,sel}=from.pop())
   dirty=true;pending=null;highlight=false;refresh()
 }
 function validate(rows){
   T.valid(rows)
   if(rows[0].length<2)throw Error('A chart needs at least two stitches across.')
 }
 function setLayers(next,newIndex=idx,selection=null){
   next.forEach(l=>validate(l.rows))
   remember()
   layers=next;idx=newIndex;sel=selection;pending=null;highlight=false
   refresh()
 }
 function replace(rows,area=sel,offset=0){
   let w=rows[0].length,h=rows.length
   if(area){
      if(area.x+w>width()||area.y+h>height())throw Error('This result extends past the chart. Insert rows or columns first.')
      let base=T.put(active(),T.blank(area.w,area.h),area.x,area.y)
      rows=T.put(base,rows,area.x,area.y)
      area={...area,w,h}
   }
   validate(rows)
   w=rows[0].length;h=rows.length
   return {layers:layers.map((l,i)=>i===idx?{...l,visible:true,rows}:w===width()&&h===height()?l:{...l,rows:T.put(T.blank(w,h),l.rows,offset,offset)}),sel:area}
 }
 function applyRows(rows,area=sel,offset=0){
   const next=replace(rows,area,offset)
   setLayers(next.layers,idx,next.sel)
 }
 function operation(op,opts={}){
   if(sel&&['Border','Matching border'].includes(op))throw Error('Choose Whole chart before adding a border.')
   const r=T.transform(target(),op,opts)
   if(sel&&(r.length>sel.h||r[0].length>sel.w))throw Error('Use Whole chart to enlarge, or copy to a new layer first.')
   applyRows(r,sel,op.endsWith('border')||op==='Border'?opts.border||2:0)
 }
 function num(id,min,max,integer=true){
   const e=q(id),n=e.valueAsNumber
   if((integer&&!Number.isInteger(n))||!Number.isFinite(n)||n<min||n>max)throw Error('Use '+(integer?'a whole number':'a value')+' from '+min+' to '+max+' for '+e.getAttribute('aria-label')+'.')
   return n
 }
 const field=(id,label,value,min,max,step=1)=>`<label>${label}<input id="t_${id}" type="number" min="${min}" max="${max}" step="${step}" value="${value}" aria-label="${label}"></label>`
 const button=(id,label,cls='')=>`<button id="t_${id}" class="${cls}">${label}</button>`
 const head=(title,hint='')=>'<h2>'+title+'</h2>'+(hint?'<p>'+hint+'</p>':'')
 const pair=(...x)=>'<div class="tsPair">'+x.join('')+'</div>'
 const thumbs=(id,items,cb)=>{
   const p=q(id)
   for(const [label,rows] of items){
     const b=document.createElement('button'),c=document.createElement('canvas')
     b.append(c,document.createTextNode(label))
     p.append(b)
     if(rows){
       paint(c,rows,false,true)
       b.onclick=()=>guard(()=>cb(label,rows))
       let hovering=false
       b.onpointermove=e=>{
         if(hovering||e.pointerType!=='mouse'||!e.movementX&&!e.movementY)return
         try{
           const offset=label==='Border'||label==='Matching border'?Math.round((rows.length-height())/2):0
           pending=replace(rows,sel,offset).layers;hovering=true;render()
         }catch{}
       }
       b.onpointerleave=()=>{if(hovering){hovering=false;pending=null;render()}}
     }else {b.disabled=true;b.title='Outside chart limits'}
   }
 }
 function previewOps(id,list,opts={}){
    const a=target()
    q(id).replaceChildren()
    thumbs(id,list.map(label=>{
       try{
          const r=T.transform(a,label,opts)
          if(!sel&&r[0].length<2)throw Error()
          if(sel&&(r.length>sel.h||r[0].length>sel.w))throw Error()
          return [label,r]
       }catch{return [label,null]}
    }),op=>operation(op,opts))
 }
 let metrics
 function paint(c,rows,fabric,small=false){
   const w=rows[0].length,h=rows.length
   let s=small?Math.min(14,250/w,148/h):zoom||Math.min(42,(board.clientWidth-22)/w,(board.clientHeight-22)/(h*(fabric?.81:1)))
   s=Math.max(.18,s)
   if(!small)s=Math.min(s,Math.sqrt(4600000/(w*h)),8000/h)
   const t=s*(fabric?.81:1)
   const ratio=small?1:Math.min(2,Math.max(1,2100/Math.max(w*s,h*t)))
   c.width=Math.max(1,Math.round(w*s*ratio));c.height=Math.max(1,Math.round(h*t*ratio))
   if(!small){metrics={s,t};c.style.width=w*s+'px';c.style.height=h*t+'px'}
   const ctx=c.getContext('2d')
   ctx.scale(c.width/(w*s),c.height/(h*t))
   if(s<2.5){
     const tile=document.createElement('canvas')
     tile.width=w;tile.height=h
     const tc=tile.getContext('2d')
     tc.fillStyle=colors[1];tc.fillRect(0,0,w,h);tc.fillStyle=colors[0]
     rows.forEach((row,y)=>{for(let m of row.matchAll(/#+/g))tc.fillRect(m.index,y,m[0].length,1)})
     ctx.drawImage(tile,0,0,w*s,h*t)
   }else{
     ctx.fillStyle=colors[1];ctx.fillRect(0,0,w*s,h*t)
     ctx.fillStyle=colors[0]
     for(let y=0;y<h;y++)for(let x=0;x<w;x++){
       if(rows[y][x]==='#')ctx.fillRect(x*s,y*t,s+.18,t+.18)
       if(fabric&&host.texture.naturalWidth&&s>=5)ctx.drawImage(host.texture,x*s,y*t,s,t)
     }
   }
   if(s>=6&&!fabric&&!small){
     ctx.beginPath()
     for(let x=1;x<w;x++){ctx.moveTo(x*s,0);ctx.lineTo(x*s,t*h)}
     for(let y=1;y<h;y++){ctx.moveTo(0,y*t);ctx.lineTo(w*s,y*t)}
     ctx.lineWidth=.65;ctx.strokeStyle='#67756f60';ctx.stroke()
   }
   return ctx
 }
 function render(){
   if(!root.open)return
   const rows=T.merge(pending||layers),w=rows[0].length,h=rows.length
   const ctx=paint(canvas,rows,knit)
   const {s,t}=metrics
   if(sel&&!pending){
     ctx.strokeStyle='#ec6243';ctx.lineWidth=3;ctx.strokeRect(sel.x*s+1,sel.y*t+1,sel.w*s-2,sel.h*t-2)
   }
   if(highlight){
     const runs=T.floats(rows,limit)
     ctx.fillStyle='#fb643b88'
     for(let run of runs)ctx.fillRect(run.x*s,run.j*t,run.n*s,t)
   }
   q('size').textContent=w+' stitches × '+h+' rows'+(sel?' · Area '+sel.w+' × '+sel.h:'')
   q('status').textContent=(pending?'Preview · ':'')+'Layer '+(idx+1)+' / '+layers.length+' · '+layers[idx].name
   q('undo').disabled=!past.length;q('redo').disabled=!future.length
   q('chart').classList.toggle('chosen',!knit);q('knit').classList.toggle('chosen',knit)
   q('select').classList.toggle('chosen',tool==='Select')
   canvas.style.cursor=tool?'crosshair':'default'
   canvas.style.touchAction=tool?'none':'auto'
 }
 function refresh(){
    const old=q('tools').scrollTop
    pending=null
    for(let i=0;i<tabs.length;i++)q('tab'+i).classList.toggle('chosen',i===tab)
    html('tools','')
    ;[transforms,variations,repeats,edit,layersPanel,gaugePanel][tab]()
    q('tools').scrollTop=old
    render()
 }
 function chooseTool(name){
    tool=name
    if(tool)knit=false
    root.querySelectorAll('[data-draw]').forEach(b=>b.classList.toggle('chosen',b.dataset.draw===name))
    render()
 }
 function transforms(){
   const a=target(),w=a[0].length,h=a.length
   html('tools',head('Stretch & compress','Set each direction independently. Hover to preview, or tap to apply. Gray options exceed the chart or selection limits.')+
     pair(field('w','Stitches',w,sel?1:2,200),field('h','Rows',h,1,1024))+
     '<label>Width<input type="range" id="t_wr" min="'+(sel?1:2)+'" max="200" value="'+w+'"></label>'+
     '<label>Height<input type="range" id="t_hr" min="1" max="'+Math.min(1024,Math.max(128,2*h))+'" value="'+h+'"></label>'+
     button('stretch','Apply size','strong wide')+
     '<div class="tsTiles" id="t_presets"></div>'+head('Shift & skew','Positive values move right or down. Stitches wrap around the edge.')+
     pair(field('dx','Horizontal',1,-1024,1024),field('dy','Vertical',0,-1024,1024))+pair(button('shift','Wrap shift'),button('skew','Skew horizontally')))
   function opt(){return {w:num('w',sel?1:2,sel?sel.w:200),h:num('h',1,sel?sel.h:1024)}}
   for(let key of ['w','h']){
    for(let suffix of ['','r'])q(key+suffix).oninput=()=>guard(()=>{
      q(key+(suffix?'':'r')).value=q(key+suffix).value
      pending=null;render()
      pending=replace(T.transform(a,'Stretch',opt())).layers;render()
    })
   }
   on('stretch',()=>operation('Stretch',opt()))
   previewOps('presets',['Double width','Double height','Compress','Invert','Mirror','Flip','Both','90°','180°','270°'])
   on('shift',()=>operation('Wrap shift',{dx:num('dx',-1024,1024),dy:num('dy',-1024,1024)}))
   on('skew',()=>operation('Skew',{dx:num('dx',-1024,1024)}))
 }
 function variations(){
   const options=T.generate(target())
   html('tools',head('Variations',options.length+' distinct designs. Choose a tile to apply it. Duplicate results are hidden.')+
     '<div class="tsTiles" id="t_variants"></div>')
   thumbs('variants',options,(_,rows)=>applyRows(rows))
 }
 function repeats(){
    html('tools',head('Repeats','Choose Whole chart to expand the design. Gray tiles exceed the available space.')+
      pair(field('ac','Across',2,1,200),field('dn','Down',2,1,1024))+
      '<div class="tsTiles" id="t_repeats"></div>'+head('Symmetry','Seamless mirrors both edges. Kaleidoscope uses eight reflected segments.')+
      '<div class="tsTiles" id="t_symmetry"></div>'+head('Continuous borders')+
      field('border','Border width',2,1,99)+'<div class="tsTiles" id="t_borderTiles"></div>')
    function show(){previewOps('repeats',['Tile','Mirrored','Half-drop','Brick','Checker invert'],{across:num('ac',1,200),down:num('dn',1,1024)})}
    function border(){previewOps('borderTiles',['Border','Matching border'],{border:num('border',1,99)})}
    q('ac').oninput=q('dn').oninput=()=>guard(show)
    q('border').oninput=()=>guard(border)
    show();border();previewOps('symmetry',['Seamless','Kaleidoscope'])
 }

 function letters(value,scale,mono){
   const text=value.trim().slice(0,32)
   if(!text)throw Error('Type a name or initials.')
   const c=document.createElement('canvas')
   c.width=680;c.height=28
   const ctx=c.getContext('2d',{willReadFrequently:true})
   ctx.font=mono?'bold 19px Georgia':'bold 15px Arial'
   ctx.fillStyle='#000';ctx.textBaseline='top'
   let x=1
   for(let [index,ch] of [...text].entries()){
     const center=mono&&text.length===3&&index===1
     ctx.font=mono?'bold '+(center?24:18)+'px Georgia':'bold 15px Arial'
     ctx.fillText(ch,x,mono&&!center?4:0)
     x+=Math.ceil(ctx.measureText(ch).width)+1
   }
   const buf=ctx.getImageData(0,0,c.width,c.height).data
   let a=T.grid(Math.min(x,c.width),c.height,(i,j)=>buf[(j*c.width+i)*4+3]>90)
   a=a.filter((r,j)=>r.includes('#')||a.slice(0,j).some(s=>s.includes('#'))&&a.slice(j).some(s=>s.includes('#')))
   if(!a.length)throw Error('No visible letters.')
   return T.resize(a,a[0].length*scale,a.length*scale)
 }
 function edit(){
   html('tools',head('Draw & select','Drag on the chart. A square drag makes a circle. Select an area to edit just that part.')+
   '<div class="tsPair" id="t_draw"></div>'+pair(button('ink',ink==='#'?'Ink · pattern':'Ink · background'),button('fill',filled?'Filled':'Outline'))+
   head('Clipboard','Paste at the selection’s top left, or at the top left of the chart.')+
   pair(button('copy','Copy'),button('cut','Cut'),button('paste','Paste'),button('extract','Copy as layer'))+
   head('Letters & monograms')+'<input type="text" id="t_letters" maxlength="32" placeholder="Name or initials" aria-label="Letters">'+
   pair(field('textScale','Scale',1,1,8),'<label>Style<select id="t_letterType"><option>Letters</option><option>Monogram</option></select></label>')+
   button('text','Add lettering layer','wide')+head('Rows & columns','Positions start at 1 from the top left. Changes apply to all layers.')+
   pair(field('at','Position',1,1,1025),field('amount','Count',1,1,1024))+
   pair(button('ir','Insert rows'),button('dr','Delete rows'),button('ic','Insert columns'),button('dc','Delete columns')))
   for(const name of ['Pen','Select','Line','Rectangle','Circle','Diamond']){
     const b=document.createElement('button');b.textContent=name;b.dataset.draw=name
     b.classList.toggle('chosen',tool===name)
     q('draw').append(b);b.onclick=()=>chooseTool(tool===name?'':name)
   }
   on('ink',()=>{ink=ink==='#'?'.':'#';q('ink').textContent=ink==='#'?'Ink · pattern':'Ink · background'})
   on('fill',()=>{filled=!filled;q('fill').textContent=filled?'Filled':'Outline'})
   on('copy',()=>{clip=target();message('Copied '+clip[0].length+' × '+clip.length+' stitches.')})
   on('cut',()=>{clip=target();applyRows(T.blank(clip[0].length,clip.length))})
   on('extract',()=>addLayer(target(),'Selection',sel?.x,sel?.y))
   on('paste',()=>{
     if(!clip)throw Error('Copy or cut an area first.')
     const x=sel?.x||0,y=sel?.y||0
     if(x+clip[0].length>width()||y+clip.length>height())throw Error('The copied area does not fit here.')
     applyRows(T.put(active(),clip,x,y),null)
   })
   on('text',()=>addLayer(letters(q('letters').value,num('textScale',1,8),q('letterType').value==='Monogram'),q('letters').value.slice(0,24),sel?.x,sel?.y))
   for(const id of ['ir','dr','ic','dc'])on(id,()=>{
     const index=num('at',1,1025)-1,n=num('amount',1,1024)
     setLayers(layers.map(l=>({...l,rows:T.gridEdit(l.rows,id[1]==='r'?'row':'col',index,n,id[0]==='d')})))
   })
 }
 function addLayer(rows,name,x=0,y=0){
   if(layers.length>=12)throw Error('This project already has 12 layers.')
   T.valid(rows)
   const w=Math.max(width(),x+rows[0].length),h=Math.max(height(),y+rows.length)
   T.check(w,h)
   const base=layers.map(l=>({...l,rows:T.put(T.blank(w,h),l.rows,0,0)}))
   tab=4;tool=''
   setLayers([...base,makeLayer(name,T.put(T.blank(w,h),rows,x,y))],base.length)
 }
 function layersPanel(){
    const l=layers[idx]
    html('tools',head('Layers','Top layer first. Edits affect the selected layer. Other layers stay anchored at the top left when you resize.')+
     '<div id="t_layers"></div>'+pair(button('new','Blank layer'),button('duplicate','Duplicate'),button('up','Move up'),button('down','Move down'))+
     '<label>Combine<select id="t_mode"><option>Add</option><option>Replace</option><option>Erase</option><option>XOR</option></select></label>'+
     '<p>Add combines dark stitches. Erase removes them. XOR keeps differences. Replace covers everything below.</p>'+
     pair(button('toggle',l.visible?'Hide layer':'Show layer'),button('remove','Remove'))+
     head('Move layer','Use negative values for left or up. Edges wrap.')+
     pair(field('lx','Right',0,-1024,1024),field('ly','Down',0,-1024,1024))+button('move','Move layer','wide')+
     head('Combine patterns')+button('library','Browse library','wide')+
     '<label class="tsImport">Import image, text or .stitch<input type="file" id="t_import" accept="image/*,.stitch,.txt"></label><div id="t_picker"></div>')
    layers.forEach((v,i)=>{
      const b=document.createElement('button')
      b.textContent=(v.visible?'● ':'○ ')+v.name;b.className='wide'+(i===idx?' chosen':'')
      b.onclick=()=>{idx=i;sel=null;refresh()};q('layers').prepend(b)
    })
    function change(props){setLayers(layers.map((v,i)=>i===idx?{...v,...props}:v))}
    on('toggle',()=>change({visible:!l.visible}))
    q('mode').value=l.mode;q('mode').onchange=()=>change({mode:q('mode').value})
    on('remove',()=>{if(layers.length===1)throw Error('Keep at least one layer.');setLayers(layers.filter((_,i)=>i!==idx),Math.max(0,idx-1))})
    on('new',()=>addLayer(T.blank(width(),height()),'Layer '+(layers.length+1)))
    on('duplicate',()=>addLayer(active(),l.name+' copy'))
    for(const [id,k] of [['up',1],['down',-1]])on(id,()=>{
       const a=layers.slice(),j=idx+k
       if(!a[j])return
       ;[a[idx],a[j]]=[a[j],a[idx]];setLayers(a,j)
    })
    on('move',()=>applyRows(T.transform(active(),'Wrap shift',{dx:num('lx',-1024,1024),dy:num('ly',-1024,1024)}),null))
    q('import').onchange=async e=>{
      const file=e.target.files[0]
      if(!file)return
      try{
        if(file.size>16000000)throw Error('Choose a file under 16 MB.')
        let rows
        if(/\.stitch$/i.test(file.name))rows=JSON.parse((await file.text()).replace(/^\uFEFF/,'')).rows
        else if(/\.txt$/i.test(file.name))rows=(await file.text()).trim().split(/\r?\n/)
        else{
          const im=await createImageBitmap(file),c=document.createElement('canvas')
          const scale=Math.min(1,200/im.width,1024/im.height)
          c.width=Math.max(1,Math.round(im.width*scale));c.height=Math.max(1,Math.round(im.height*scale))
          const ctx=c.getContext('2d');ctx.fillStyle='white';ctx.fillRect(0,0,c.width,c.height);ctx.drawImage(im,0,0,c.width,c.height);im.close()
          const b=ctx.getImageData(0,0,c.width,c.height).data
          rows=T.grid(c.width,c.height,(x,y)=>{let i=4*(y*c.width+x);return .3*b[i]+.59*b[i+1]+.11*b[i+2]<128})
        }
        addLayer(rows,file.name)
      }catch(err){message(err.message,true)}
    }
    q('library').onclick=async()=>{
      try{
        const data=await host.library()
        if(!q('picker'))return
        html('picker','<input id="t_search" placeholder="Search by book, number or type" aria-label="Search patterns">'+pair(button('prev','Previous'),button('next','Next'))+'<p id="t_count"></p><div class="tsTiles" id="t_matches"></div>')
        let start=0
        const show=()=>{
           const search=q('search').value.trim().toLowerCase()
           const hits=data.filter(r=>r[4].length&&!(r[0]===5&&r[1]===493)&&(host.title(r)+' '+(r[7]||[]).join(' ')).toLowerCase().includes(search))
           q('count').textContent=hits.length+' matches'
           q('prev').disabled=start===0;q('next').disabled=start+8>=hits.length
           q('matches').replaceChildren()
           thumbs('matches',hits.slice(start,start+8).map(r=>[host.title(r),Array.from({length:r[3]},(_,j)=>r[5].slice(j*r[2],(j+1)*r[2]).replace(/./g,c=>c==='0'&&r[4].length>1?'.':'#'))]),(title,r)=>addLayer(r,title))
           for(const b of q('matches').children)b.onpointermove=null
        }
        q('search').oninput=()=>{start=0;show()}
        on('prev',()=>{start-=8;show()});on('next',()=>{start+=8;show()})
        show();q('search').scrollIntoView({block:'nearest'})
      }catch(err){message('Library unavailable. Import a saved file instead.',true)}
    }
 }
 const prefs={st:24,rs:32,unit:'cm',gw:20,gh:20}
 function gaugePanel(){
    const a=target()
    html('tools',head('Stitch gauge','Measure a knitted swatch. Enter counts per 10 cm, even if the finished size is in inches.')+
       pair(field('st','Stitches / 10 cm',prefs.st,.1,1000,.1),field('rs','Rows / 10 cm',prefs.rs,.1,1000,.1))+
       '<p id="t_actual"></p>'+button('square','Correct square artwork','wide')+
       '<p>Adjust row count so a square pixel knits approximately square.</p>'+
       pair(field('needles','Needles',a[0].length,2,200),button('fitWidth','Fit width'))+
       head('Finished size')+'<select aria-label="Units" id="t_unit"><option>cm</option><option>in</option></select>'+
       pair(field('gw','Width',prefs.gw,.01,10000,.01),field('gh','Height',prefs.gh,.01,10000,.01))+
       '<p id="t_goal"></p>'+button('gsize','Apply finished size','wide strong')+
       head('Long floats','Two-color estimate for visible layers. Mixed rows only. Edge runs may not need carrying.')+
       field('limit','Flag runs longer than',limit,1,200)+button('scan','Highlight runs','wide')+'<p id="t_result"></p>')
    q('unit').value=prefs.unit
    function measurements(){
       const st=num('st',.1,1000,false),rs=num('rs',.1,1000,false)
       const u=q('unit').value,ref=u==='cm'?10:10/2.54
       const gw=num('gw',.01,10000,false),gh=num('gh',.01,10000,false)
       Object.assign(prefs,{st,rs,gw,gh,unit:u})
       q('actual').textContent='Current size ≈ '+(a[0].length*ref/st).toFixed(2)+' × '+(a.length*ref/rs).toFixed(2)+' '+u
       const goal=T.gauge(a[0].length,a.length,st,rs,gw,gh,u)
       q('goal').textContent='Result · '+goal[0]+' stitches × '+goal[1]+' rows'
       return goal
    }
    function change(mode){
       let goal=measurements()
       if(mode)goal=T.gauge(a[0].length,a.length,prefs.st,prefs.rs,mode==='fit'?num('needles',2,200):0,0,prefs.unit,mode)
       operation('Stretch',{w:goal[0],h:goal[1]})
    }
    for(const id of ['st','rs','gw','gh'])q(id).oninput=()=>guard(measurements)
    q('unit').onchange=()=>guard(()=>{
      const f=q('unit').value==='cm'?2.54:1/2.54
      for(const id of ['gw','gh'])q(id).value=(q(id).valueAsNumber*f).toFixed(2)
      measurements()
    })
    measurements()
    on('square',()=>change('square'));on('fitWidth',()=>change('fit'));on('gsize',()=>change())
    on('scan',()=>{
      limit=num('limit',1,200);highlight=!highlight
      const runs=T.floats(T.merge(layers),limit)
      q('result').textContent=highlight?runs.length+' runs, including '+runs.filter(r=>r.edge).length+' at edges. '+runs.slice(0,10).map(r=>'Row '+(height()-r.j)+', stitch '+(r.x+1)+' ('+r.n+')').join(' · '):''
      q('scan').textContent=highlight?'Hide highlights':'Highlight runs';render()
    })
 }

 function point(e){
    const rect=canvas.getBoundingClientRect()
    return [Math.min(width()-1,Math.max(0,Math.floor((e.clientX-rect.left)*width()/rect.width))),Math.min(height()-1,Math.max(0,Math.floor((e.clientY-rect.top)*height()/rect.height)))]
 }
 canvas.onpointerdown=e=>{
   if(!tool||drag)return
   pending=null;highlight=false
   canvas.setPointerCapture(e.pointerId)
   const [x,y]=point(e)
   drag={x,y,rows:active(),id:e.pointerId}
   move(e)
 }
 function move(e){
   if(!drag||drag.id!==e.pointerId)return
   const [x,y]=point(e)
   if(tool==='Select')sel=T.box(drag.x,drag.y,x,y)
   else{
     let rows=T.shape(drag.rows,tool,drag.x,drag.y,x,y,ink,filled)
     if(sel)rows=T.put(active(),T.crop(rows,sel),sel.x,sel.y)
     pending=layers.map((l,i)=>i===idx?{...l,visible:true,rows}:l)
     if(tool==='Pen')Object.assign(drag,{x,y,rows})
   }
   render()
 }
 canvas.onpointermove=move
 canvas.onpointerup=e=>{
   if(!drag||drag.id!==e.pointerId)return
   move(e);drag=null
   if(tool==='Select'){tool='';refresh()}
   else if(pending){remember();layers=pending;pending=null;render()}
 }
 canvas.onpointercancel=()=>{drag=null;pending=null;render()}
 function close(){
   if(saving)return
   if(root.querySelector('.tsSave')){root.querySelector('.tsSave').remove();return}
   if((dirty||pending)&&!confirm('Discard unsaved changes to this copy?'))return
   root.close()
 }
 root.oncancel=e=>{e.preventDefault();close()}
 const observer=new ResizeObserver(render)
 root.onclose=()=>{observer.disconnect();root.remove();host.close?.()}
 on('close',close)
 on('undo',()=>undo(past,future));on('redo',()=>undo(future,past))
 on('select',()=>{pending=null;chooseTool(tool==='Select'?'':'Select');message('Drag a rectangle on the chart.')})
 on('all',()=>{sel=null;tool='';refresh()})
 on('chart',()=>{knit=false;render()});on('knit',()=>{tool='';knit=true;refresh()})
 on('fit',()=>{zoom=0;render()})
 for(const [id,k] of [['minus',.72],['plus',1.5]])on(id,()=>{zoom=Math.min(90,Math.max(.2,metrics.s*k));render()})
 tabs.forEach((t,i)=>on('tab'+i,()=>{tab=i;tool=tab===3?'Pen':'';if(tool)knit=false;pending=null;highlight=false;q('tools').scrollTop=0;refresh()}))
 on('save',()=>{
   if(pending)throw Error('Apply the preview first or switch tools to cancel it.')
   if(!layers.some(l=>l.visible))throw Error('Show at least one layer.')
   const form=document.createElement('form')
   form.className='tsSave'
   form.innerHTML='<div><h2>Save as new pattern</h2><label>Pattern name<input required maxlength="60"></label><p>Includes the two-color chart and editable layers. Your original stays unchanged.</p><div class="tsFlex"><button type="button">Cancel</button><button class="strong">Save copy</button></div><p role="status"></p></div>'
   root.append(form)
   const field=form.querySelector('input')
   field.value=input.name.slice(0,48)+' variation'
   field.select()
   form.querySelector('button').onclick=()=>{if(!saving)form.remove()}
   form.onsubmit=async e=>{
     e.preventDefault()
     const name=field.value.trim()
     const error=form.querySelector('[role=status]')
     if(!name||name===input.name){error.textContent='Give the copy a different name.';return}
     if(saving)return
     saving=true
     try{
       const data={format:'stitch/1',name,colors,rows:T.merge(layers),layers}
       await host.save(data)
       dirty=false;form.remove();root.close()
     }catch(e){error.textContent=e.message}
     finally{saving=false}
   }
 })
 root.onkeydown=e=>{
   if(e.target.matches('input,select')||root.querySelector('.tsSave'))return
   if((e.ctrlKey||e.metaKey)&&['z','y','s'].includes(e.key.toLowerCase())){
     e.preventDefault();e.stopPropagation()
     q(e.key==='s'?'save':e.key==='y'||e.shiftKey?'redo':'undo').click()
   }
 }
 root.showModal()
 observer.observe(board)
 refresh()
}

