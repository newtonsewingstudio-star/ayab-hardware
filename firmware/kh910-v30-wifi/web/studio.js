const $=id=>document.getElementById(id),click=(id,f)=>$(id).onclick=f,cv=$('board'),d=$('dialog'),body=$('body')
let icons={grid:'▦',knit:'⋁',folder:'▱',down:'⌄',download:'↓',play:'▷',edit:'✎',undo:'↶',redo:'↷',settings:'☰',pen:'✎',erase:'◇',fill:'◩',line:'╱',hand:'✥',minus:'−',plus:'+',fit:'⛶',swap:'⇄',x:'×',mirror:'◀▶',flip:'↕',invert:'◐',upload:'↑',shield:'✓'}
document.querySelectorAll('[data-icon]').forEach(e=>{let i=document.createElement('span');i.textContent=icons[e.dataset.icon];i.style.fontSize='19px';e.prepend(i);if(e.title)e.setAttribute('aria-label',e.title)})
function modal(t,h,wide=false){$('dtitle').textContent=t;body.innerHTML=h;d.className=wide?'wide':'';if(!d.open)d.showModal()}
click('close',()=>d.close())
for(let id of ['hide','drawer','shade'])click(id,()=>document.body.classList.toggle('drawer'))
let palette=['#19584d','#fff6df','#cd583e','#edaa44','#8ba999','#437494','#865b80','#303240']
function sample(k){return Array.from({length:32},(_,y)=>Array.from({length:48},(_,x)=>{
let a=Math.abs(x%16-7.5),b=Math.abs(y%16-7.5)
return [a+b==7||a+b==8||a+b==3||a+b>=14,(a+y)%8<3,Math.floor(x/4)%2!=Math.floor(y/4)%2,(a<2||b<2||a==b)&&a+b<11][k]?'#':'.'}).join(''))}
let state=JSON.parse(localStorage.chart||'null')||{name:'Nordic diamonds',rows:sample(0),colors:palette.slice(0,2)},past=[],future=[],tool='draw',ink=0,z=1,dx=0,dy=0,fabric=false,g,drag
function remember(){past.push(JSON.stringify(state));if(past.length>30)past.shift();future=[]}
function fit(){dx=dy=0;z=1;draw()}
function load(name,rows,colors=state.colors){if(!rows.length||rows.length>1024||rows[0].length<2||rows[0].length>200||rows.some(r=>typeof r!='string'||r.length!=rows[0].length||/[^.#]/.test(r)))return alert('Use 2–200 stitches and 1–1024 rows of # and .');remember();state={name,rows,colors};d.close();document.body.classList.remove('drawer');fit();save()}
function save(){try{localStorage.chart=JSON.stringify(state)}catch{$('saved').textContent='Save a copy'}$('undo').disabled=!past.length;$('redo').disabled=!future.length;$('name').textContent=state.name;$('dims').textContent=state.rows[0].length+' stitches × '+state.rows.length+' rows';colors();draw()}
for(let id of ['undo','redo'])click(id,()=>{let [a,b]=id=='undo'?[past,future]:[future,past];if(a.length){b.push(JSON.stringify(state));state=JSON.parse(a.pop());fit();save()}})
function colors(){$('colors').replaceChildren();state.colors.forEach((c,i)=>{let b=document.createElement('button');b.className='yarn '+(ink==i?'active':'');b.innerHTML='<span></span>'+(i?'Background':'Pattern')+'<small>'+(ink==i?'Selected':'')+'</small>';b.firstChild.style.background=c;b.onclick=()=>{ink=i;colors()};$('colors').append(b)})}
palette.forEach(c=>{let b=document.createElement('button');b.className='swatch';b.style.background=c;b.title=c;b.onclick=()=>{remember();state.colors[ink]=c;save()};$('swatches').append(b)})
click('swap',()=>{remember();state.colors.reverse();save()})
for(let id of ['mirror','flip','invert'])click(id,()=>{remember();state.rows=id=='flip'?state.rows.reverse():state.rows.map(r=>id=='mirror'?[...r].reverse().join(''):r.replace(/./g,c=>c=='#'?'.':'#'));save()})
function draw(){
let w=cv.clientWidth,h=cv.clientHeight,R=state.rows,W=R[0].length,H=R.length,s=Math.min((w-98)/W,(h-96)/H)*z,t=s*(fabric?.82:1),x=(w-W*s)/2+25+dx,y=(h-H*t)/2-18+dy
g={s,t,x,y};cv.width=w*2;cv.height=h*2;let c=cv.getContext('2d');c.scale(2,2);c.fillStyle='#47645b';c.textAlign='center';c.font='11px sans-serif'
let step=Math.max(5,5*Math.ceil(24/s/5))
for(let i=step;i<=W;i+=step)c.fillText(i,x+(i-.5)*s,y-8)
for(let j=step;j<=H;j+=step)c.fillText(j,x-16,y+(H-j+.5)*t+4)
c.fillStyle='#c5cbbf';c.fillRect(x,y,W*s,H*t)
for(let j=Math.max(0,Math.floor(-y/t));j<Math.min(H,(h-y)/t);j++)for(let i=Math.max(0,Math.floor(-x/s));i<Math.min(W,(w-x)/s);i++){
let a=x+i*s,b=y+j*t;c.fillStyle=state.colors[+(R[j][i]=='.')];let gap=!fabric&&s>5?.65:0;c.fillRect(a,b,s-gap,t-gap)
if(fabric&&s>4){c.strokeStyle='#0003';c.lineWidth=s*.16;c.beginPath();c.moveTo(a+.08*s,b);c.lineTo(a+s*.5,b+t);c.lineTo(a+.92*s,b);c.stroke()}}
$('scale').textContent=Math.round(z*100)+'%'}
new ResizeObserver(draw).observe(cv)
for(let id of ['fit','scale'])click(id,fit)
for(let id of ['in','out'])click(id,()=>{let a=Math.max(1,Math.min(128,z*(id=='in'?1.4:1/1.4)));dx*=a/z;dy*=a/z;z=a;draw()})
for(let id of ['chart','fabric'])click(id,()=>{fabric=id=='fabric';$('chart').classList.toggle('active',!fabric);$('fabric').classList.toggle('active',fabric);draw()})
document.querySelectorAll('[data-tool]').forEach(b=>b.onclick=()=>{tool=b.dataset.tool;document.querySelector('.rail .active').classList.remove('active');b.classList.add('active');$('position').textContent=b.title})
function paint(e){
let {s,t,x,y}=g,r=cv.getBoundingClientRect(),a=Math.floor((e.clientX-r.left-x)/s),b=Math.floor((e.clientY-r.top-y)/t),R=state.rows
if(e.type=='pointerdown'){cv.setPointerCapture(e.pointerId);drag={a,b,x:e.clientX,y:e.clientY,orig:R.slice()};if(tool!='pan')remember()}
if(!drag)return
if(tool=='pan'){dx+=e.clientX-drag.x;dy+=e.clientY-drag.y;drag.x=e.clientX;drag.y=e.clientY;draw();return}
if(!R[b]?.[a])return
let v=tool=='erase'||ink?'.':'#',put=(i,j)=>{if(R[j]?.[i])R[j]=R[j].slice(0,i)+v+R[j].slice(i+1)}
if(tool=='fill'){let old=R[b][a],q=[[a,b]];while(old!=v&&q.length){let [i,j]=q.pop();if(R[j]?.[i]!=old)continue;put(i,j);q.push([i+1,j],[i-1,j],[i,j-1],[i,j+1])}drag=null;save();return}
if(tool=='line')R=state.rows=drag.orig.slice()
let n=Math.max(1,Math.abs(a-drag.a),Math.abs(b-drag.b));for(let i=0;i<=n;i++)put(Math.round(a+(drag.a-a)*i/n),Math.round(b+(drag.b-b)*i/n))
if(tool!='line')Object.assign(drag,{a,b});draw()}
cv.onpointerdown=paint;cv.onpointermove=e=>{if(drag)paint(e)};cv.onpointerup=cv.onpointercancel=()=>{drag=null;save()}
function thumb(canvas,rows,cols=state.colors){let c=canvas.getContext('2d'),h=rows.length,w=rows[0].length;canvas.width=w;canvas.height=h;canvas.style.imageRendering='pixelated';rows.forEach((r,j)=>[...r].forEach((v,i)=>{c.fillStyle=cols[v=='#'?0:v=='.'?1:+v];c.fillRect(i,j,1,1)}))}
;['Diamonds','Herringbone','Checker','Stars'].forEach((n,i)=>{let b=document.createElement('button');b.innerHTML='<canvas></canvas>'+n;thumb(b.firstChild,sample(i).slice(0,24).map(r=>r.slice(0,32)),[palette[[0,2,5,6][i]],palette[1]]);b.onclick=()=>load(n,sample(i));$('samples').append(b)})
click('title',()=>{let n=prompt('Chart name',state.name);if(n){remember();state.name=n.slice(0,60);save()}})
click('new',()=>{modal('New chart','<form>Stitches<input id="w" type=number min=2 max=200 value=48 required>Rows<input id="h" type=number min=1 max=1024 value=32 required><button class="solid">Create</button></form>');body.firstChild.onsubmit=e=>{e.preventDefault();load('Untitled',Array(+$('h').value).fill('.'.repeat(+$('w').value)))}})
click('save',()=>{let a=document.createElement('a');a.download=state.name+'.stitch';a.href=URL.createObjectURL(new Blob([JSON.stringify({format:'stitch/1',...state})]));a.click();setTimeout(()=>URL.revokeObjectURL(a.href),10000)})
click('import',()=>$('open').click())
$('open').onchange=async e=>{let f=e.target.files[0];if(!f)return;e.target.value='';try{let n=f.name.replace(/\.[^.]+$/,'');if(f.size>16000000)throw Error()
if(/\.stitch$/i.test(f.name)){let o=JSON.parse(await f.text());load(n,o.rows,o.colors?.length==2&&o.colors.every(c=>/^#[a-f0-9]{6}$/i.test(c))?o.colors:state.colors)}
else if(/\.txt$/i.test(f.name))load(n,(await f.text()).trim().split(/\r?\n/))
else{let im=new Image();im.src=URL.createObjectURL(f);await im.decode();let a=document.createElement('canvas'),c=a.getContext('2d'),s=Math.min(1,200/im.width,1024/im.height),w=a.width=Math.max(2,Math.round(im.width*s)),h=a.height=Math.max(1,Math.round(im.height*s));c.fillStyle='white';c.fillRect(0,0,w,h);c.drawImage(im,0,0,w,h);let p=c.getImageData(0,0,w,h).data;load(n,Array.from({length:h},(_,j)=>Array.from({length:w},(_,i)=>{let k=(j*w+i)*4;return p[k]*.3+p[k+1]*.59+p[k+2]*.11<128?'#':'.'}).join('')));URL.revokeObjectURL(im.src)}}catch{alert('Cannot read this file.')}}
click('files',()=>{modal('File','<div class="filelist"><button id="blank">New chart</button><button id="browse">Pattern library</button><button id="upload">Open image, text or .stitch</button><button id="download">Save .stitch</button><a class="btn" href="/offline">Download offline editor</a></div>');for(let [a,b] of Object.entries({blank:'new',browse:'library',upload:'import',download:'save'}))click(a,()=>{d.close();$(b).click()})})
save()

let catalog,books=['Book I','Book II','Book III','Extras','KH910','Superba'],favorites=new Set(JSON.parse(localStorage.faves||'[]')),page=0,book='',query='',fav=false
$('import').insertAdjacentHTML('beforebegin','<button class="solid" id="library">Patterns · 2,277</button>')
function chunks(r){return r[5].match(new RegExp('.{'+r[2]+'}','g'))}
function titleOf(r){return books[r[0]]+' · '+String(r[1]).padStart(3,'0')}
async function library(){
modal('Pattern library','<p>Loading charts…</p>',true)
try{catalog??=await (await fetch('/catalog')).json()}catch{body.textContent='Connect to the desktop to load the library.';return}
body.innerHTML='<div class="filters"><input id="query" placeholder="Pattern number" inputmode="numeric"><select id="books"><option value="">All books</option>'+books.map((b,i)=>'<option value="'+i+'">'+b+'</option>').join('')+'</select><select id="type"><option value="">All entries</option><option value="unique">Hide duplicates</option><option value="dupes">Duplicates</option><option value="photo">Photo only</option><option value="2">Two colors</option><option value="3">Multicolor</option></select><button id="faves" title="Favorites">♥</button></div><p id="stats"></p><div class="catalog" id="list"></div><div class="pager"><button id="prev">Previous</button><span id="pages"></span><button id="next">Next</button></div><small>AYAB Patterns · Knit Studium / Joe Almond. Superba 870–900 are photo references.</small>'
$('books').value=book;$('query').value=query;$('type').value=window.filterColor||''
function render(){
let a=catalog.filter(r=>(book===''||r[0]==book)&&(!query||r[1]==+query)&&(!fav||favorites.has(titleOf(r)))&&(!window.filterColor||(window.filterColor=='unique'?!r[6]:window.filterColor=='dupes'?!!r[6]:window.filterColor=='photo'?!r[4].length:window.filterColor=='2'?r[4].length==2:r[4].length>2)))
let max=Math.max(1,Math.ceil(a.length/30));page=Math.max(0,Math.min(page,max-1))
$('stats').textContent=a.length+' entries · Select a chart to preview and repeat it.'
$('pages').textContent=(page+1)+' of '+max;$('prev').disabled=!page;$('next').disabled=page+1>=max;$('faves').classList.toggle('active',fav)
$('list').replaceChildren()
for(let r of a.slice(page*30,page*30+30)){
let t=document.createElement('div'),name=titleOf(r);t.className='tile'
t.innerHTML='<button class="pick"><canvas></canvas><b>'+name+'</b><small>'+r[2]+' × '+r[3]+' · '+r[4].length+' colors</small></button><button title="Favorite" class="fav '+(favorites.has(name)?'active':'')+'">'+(favorites.has(name)?'♥':'♡')+'</button>'
if(!r[4].length){let im=new Image();im.src='data:image/jpeg;base64,'+r[5];im.style='object-fit:contain;width:100%;height:110px';t.querySelector('canvas').replaceWith(im);t.querySelector('small').textContent='Photo only'}
else thumb(t.querySelector('canvas'),chunks(r),r[4].length==2?[palette[1],palette[0]]:r[4]);if(r[6])t.querySelector('small').textContent='= '+r[6];if(r[0]==5&&r[1]==493)t.querySelector('small').textContent='Blank source';t.firstChild.onclick=()=>detail(r);t.lastChild.onclick=()=>{if(favorites.has(name))favorites.delete(name);else favorites.add(name);localStorage.faves=JSON.stringify([...favorites]);render()};$('list').append(t)}
$('list').scrollTop=0}
click('next',()=>{page++;render()});click('prev',()=>{page--;render()});click('faves',()=>{fav=!fav;page=0;render()})
$('query').oninput=()=>{query=$('query').value.trim();page=0;render()};$('books').onchange=()=>{book=$('books').value;page=0;render()};$('type').onchange=()=>{window.filterColor=$('type').value;page=0;render()};render()}
click('library',library)
function detail(r){
if(!r[4].length||(r[0]==5&&r[1]==493)){
modal(titleOf(r),(!r[4].length?'<img style="width:100%;max-height:55vh;object-fit:contain" src="data:image/jpeg;base64,'+r[5]+'"><p>Photo only. No digital chart available.</p>':'<p>Source file is completely white. No usable stitch data.</p>')+'<button id="return">Back to gallery</button>');click('return',library);return}
let [b,n,w,h,cols]=r,rows=chunks(r),selected=new Set(cols.map((_,i)=>i).filter(i=>i>0||cols.length==1))
modal(titleOf(r),'<canvas class="patternDetail" style="object-fit:contain" id="detail"></canvas><p>'+w+' stitches × '+h+' rows. Select source colors for the dark stitches. This creates a two-tone simulation mask.</p><div class="choose" id="choose"></div><form><div class="flex"><label>Across<input id="ac" required type=number></label><label>Down<input id="dn" required type=number></label></div><div class="flex"><button type=button id="back">Back</button><button class="solid grow" id="use">Open chart</button></div></form>')
if(r[6])$('detail').insertAdjacentHTML('afterend','<p>Exact match to '+r[6]+'</p>');thumb($('detail'),rows,cols)
cols.forEach((c,i)=>{let btn=document.createElement('button');btn.innerHTML='<span style="background:'+c+'"></span>'+(i+1);btn.classList.toggle('active',selected.has(i));btn.onclick=()=>{if(selected.has(i))selected.delete(i);else selected.add(i);btn.classList.toggle('active',selected.has(i));$('use').disabled=!selected.size};$('choose').append(btn)})
Object.assign($('ac'),{min:w==1?2:1,max:Math.floor(200/w),value:w==1?2:1});Object.assign($('dn'),{min:1,max:Math.floor(1024/h),value:1})
click('back',library);body.querySelector('form').onsubmit=e=>{e.preventDefault();let lines=rows.map(x=>[...x].map(i=>selected.has(+i)?'#':'.').join('').repeat(+$('ac').value));load(titleOf(r),Array(+$('dn').value).fill(lines).flat())}}


let key=location.hash.slice(6),paired=false
if(location.hash.startsWith('#pair=')&&key.length==43){localStorage.pair=key;history.replaceState(null,'',location.pathname)}
async function api(route,data={}){let r=await fetch('/api/'+route,{method:'POST',headers:{'Content-Type':'application/json',Authorization:'Bearer '+localStorage.pair},body:JSON.stringify(data)}),a=await r.json();if(!r.ok)throw Error(a.error);return a}
async function check(){try{paired=!!localStorage.pair&&(await api('check')).ok}catch{paired=false}
$('linked').textContent=paired?'Desktop paired':'Local preview';$('linked').classList.toggle('on',paired)}
check()
let timer,job,session=0
d.onclose=()=>{session++;clearInterval(timer);if(job)api('cancel',{id:job}).catch(()=>{});job=null}
click('simulate',()=>{
let rows=state.rows,w=rows[0].length,h=rows.length,start=Math.floor((200-w)/2),i=0,epoch=++session
modal('Simulated passes','<canvas id="passChart"></canvas><p id="passInfo"></p><canvas id="bed"></canvas><input type=range id="range" min=1 max="'+h+'" value=1><div class="flex"><button id="playback" class="outline">Play</button><button id="send" class="solid grow">Send over Wi-Fi</button></div><progress value=0 max="'+2*h+'"></progress><p id="runstate"></p><small>Simulation only. No physical needle movement.</small>')
let info=$('runstate'),bar=body.querySelector('progress')
info.textContent=paired?'Ready for the V30 simulator.':'Scan the private QR code on the desktop to enable Wi-Fi.'
$('send').disabled=!paired
function show(){
let row=rows[h-1-i],c=$('passChart');thumb(c,rows,state.colors);c.style.objectFit='contain';let ctx=c.getContext('2d');ctx.fillStyle='#f57648';ctx.fillRect(0,h-1-i,w,1)
$('range').value=i+1;$('passInfo').textContent='Pass '+(i+1)+' / '+h+'   '+(i%2?'←':'→')+'    ·    '+(row.split('#').length-1)+' selected'
let a=$('bed');a.width=1000;a.height=100;ctx=a.getContext('2d');for(let j=0;j<200;j++){let on=row[j-start]=='#';ctx.fillStyle=on?'#9be3bb':'#647e78';ctx.fillRect(j*5,on?12:52,4,on?74:34)}}
function stop(){clearInterval(timer);timer=null;$('playback').textContent='Play'}
$('range').oninput=()=>{stop();i=+$('range').value-1;show()}
click('playback',()=>{if(timer){stop();return}if(i>=h-1)i=0;show();$('playback').textContent='Pause';timer=setInterval(()=>{if(i>=h-1)return stop();i++;show()},180)})
show()
click('send',async()=>{stop();$('send').disabled=true;info.textContent='Finding board…'
try{let a=await api('run',{rows});job=a.id
while(!a.done){if(epoch!=session){await api('cancel',{id:a.id});return}info.textContent=a.stage+' · '+a.n+' / '+h;bar.value=(a.stage=='Checking'?h:0)+a.n;await new Promise(r=>setTimeout(r,300));a=await api('status',{id:a.id})}
if(epoch!=session)return;job=null;if(a.error)throw Error(a.error)
if(a.masks.length!=h)throw Error('Incomplete transfer')
a.masks.forEach((hex,k)=>{for(let x=0;x<200;x++)if(!!(parseInt(hex.slice(2*(x>>3),2*(x>>3)+2),16)&1<<(x%8))!=(rows[h-1-k][x-start]=='#'))throw Error('Mask mismatch')})
bar.value=2*h;info.textContent='Verified all '+h+' passes on the ESP32.';stop();i=0;$('playback').click()
}catch(err){info.textContent=err.message}finally{if(epoch==session)$('send').disabled=!paired}})
})
if(location.protocol=='http:'&&window.isSecureContext&&'serviceWorker' in navigator)navigator.serviceWorker.register('/sw.js')


$('saved').insertAdjacentHTML('afterend','<button id="quickLib" title="Browse all Stitch World folders" style="width:auto;padding:0 12px;color:white;background:#15594e">Patterns</button>')
click('quickLib',()=>{book='';query='';page=0;fav=false;window.filterColor='';library()})
