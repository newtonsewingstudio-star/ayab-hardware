const $=id=>document.getElementById(id),click=(id,f)=>$(id).onclick=f,cv=$('board'),d=$('dialog'),body=$('body')
let icons={grid:'▦',knit:'⋁',folder:'▱',down:'⌄',download:'↓',play:'▷',edit:'✎',undo:'↶',redo:'↷',settings:'☰',pen:'✎',erase:'◇',fill:'◩',line:'╱',hand:'✥',minus:'−',plus:'+',fit:'⛶',swap:'⇄',x:'×',mirror:'◀▶',flip:'↕',invert:'◐',upload:'↑',shield:'✓'}
document.querySelectorAll('[data-icon]').forEach(e=>{let i=document.createElement('span');i.textContent=icons[e.dataset.icon];i.style.fontSize='19px';e.prepend(i);if(e.title)e.setAttribute('aria-label',e.title)})
function modal(t,h,wide=false){body.classList.remove('boardTransfer');$('dtitle').textContent=t;body.innerHTML=h;d.className=wide?'wide':'';if(!d.open)d.showModal()}
click('close',()=>d.close())
for(let id of ['hide','drawer','shade'])click(id,()=>document.body.classList.toggle('drawer'))
let palette=['#19584d','#fff6df','#cd583e','#edaa44','#8ba999','#437494','#865b80','#303240']
function sample(k){return Array.from({length:32},(_,y)=>Array.from({length:48},(_,x)=>{
let a=Math.abs(x%16-7.5),b=Math.abs(y%16-7.5)
return [a+b==7||a+b==8||a+b==3||a+b>=14,(a+y)%8<3,Math.floor(x/4)%2!=Math.floor(y/4)%2,(a<2||b<2||a==b)&&a+b<11][k]?'#':'.'}).join(''))}
let state=JSON.parse(localStorage.chart||'null')||{name:'Nordic diamonds',rows:sample(0),colors:palette.slice(0,2)},past=[],future=[],tool='draw',ink=0,z=1,dx=0,dy=0,fabric=false,g,drag
function remember(){past.push(JSON.stringify(state));if(past.length>30)past.shift();future=[]}
function fit(){dx=dy=0;z=1;draw()}
function load(name,rows,colors=state.colors,layers){if(!rows.length||rows.length>1024||rows[0].length<2||rows[0].length>200||rows.some(r=>typeof r!='string'||r.length!=rows[0].length||/[^.#]/.test(r)))return alert('Use 2–200 stitches and 1–1024 rows of # and .');remember();state={name,rows,colors,layers};d.close();document.body.classList.remove('drawer');fit();save();if(window.studioGuide?.active)window.studioGuide.screen("colors")}
function save(){if(state.layers){try{if(StitchTransforms.merge(state.layers).join()!=state.rows.join())delete state.layers}catch{delete state.layers}}window.studioGuide?.record();try{localStorage.chart=JSON.stringify(state)}catch{$('saved').textContent='Save a copy'}$('undo').disabled=!past.length;$('redo').disabled=!future.length;$('name').textContent=state.name;$('dims').textContent=state.rows[0].length+' stitches × '+state.rows.length+' rows';colors();draw()}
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
if(fabric&&s>4&&yarnTexture.naturalWidth)c.drawImage(yarnTexture,a,b,s,t)}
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
click('title',()=>{let n=prompt('Chart name',state.name);if(n){remember();state.name=n.slice(0,60);save()}})
click('new',()=>{modal('New chart','<form>Stitches<input id="w" type=number min=2 max=200 value=48 required>Rows<input id="h" type=number min=1 max=1024 value=32 required><button class="solid">Create</button></form>');body.firstChild.onsubmit=e=>{e.preventDefault();load('Untitled',Array(+$('h').value).fill('.'.repeat(+$('w').value)))}})
click('save',()=>{let a=document.createElement('a');a.download=state.name+'.stitch';a.href=URL.createObjectURL(new Blob([JSON.stringify({format:'stitch/1',rows:state.rows,name:state.name,colors:state.colors,layers:state.layers})]));a.click();setTimeout(()=>URL.revokeObjectURL(a.href),10000)})
click('import',()=>$('open').click())
$('open').onchange=async e=>{let f=e.target.files[0];if(!f)return;e.target.value='';try{let n=f.name.replace(/\.[^.]+$/,'');if(f.size>16000000)throw Error()
if(/\.stitch$/i.test(f.name)){let o=JSON.parse(await f.text());load(n,o.rows,o.colors?.length==2&&o.colors.every(c=>/^#[a-f0-9]{6}$/i.test(c))?o.colors:state.colors,o.layers)}
else if(/\.txt$/i.test(f.name))load(n,(await f.text()).trim().split(/\r?\n/))
else{let im=new Image();im.src=URL.createObjectURL(f);await im.decode();let a=document.createElement('canvas'),c=a.getContext('2d'),s=Math.min(1,200/im.width,1024/im.height),w=a.width=Math.max(2,Math.round(im.width*s)),h=a.height=Math.max(1,Math.round(im.height*s));c.fillStyle='white';c.fillRect(0,0,w,h);c.drawImage(im,0,0,w,h);let p=c.getImageData(0,0,w,h).data;load(n,Array.from({length:h},(_,j)=>Array.from({length:w},(_,i)=>{let k=(j*w+i)*4;return p[k]*.3+p[k+1]*.59+p[k+2]*.11<128?'#':'.'}).join('')));URL.revokeObjectURL(im.src)}}catch{alert('Cannot read this file.')}}
click('files',()=>{modal('File','<div class="filelist"><button id="blank">New chart</button><button id="browse">Pattern library</button><button id="upload">Open image, text or .stitch</button><button id="download">Save .stitch</button><a class="btn" href="/offline">Download offline editor</a></div>');for(let [a,b] of Object.entries({blank:'new',browse:'library',upload:'import',download:'save'}))click(a,()=>{d.close();$(b).click()})})
save()

let collections=new Map(JSON.parse(localStorage.studioLists||'[]')),selectedList=''
let chosenType='',sortMode='By type'
const originals=['Diamonds','Herringbone','Checker','Stars']
let catalog,books=['Book I','Book II','Book III','Extras','KH910','Superba','Studio Originals'],favorites=new Set(JSON.parse(localStorage.faves||'[]')),page=0,book='',query='',fav=false
$('import').insertAdjacentHTML('beforebegin','<button class="solid" id="library">Patterns · 2,281</button>')
function chunks(r){return r[5].match(new RegExp('.{'+r[2]+'}','g'))}
function titleOf(r){if(r[0]===6)return originals[r[1]-1];return books[r[0]]+' · '+String(r[1]).padStart(3,'0')}
async function library(){
modal('Pattern library','<p>Loading charts…</p>',true)
try{catalog??=(await (await fetch('/catalog')).json()).concat(originals.map((name,i)=>[6,i+1,48,32,['#ffefce','#18544e'],sample(i).join('').replaceAll('.','0').replaceAll('#','1'),null,['Studio Originals']]))}catch{body.textContent='Connect to the desktop to load the library.';return}
body.innerHTML='<div class="flex" style="margin-bottom:8px"><select class="grow" aria-label="Pattern type" id="kind"><option value="">All pattern types</option></select><select aria-label="Sort" id="sortMode"><option>By type</option><option>Fewest stitches</option><option>Most stitches</option><option>By number</option></select><button id="clearFilters">Clear filters</button></div><div class="filters"><input id="query" placeholder="Pattern number" inputmode="numeric"><select id="books"><option value="">All books</option>'+books.map((b,i)=>'<option value="'+i+'">'+b+'</option>').join('')+'</select><select id="type"><option value="">All entries</option><option value="unique">Hide duplicates</option><option value="dupes">Duplicates</option><option value="photo">Photo only</option><option value="2">Two colors</option><option value="3">Multicolor</option></select><button id="faves" title="Favorites">♥</button></div><p id="stats"></p><div class="catalog" id="list"></div><div class="pager"><button id="prev">Previous</button><span id="pages"></span><button id="next">Next</button></div><small>AYAB Patterns · Knit Studium / Joe Almond. Superba 870–900 are photo references.</small>'
if(window.studioGuide?.active)$('stats').textContent='Choose a design'
let counts=new Map()
for(let r of catalog){r[7]??=['Other'];for(let tag of r[7])counts.set(tag,(counts.get(tag)||0)+1)}
for(let tag of [...counts.keys()].sort())$('kind').add(new Option(tag+' ('+counts.get(tag)+')',tag))
$('kind').value=chosenType;$('sortMode').value=sortMode
$('kind').onchange=()=>{chosenType=$('kind').value;page=0;render()}
$('sortMode').onchange=()=>{sortMode=$('sortMode').value;page=0;render()}
click('clearFilters',()=>{selectedList='';chosenType=book=query=window.filterColor='';sortMode='By type';fav=false;page=0;library()})
$('books').value=book;$('query').value=query;$('type').value=window.filterColor||''
function render(){
let a=catalog.filter(r=>(!selectedList||collections.get(selectedList)?.includes(titleOf(r)))&&(!window.studioGuide?.active||(r[4].length&&!(r[0]===5&&r[1]===493)))&&(!chosenType||r[7].includes(chosenType))&&(book===''||r[0]==book)&&(!query||r[1]==+query)&&(!fav||favorites.has(titleOf(r)))&&(!window.filterColor||(window.filterColor=='unique'?!r[6]:window.filterColor=='dupes'?!!r[6]:window.filterColor=='photo'?!r[4].length:window.filterColor=='2'?r[4].length==2:r[4].length>2)))
a.sort((x,y)=>Number(!x[4].length)-Number(!y[4].length)||(sortMode=='By type'?x[7][0].localeCompare(y[7][0]):sortMode=='Fewest stitches'?x[2]-y[2]:sortMode=='Most stitches'?y[2]-x[2]:x[1]-y[1])||x[2]-y[2]||x[1]-y[1])
let max=Math.max(1,Math.ceil(a.length/30));page=Math.max(0,Math.min(page,max-1))
$('stats').textContent=a.length+' entries · Select a chart to preview and repeat it.'
$('pages').textContent=(page+1)+' of '+max;$('prev').disabled=!page;$('next').disabled=page+1>=max;$('faves').classList.toggle('active',fav)
$('list').replaceChildren()
for(let r of a.slice(page*30,page*30+30)){
let t=document.createElement('div'),name=titleOf(r);t.className='tile'
t.innerHTML='<button class="pick"><canvas></canvas><b>'+name+'</b><small>'+r[2]+' × '+r[3]+' · '+r[4].length+' colors</small></button><button title="Favorite" class="fav '+(favorites.has(name)?'active':'')+'">'+(favorites.has(name)?'♥':'♡')+'</button>'
if(!r[4].length){let im=new Image();im.src='data:image/jpeg;base64,'+r[5];im.style='object-fit:contain;width:100%;height:110px';t.querySelector('canvas').replaceWith(im);t.querySelector('small').textContent='Photo only'}
else thumb(t.querySelector('canvas'),chunks(r),r[4].length==2?[palette[1],palette[0]]:r[4]);if(r[6])t.querySelector('small').textContent='= '+r[6];if(r[0]==5&&r[1]==493)t.querySelector('small').textContent='Blank source';let label=document.createElement('small');label.textContent=r[7][0];label.style.color='#15594e';t.firstChild.append(label);t.firstChild.onclick=()=>detail(r);t.lastChild.onclick=()=>{if(favorites.has(name))favorites.delete(name);else favorites.add(name);localStorage.faves=JSON.stringify([...favorites]);render()};$('list').append(t)}
$('list').scrollTop=0}
click('next',()=>{page++;render()});click('prev',()=>{page--;render()});click('faves',()=>{fav=!fav;page=0;render()})
$('query').oninput=()=>{query=$('query').value.trim();page=0;render()};$('books').onchange=()=>{book=$('books').value;page=0;render()};$('type').onchange=()=>{window.filterColor=$('type').value;page=0;render()};render()}
click('library',library)
function detail(r){
if(!r[4].length||(r[0]==5&&r[1]==493)){
modal(titleOf(r),(!r[4].length?'<img style="width:100%;max-height:55vh;object-fit:contain" src="data:image/jpeg;base64,'+r[5]+'"><p>Photo only. No digital chart available.</p>':'<p>Source file is completely white. No usable stitch data.</p>')+'<button id="return">Back to gallery</button>');click('return',library);return}
let [b,n,w,h,cols]=r,rows=chunks(r),selected=new Set(cols.map((_,i)=>i).filter(i=>i>0||cols.length==1))
modal(titleOf(r),'<canvas class="patternDetail" style="object-fit:contain" id="detail"></canvas><p>'+w+' stitches × '+h+' rows. Select source colors for the dark stitches. This creates a two-tone simulation mask.</p><div class="choose" id="choose"></div><form><div class="flex"><label>Across<input id="ac" required type=number></label><label>Down<input id="dn" required type=number></label></div><div class="flex"><button type=button id="back">Back</button><button id="place">Add to layout</button><button class="solid grow" id="use">Open chart</button></div></form>')
$('detail').insertAdjacentHTML('afterend','<p>'+r[7].join(' · ')+'</p>');if(r[6])$('detail').insertAdjacentHTML('afterend','<p>Exact match to '+r[6]+'</p>');thumb($('detail'),rows,cols)
$('back').insertAdjacentHTML('afterend','<button type="button" id="addCollection">+ Collection</button>')
click('addCollection',()=>collectPattern(r))
if(window.studioGuide?.active)$('use').textContent='Choose pattern'
cols.forEach((c,i)=>{let btn=document.createElement('button');btn.innerHTML='<span style="background:'+c+'"></span>'+(i+1);btn.classList.toggle('active',selected.has(i));btn.onclick=()=>{if(selected.has(i))selected.delete(i);else selected.add(i);btn.classList.toggle('active',selected.has(i));$('place').disabled=$('use').disabled=!selected.size};$('choose').append(btn)})
Object.assign($('ac'),{min:w==1?2:1,max:Math.floor(200/w),value:w==1?2:1});Object.assign($('dn'),{min:1,max:Math.floor(1024/h),value:1})
click('back',library);body.querySelector('form').onsubmit=e=>{e.preventDefault();let lines=rows.map(x=>[...x].map(i=>selected.has(+i)?'#':'.').join('').repeat(+$('ac').value));let motif=Array(+$('dn').value).fill(lines).flat();if(e.submitter?.id==='place')designer(motif);else load(titleOf(r),motif)}}


let key=location.hash.slice(6),paired=false
if(location.hash.startsWith('#pair=')&&key.length==43){localStorage.pair=key;history.replaceState(null,'',location.pathname)}
async function api(route,data={}){let r=await fetch('/api/'+route,{method:'POST',headers:{'Content-Type':'application/json',Authorization:'Bearer '+localStorage.pair},body:JSON.stringify(data)}),a=await r.json();if(!r.ok)throw Error(a.error);return a}
async function check(){try{paired=!!localStorage.pair&&(await api('check')).ok}catch{paired=false}
$('linked').textContent=paired?'Desktop paired':'Local preview';$('linked').classList.toggle('on',paired)}
check()
let timer,job,session=0
d.onclose=()=>{if(d.open)return;session++;clearInterval(timer);timer=null;if(job)api('cancel',{id:job}).catch(()=>{});job=null}
click('simulate',()=>{
let rows=state.rows,w=rows[0].length,h=rows.length,start=Math.floor((200-w)/2),i=0,epoch=++session
modal('Virtual machine','<canvas id="passChart"></canvas><p id="passInfo"></p><canvas id="bed"></canvas><div class="flex"><button id="resetPass">Reset</button><button id="prevPass">Back</button><button id="nextPass">Next</button><select id="rate" aria-label="Passes per second"><option value="1">1 / sec</option><option value="5" selected>5 / sec</option><option value="10">10 / sec</option><option value="20">20 / sec</option></select></div><input type=range id="range" min=1 max="'+h+'" value=1><div class="flex"><button id="playback"  class="outline">Play</button><button id="send" class="solid grow">Send over Wi-Fi</button></div><progress value=0 max="'+2*h+'"></progress><p id="runstate"></p><small>Simulation only. No physical needle movement.</small>')
if(window.studioGuide?.active)$('dtitle').textContent='Practice run'
$('playback').insertAdjacentHTML('afterend','<button id="expandKnit">Full screen</button>')
click('expandKnit',()=>{$('expandKnit').textContent=d.classList.toggle('expandKnit')?'Exit full screen':'Full screen'})
let info=$('runstate'),bar=body.querySelector('progress')
info.textContent=paired?'Ready for the board simulator.':'Scan the private QR code on the desktop to enable Wi-Fi.'
$('send').disabled=!paired
function show(){
let row=rows[h-1-i],c=$('passChart'),ctx;c.style.objectFit='contain';growFabric(c,rows,i+1)
$('range').value=i+1;$('passInfo').textContent='Pass '+(i+1)+' / '+h+'   '+(i%2?'←':'→')+'    ·    '+(row.split('#').length-1)+' selected'
let a=$('bed');a.width=1000;a.height=100;ctx=a.getContext('2d');for(let j=0;j<200;j++){let on=row[j-start]=='#';ctx.fillStyle=on?'#9be3bb':'#647e78';ctx.fillRect(j*5,on?12:52,4,on?74:34)}}
function stop(){clearInterval(timer);timer=null;$('playback').textContent='Play'}
$('range').oninput=()=>{stop();i=+$('range').value-1;show()}
for(let [id,step] of [['resetPass',-h],['prevPass',-1],['nextPass',1]])click(id,()=>{stop();i=Math.max(0,Math.min(h-1,i+step));show()})
$('rate').onchange=()=>{if(timer){stop();$('playback').click()}}
click('playback',()=>{if(timer){stop();return}if(i>=h-1)i=0;show();$('playback').textContent='Pause';timer=setInterval(()=>{if(i>=h-1)return stop();i++;show()},1000/+$('rate').value)})
show()
click('send',async()=>{stop();$('send').disabled=true;info.textContent='Finding board…'
try{let a=await api('run',{rows});job=a.id
while(!a.done){if(epoch!=session){await api('cancel',{id:a.id});return}info.textContent=a.stage+' · '+a.n+' / '+h;bar.value=(a.stage=='Checking'?h:0)+a.n;await new Promise(r=>setTimeout(r,300));a=await api('status',{id:a.id})}
if(epoch!=session)return;job=null;if(a.error)throw Error(a.error)
if(a.masks.length!=h)throw Error('Incomplete transfer')
a.masks.forEach((hex,k)=>{for(let x=0;x<200;x++)if(!!(parseInt(hex.slice(2*(x>>3),2*(x>>3)+2),16)&1<<(x%8))!=(rows[h-1-k][x-start]=='#'))throw Error('Mask mismatch')})
bar.value=2*h;info.textContent='Verified all '+h+' passes on the ESP32.';stop();i=0;if(!body.classList.contains('boardTransfer'))$('playback').click()
}catch(err){info.textContent=err.message}finally{if(epoch==session)$('send').disabled=!paired}})
})
if(location.protocol=='http:'&&window.isSecureContext&&'serviceWorker' in navigator)navigator.serviceWorker.register('/sw.js')


$('saved').insertAdjacentHTML('afterend','<button id="quickLib" title="Browse all Stitch World folders" style="width:auto;padding:0 12px;color:white;background:#15594e">Patterns</button>')
click('quickLib',()=>{selectedList='';book='';query='';page=0;fav=false;window.filterColor='';library()})

// Stockinette relief shared with the desktop renderer.
const yarnTexture=new Image()
yarnTexture.onload=draw
yarnTexture.src='data:image/png;base64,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'
function compose(base,motif,mode,across,down,x,y){
 let w=motif[0].length*across,h=motif.length*down,W=base[0].length,H=base.length,bx=0,by=0
 if(mode==='Above')by=h+y
 if(mode==='Below')y+=H
 if(mode==='Left')bx=w+x
 if(mode==='Right')x+=W
 if(mode==='Repeat only'){base=[];W=H=0}
 W=Math.max(W+bx,x+w);H=Math.max(H+by,y+h)
 if(W>200||H>1024)throw Error(W+' × '+H+' exceeds 200 stitches or 1024 rows')
 const rows=Array.from({length:H},()=>Array(W).fill('.'))
 base.forEach((r,j)=>rows[j+by].splice(bx,r.length,...r))
 for(let j=0;j<h;j++)for(let i=0;i<w;i++)
   if(motif[j%motif.length][i%motif[0].length]==='#')rows[j+y][i+x]='#'
 return rows.map(row=>row.join(''))
}
function designer(motif,repeat=false){
 modal('Layout designer',`<p>Place the motif relative to your current chart. Overlay adds dark stitches.</p>
 ${repeat?'<button type="button" id="pickMotif">Choose another pattern from library</button>':''}
 <form id="arrange"><select id="layoutPosition" aria-label="Position"><option>Above</option><option>Below</option><option>Left</option><option>Right</option><option>Overlay</option><option>Repeat only</option></select>
 <div style="display:grid;grid-template-columns:1fr 1fr;gap:8px;margin:12px 0">
 ${['Across','Down','Shift right (stitches)','Shift down (rows)'].map((n,i)=>`<label>${n}<input style="width:100%" type="number" required min="${+(i<2)}" max="1024" value="${+(i<2)}"></label>`).join('')}</div>
 <canvas id="layoutView" style="width:100%;height:25vh;object-fit:contain;background:#eeeae1"></canvas>
 <p id="layoutSize"></p><button id="applyLayout" class="solid">Apply layout</button></form>`)
 if(repeat)click('pickMotif',library)
 const form=$('arrange')
 $('layoutPosition').value=repeat?'Repeat only':'Below'
 let result
 function update(){
   $('applyLayout').disabled=true
   if(!form.checkValidity())return
   try{
     result=compose(state.rows,motif,$('layoutPosition').value,...Array.from(form.querySelectorAll('input'),e=>e.valueAsNumber))
     thumb($('layoutView'),result)
     $('layoutSize').textContent=result[0].length+' stitches × '+result.length+' rows'
     $('applyLayout').disabled=false
   }catch(err){$('layoutSize').textContent=err.message}
 }
 form.oninput=update
 form.onsubmit=e=>{e.preventDefault();if(!$('applyLayout').disabled)load(state.name,result)}
 update()
}
$('library').insertAdjacentHTML('afterend','<button class="outline" id="layout">Layout / repeat</button>')
click('layout',()=>designer(state.rows,true))
function growFabric(canvas,rows,n){
 const h=rows.length,w=rows[0].length,s=Math.min(48,1000/w,480/h/.8125),t=s*.8125
 canvas.width=Math.ceil(w*s)+4;canvas.height=Math.ceil(h*t)+38
 const c=canvas.getContext('2d')
 c.fillStyle='#eeeae1';c.fillRect(0,0,canvas.width,canvas.height)
 for(let j=h-n;j<h;j++)for(let i=0;i<w;i++){
   const x=2+i*s,y=36+j*t
   c.fillStyle=state.colors[+(rows[j][i]==='.')]
   c.fillRect(x,y,s+.5,t+.5)
   if(s>=5&&yarnTexture.naturalWidth)c.drawImage(yarnTexture,x,y,s,t)
 }
 const y=36+(h-n)*t
 c.fillStyle='#183b38';c.fillRect(0,y-7,canvas.width,7)
 c.fillStyle='#d76a40';c.fillRect(n%2?canvas.width-34:0,y-31,34,24)
}


// Studio navigation shared by all guided pages.
const navPaths=[
'M3 10 12 3l9 7v11h-6v-7H9v7H3Z',
'M12 2a10 10 0 1 1-.01 0M16 8l-2 6-6 2 2-6Z',
'M4 20l1-5L17 3l4 4L9 19zM14 6l4 4',
'M3 6V4h7l2 3h9v13H3ZM3 10h18',
'M3 6q6 0 9 12Q15 6 21 6M3 12q5 1 6 8m12-8q-5 1-6 8',
'M2 8h20v11H2ZM5 8V4h4v4M6 13v3m4-3v3m4-3v3m4-3v3',
'M3 6h5m4 0h9M3 18h10m4 0h4M3 12h11m4 0h3M8 4v4m9 8v4m-3-10v4',
'M3 12h18M12 3v18',
'M20 8h-6V2M4 16h6v6M14 8l7-7M10 16l-7 7']
const categories=['Fair Isle','Checks','Diagonals','Wide bands','Vertical stripes','Mirror symmetry','Sparse motifs','Lace','Studio Originals']
const schemes=[['#15584e','#fff0ce'],['#a94c39','#ffe8cd'],['#354d78','#cfdef0'],['#775672','#f3dbe0'],['#996421','#ffedb5'],['#426553','#dbe9c6']]
function icon(n){
 return '<svg viewBox="0 0 24 24" width="21" height="21" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="'+navPaths[n]+'"/></svg>'
}
function coverPattern(k){
 return Array.from({length:24},(_,y)=>Array.from({length:40},(_,x)=>{
  const a=Math.abs(x%16-7.5),b=Math.abs(y%16-7.5)
  return [(a===b||a<1||b<1||a+b===6)&&a+b<9||a+b>13,((x>>2)+(y>>2))%2,(x+y)%9<4,
   a+b===6||a+b===7||a+b<3||b>7||a+b>=13,x%7<3,a+b%4<4||a+b===9,a+b<2||a+b>13,(Math.abs(x%8-3.5)+Math.abs(y%8-3.5))===3,a+b===7||a+b===8||a+b===3||a+b>=14][k]?'#':'.'
 }).join(''))
}
function knitCard(el,rows,cols,size){
 const c=document.createElement('canvas')
 el.append(c)
 const drawTile=()=>{
  const w=Math.max(1,el.clientWidth),h=Math.max(1,el.clientHeight),s=size*2,t=Math.round(s*.8125)
  c.width=2*w;c.height=2*h
  const ctx=c.getContext('2d')
  for(let j=0;j<c.height/t;j++)for(let i=0;i<c.width/s;i++){
    const row=rows[j%rows.length]
    ctx.fillStyle=cols[+(row[i%row.length]==='.')]
    ctx.fillRect(i*s,j*t,s,t)
    if(yarnTexture.naturalWidth)ctx.drawImage(yarnTexture,i*s,j*t,s,t)
  }
 }
 const observer=new ResizeObserver(()=>{if(el.isConnected)drawTile();else observer.disconnect()})
 observer.observe(el)
 if(!yarnTexture.complete)yarnTexture.addEventListener('load',drawTile,{once:true})
 drawTile()
}
function dress(step,host,recent,screen,advanced,record){
 const $el=(tag,cls,p,text)=>{
  const e=document.createElement(tag);e.className=cls
  if(text!==undefined)e.textContent=text
  p.append(e);return e
 }
 const btn=(p,label,fn,cls='',i=-1)=>{
   const b=$el('button',cls,p,label)
   if(i>=0)b.insertAdjacentHTML('afterbegin',icon(i))
   b.onclick=fn;return b
 }
 const simple=['home','recent','discover','settings','machine','design'].includes(step)
 const wrap=host.querySelector('.easyWrap'),foot=host.querySelector('.easyFoot')
 const create=()=>{const n=prompt('Name your pattern','My pattern');if(n?.trim()){load(n.trim().slice(0,50),Array(12).fill('.'.repeat(16)));screen('draw')}}
 const theme=localStorage.studioTheme==='dark'
 document.body.classList.toggle('night',theme)
 host.querySelector('.easyHead').remove()
 const shell=$el('div','studioShell',host),rail=$el('div','studioRail',shell)
 const brand=btn(rail,'Stitch Studio',()=>screen('home'),'studioLogo')
 brand.prepend(document.querySelector('.brand svg').cloneNode(true))
 const names=['Home','Discover','Design','My Projects','Knit','Machine','Settings']
 const pages=['home','discover','design','recent','preview','machine','settings']
 let current=pages.indexOf(step)
 if(current<0)current=2
 const links=$el('div','railLinks',rail)
 pages.forEach((p,i)=>{
  let b=btn(links,names[i],()=>screen(p),i===current?'here':'',i)
  if(i===current)b.setAttribute('aria-current','page')
 })
 const more=btn(rail,'Advanced Mode',advanced,'expert',8)
 more.id='advancedEasy'
 const main=$el('div','studioMain',shell)
 const top=$el('div','studioTop',main)
 $el('h1','',top,step==='home'?'Studio home':names[current])
 const tools=$el('div','topTools',top)
 if(['draw','colors','size'].includes(step))btn(tools,'Transform Studio',startTransforms,'primary')
 btn(tools,'Import',()=>$('import').click(),'secondary')
 btn(tools,'New pattern',create,'clay',7)
 const panel=$el('div','studioPanel',main)
 if(simple)wrap.remove()
 else panel.append(wrap)
 main.append(foot)
 const section=(name,text,fn)=>{
   const h=$el('div','subheading',panel)
   $el('h2','',h,name)
   if(text)btn(h,text+'  →',fn,'link')
 }
 function fabric(parent,rows,cols,s,cls=''){
   const sw=$el('div','cloth '+cls,parent)
   knitCard(sw,rows,cols,s)
 }
 function libraryFilter(type='',star=false){
   selectedList='';chosenType=type;book=query='';fav=star;page=0
   window.filterColor=star?'':'unique'
   library()
 }
 function tiles(limit){
   const grid=$el('div','swatchGrid',panel)
   categories.slice(0,limit).forEach((cat,i)=>{
     let b=btn(grid,'',()=>libraryFilter(cat),'swatchTile')
     fabric(b,coverPattern(i),schemes[[0,1,2,4,5,3,2,0,1][i]],9)
     $el('strong','',b,cat)
   })
 }
 function projects(list){
   const grid=$el('div','swatchGrid projectsGrid',panel)
   for(const item of list){
     const b=btn(grid,'',()=>{
       remember();state=structuredClone(item);fit();save();screen('colors')
     },'swatchTile')
     fabric(b,item.rows,item.colors,7)
     $el('strong','',b,item.name)
     $el('small','',b,item.rows[0].length+' stitches × '+item.rows.length+' rows')
   }
 }
 function hero(){
    const card=$el('div','currentProject',panel)
    const info=$el('div','currentInfo',card)
    $el('small','eyebrow',info,'CURRENT PROJECT')
    $el('h2','',info,state.name)
    $el('div','',info,state.rows[0].length+' stitches × '+state.rows.length+' rows')
    const actions=$el('div','currentActions',info)
    btn(actions,'Continue design',()=>screen('colors'),'primary')
    btn(actions,'Knit',()=>screen('preview'),'secondary',4)
    const art=$el('div','projectArt',card)
    fabric(art,state.rows,state.colors,13,'heroCloth')
 }
 if(step==='home'){
   hero()
   section('Explore patterns','View all',()=>screen('discover'))
   tiles(4)
   section('Recent projects','My Projects',()=>screen('recent'))
   projects(recent.slice(0,3))
 }else if(step==='discover'){
   const tools=$el('div','discoverTools',panel)
   btn(tools,'Browse all patterns',()=>libraryFilter(),'primary')
   btn(tools,'♥  Favorites',()=>libraryFilter('',true),'secondary')
   for(const [name,items] of collections)btn(tools,name+' · '+items.length,()=>{selectedList=name;chosenType=book=query=window.filterColor='';fav=false;page=0;library()},'secondary')
   section('Browse by style')
   tiles(categories.length)
 }else if(step==='recent'){
   section('Recently opened','Open file',()=>$('import').click())
   projects(recent)
   $el('p','quiet',panel,'The six latest projects are stored in this browser. Save a copy to keep a project or move it to another device.')
 }else if(step==='design'){
   hero()
   section('Design tools')
   const tools=$el('div','discoverTools',panel)
   btn(tools,'Transform Studio',startTransforms,'primary')
   btn(tools,'Draw a pattern',create,'primary')
   btn(tools,'Edit stitch grid',advanced,'secondary')
   btn(tools,'Layout & repeats',()=>$('layout').click(),'secondary')
   btn(tools,'Choose pattern',()=>screen('discover'),'secondary')
   $el('p','quiet',panel,'Drop an image or .stitch file onto the studio to open it.')
 }else if(step==='machine'||step==='settings'){
   function option(name,note,label,fn){
     const card=$el('div','studioOption',panel),txt=$el('div','',card)
     $el('h3','',txt,name);$el('p','quiet',txt,note);btn(card,label,fn,'primary')
   }
   if(step==='machine'){
     option('Machine setup', 'View sensor readings, calibrate travel or test 16 virtual channels. Physical outputs stay disabled.', 'Open setup',()=>$('setup32').click())
     option('Carriage rehearsal','Follow your chart as the carriage moves. Use a measured full pass.','Rehearse',()=>$('rehearse').click())
     option('Pattern transfer',paired?'Desktop paired. Send a chart to verify each row.':'Scan the desktop pairing QR code to enable Wi-Fi transfer.', 'Review chart',()=>screen('preview'))
   }else{
     option('Appearance','Choose the studio color scheme on this device.',theme?'Light mode':'Dark mode',()=>{localStorage.studioTheme=theme?'light':'dark';screen(step)})
     option('Advanced Mode','Open the complete chart editor and machine tools. Your current project stays open.','Open editor',advanced)
     option('Save a copy','Keep a .stitch file with your pattern and yarn colors.','Download',()=>$('save').click())
   }
 }else if(step==='colors'){
   const row=$el('div','colorPairs',$('choices'))
   const back=row.previousElementSibling
   schemes.forEach((pair,i)=>{
    const b=btn(row,'',()=>{remember();state.colors=pair.slice();save();screen('colors')})
    b.title=['Pine','Clay','Denim','Plum','Honey','Sage'][i];b.setAttribute('aria-label',b.title+' yarns')
    b.style.background='linear-gradient(125deg,'+pair[0]+' 50%,'+pair[1]+' 50%)'
   })
   if(back)back.before(row)
 }
}


document.addEventListener('dragover',e=>{if(e.dataTransfer.types.includes('Files')){e.preventDefault();if(!d.open)document.body.classList.add('dragStudio')}})
document.addEventListener('dragleave',e=>{if(!e.relatedTarget)document.body.classList.remove('dragStudio')})
document.addEventListener('drop',e=>{
 e.preventDefault();document.body.classList.remove('dragStudio')
 if(!d.open&&e.dataTransfer.files.length)$('open').onchange({target:{files:e.dataTransfer.files}})
})
function collectPattern(r){
 let name=prompt('Collection name, for example Socks or Gifts')
 if(!name?.trim())return
 name=name.trim().slice(0,40)
 const items=collections.get(name)||[],key=titleOf(r)
 if(items.includes(key)){
   if(!confirm('Remove this pattern from '+name+'?'))return
   items.splice(items.indexOf(key),1)
 }else items.push(key)
 if(items.length)collections.set(name,items);else collections.delete(name)
 localStorage.studioLists=JSON.stringify([...collections])
 const origin=document.querySelector('#easy:not([hidden]) .discoverTools')
 if(origin)d.addEventListener('close',()=>{if(origin.isConnected)window.studioGuide.screen('discover')},{once:true})
 $('addCollection').textContent=items.includes(key)?'✓ '+name:'Removed'
}


function setupGuide(){
 const host=document.createElement('div')
 host.id='easy'
 document.body.append(host)
 const toggle=document.createElement('button')
 toggle.textContent='Simple Mode'
 toggle.id='simpleToggle'
 document.querySelector('header').prepend(toggle)
 toggle.onclick=()=>screen('home')
 let recent=[],saved=true,base=state.rows.slice(),step='home'
 const id=()=>Date.now().toString(36)+Math.random().toString(36).slice(2,7)
 try{recent=JSON.parse(localStorage.studioRecent||'[]')}catch{}
 state.projectId??=id()
 function record(){
   state.projectId??=id()
   recent=[structuredClone(state),...recent.filter(x=>x.projectId!==state.projectId)].slice(0,6)
   try{
     localStorage.chart=JSON.stringify(state)
     localStorage.studioRecent=JSON.stringify(recent)
     saved=true
   }catch{saved=false}
   if($('autoNote'))$('autoNote').textContent=saved?'Saved in this browser':'Storage full. Save a copy.'
 }
 function advanced(){
   host.hidden=true
   document.body.classList.remove('guided')
   document.querySelector('main').inert=document.querySelector('header').inert=false
   draw()
 }
 function render(){
   let cv=$('swatchView')
   if(!cv)return
   const rows=state.rows,w=rows[0].length,h=rows.length
   const s=Math.min(64,1300/w,1050/h/.8125),t=step==='draw'?s:s*.8125
   cv.width=Math.round(s*w);cv.height=Math.round(t*h)
   const ctx=cv.getContext('2d')
   for(let j=0;j<h;j++)for(let i=0;i<w;i++){
     ctx.fillStyle=state.colors[+(rows[j][i]==='.')]
     ctx.fillRect(i*s,j*t,s+.4,t+.4)
     if(step==='draw'){ctx.strokeStyle='#fff';ctx.lineWidth=3;ctx.strokeRect(i*s,j*t,s,t)}
     else if(s>=5&&yarnTexture.naturalWidth)ctx.drawImage(yarnTexture,i*s,j*t,s,t)
   }
   for(const el of host.querySelectorAll('[data-example]')){
     let op=el.dataset.example
     let demo=op==='mirror'?rows.map(r=>[...r].reverse().join('')):op==='flip'?rows.slice().reverse():rows
     thumb(el,demo,op==='invert'?state.colors.slice().reverse():state.colors)
   }
   $('easyName').textContent=state.name+'  ·  '+w+' stitches × '+h+' rows'
 }
 yarnTexture.addEventListener('load',render)
 function screen(next){
   selectedList='';step=next
   if(step==='home'||step==='colors'||step==='design')base=state.rows.slice()
   host.hidden=false
   document.body.classList.add('guided')
   document.body.classList.remove('drawer')
   document.querySelector('main').inert=document.querySelector('header').inert=true
   host.innerHTML=`<div class="easyHead"><button id="homeEasy">Stitch Studio  /  Home</button><span>Simple Mode</span><button id="advancedEasy">Advanced Mode</button></div>
   <div class="easyWrap"><div id="choices"></div><div class="easyCard"><div><canvas id="swatchView"></canvas></div><strong id="easyName"></strong></div></div>
   <div class="easyFoot"><span id="autoNote"></span><span>Simulation only · Outputs off</span><button id="easyExport">Save a copy</button></div>`
   host.scrollTop=0
   click('homeEasy',()=>screen('home'))
   click('advancedEasy',advanced)
   click('easyExport',()=>$('save').click())
   record()
   let box=$('choices')
   const title=(heading,hint,kicker='')=>{box.innerHTML='<small>'+kicker+'</small><h1>'+heading+'</h1><p>'+hint+'</p>'}
   function button(text,action,cls='',parent=box){
     let b=document.createElement('button')
     b.textContent=text;b.className=cls;b.onclick=action;parent.append(b);return b
   }
   function row(){
     let div=document.createElement('div');div.className='choiceRow';box.append(div);return div
   }
   function nav(back,forward,text){
     const bar=row()
     button('Back',()=>screen(back),'',bar)
     return button(text,forward,'primary',bar)
   }
   function transforms(){
     let bar=row()
     for(const [op,label] of [['mirror','↔ Mirror'],['flip','↕ Flip'],['invert','◐ Invert']])
       {
         const btn=button(label,()=>{$(op).click();base=state.rows.slice();render()},'soft',bar)
         const example=document.createElement('canvas')
         example.dataset.example=op
         example.style.cssText='width:64px;height:36px;object-fit:contain'
         btn.style.flexDirection='column'
         btn.prepend(example)
       }
   }
   if(step==='draw'){
     title('Draw a pattern','Tap squares to add or remove stitches.')
     let canvas=$('swatchView')
     canvas.style.cursor='crosshair'
     canvas.onclick=e=>{
       let r=canvas.getBoundingClientRect(),s=Math.min(r.width/16,r.height/12)
       let x=Math.floor((e.clientX-r.left-(r.width-16*s)/2)/s),y=Math.floor((e.clientY-r.top-(r.height-12*s)/2)/s)
       if(x<0||x>=16||y<0||y>=12)return
       remember()
       let line=state.rows[y]
       state.rows[y]=line.slice(0,x)+(line[x]==='#'?'.':'#')+line.slice(x+1)
       save();render()
     }
     button('Undo',()=>{if(past.length&&JSON.parse(past.at(-1)).projectId===state.projectId&&JSON.parse(past.at(-1)).rows.length===12&&JSON.parse(past.at(-1)).rows[0].length===16){$('undo').click();render()}})
     transforms()
     nav('home',()=>screen('colors'),'Next · Colors')
   }else if(step==='colors'){
     title('Pick your colors','Choose a color for each yarn. The preview updates as you go.','1 of 3   /   Yarn')
     state.colors.forEach((c,i)=>{
       let label=document.createElement('label')
       label.textContent=i?'Background yarn':'Pattern yarn'
       let input=document.createElement('input')
       input.type='color';input.value=c
       input.oninput=()=>{state.colors[i]=input.value;save();render()}
       label.append(input);box.append(label)
     })
     if(state.rows.length===12&&state.rows[0].length===16)button('Edit squares',()=>screen('draw'))
     button('Swap colors',()=>{$('swap').click();screen('colors')})
     transforms()
     nav('home',()=>screen('size'),'Next · Size')
   }else if(step==='size'){
     title('Repeat your pattern','Use 1 in both directions to keep the original size.','2 of 3   /   Size')
     let fields=['Across','Down'].map((n,i)=>{
       let label=document.createElement('label');label.textContent=n
       let input=document.createElement('input')
       Object.assign(input,{type:'number',min:1,max:Math.floor(i?1024/base.length:200/base[0].length),required:true,value:i?state.rows.length/base.length:state.rows[0].length/base[0].length})
       label.append(input);box.append(label);return input
     })
     let msg=document.createElement('p');box.append(msg)
     let proceed=nav('colors',()=>screen('preview'),'Next · Preview')
     for(let f of fields)f.oninput=()=>{
       proceed.disabled=fields.some(v=>!v.checkValidity())
       msg.textContent=proceed.disabled?'Use whole numbers up to '+fields[0].max+' across and '+fields[1].max+' down.':''
       if(!proceed.disabled){
         remember();state.rows=Array(+fields[1].value).fill(base.map(r=>r.repeat(+fields[0].value))).flat()
         save();render()
       }
     }
   }else if(step==='preview'){
     title('Preview your pattern','Send this pattern to the board for verification, or watch a practice run here. Needle outputs are disabled.','3 of 3   /   Preview')
     button('Send over Wi-Fi',()=>{
       $('simulate').click()
       $('dtitle').textContent='Send over Wi-Fi'
       body.classList.add('boardTransfer')
       $('runstate').setAttribute('role','status')
       $('runstate').insertAdjacentHTML('afterend','<small>Board verification only · No needle movement</small>')
       if(paired)$('send').click()
       else $('runstate').textContent='To send a pattern, scan the private pairing QR code shown by Stitch Web on your desktop. Then reopen this project.'
     },'primary')
     button('Change colors or size',()=>screen('colors'))
     button('Look closer',()=>{modal('Fabric preview','<canvas id="zoomEasy" style="width:100%;height:65vh;object-fit:contain"></canvas>',true);let c=$('zoomEasy'),img=$('swatchView');c.width=img.width;c.height=img.height;c.getContext('2d').drawImage(img,0,0)})
     nav('size',()=>{$('simulate').click();$('playback').click()},'Start simulation')
   }
   dress(step,host,recent,screen,advanced,record)
   render()
 }
 window.studioGuide={record,screen,get active(){return !host.hidden}}
 screen('home')
}
setupGuide()


$('layout').insertAdjacentHTML('afterend','<button class="outline" id="rehearse">Carriage rehearsal</button>')
click('rehearse',()=>{
 const epoch=++session
 modal('Carriage rehearsal',`<p>V31 / V32 · Outputs disabled. Measure a full left-to-right pass, then stop. Return to the left before tracking. Use the same endpoints each time.</p>
 <div class="flex"><label>Full travel in edges<input id="travel31" min="200" max="1000000" type="number"></label>
 <label>Polarity<select id="sign31"><option>+</option><option>-</option></select></label></div>
 <canvas width="1000" height="110" style="background:#193e39;width:100%;margin-top:15px" id="virtual31"></canvas>
 <p id="reading31" role="status"></p><div class="flex"><button id="measure31">Measure</button><button class="solid" id="follow31">Track chart</button><button id="stop31">Stop</button></div>
 <small>Estimated position only. USER on the board stops tracking.</small>`)
 const report=$('reading31'),meter=$('travel31'),sign=$('sign31'),ctx=$('virtual31').getContext('2d')
 let stopped=false
 function lock(on){
   $('measure31').disabled=$('follow31').disabled=on||!paired
   $('stop31').disabled=!on
 }
 report.textContent=paired?'Ready for V31 or V32.':'Pair with the desktop QR code first.'
 lock(false)
 click('stop31',()=>{stopped=true;report.textContent='Stopping…';if(job)api('cancel',{id:job}).catch(()=>{})})
 async function begin(measure){
   if(!measure&&(!meter.value||!meter.checkValidity())){report.textContent='Measure first or enter 200–1000000 edges.';return}
   lock(true);stopped=false
   report.textContent='Keep the carriage still until tracking or measurement starts.'
   let id
   try{
     let a=await api('run',{rows:state.rows,travel:measure?0:+meter.value,positive:sign.value==='+'})
     id=a.id
     if(session!==epoch)return
     job=id
     while(!stopped&&session===epoch){
       let v=a.motion
       if(v){
         if(measure&&v.travel){meter.value=v.travel;sign.value=v.polarity}
         report.textContent=v.status+' · '+v.finished+' / '+v.total+' passes · '+v.direction+' · '+v.travel+' edges · Estimated position '+v.position+' · Hall L '+v.left+' / R '+v.right+' · '+v.selected.length+' virtual selections'
         ctx.clearRect(0,0,1000,110)
         for(let j=1;j<=200;j++){
           ctx.fillStyle=v.selected.includes(j)?'#98e3c2':'#4f736c'
           ctx.fillRect((j-1)*5,25,4,70)
         }
         if(v.position){ctx.fillStyle='#ff9966';ctx.fillRect((v.position-1)*5,4,5,100)}
       }else report.textContent=a.stage+' · '+a.n+' / '+state.rows.length
       if(a.error)throw Error(a.error)
       if(a.done){id=null;break}
       await new Promise(r=>setTimeout(r,180))
       if(session===epoch&&!stopped)a=await api('status',{id})
     }
   }catch(e){report.textContent='Stopped. '+e.message}
   finally{
     if(id)await api('cancel',{id}).catch(()=>{})
     if(session===epoch){job=null;lock(false);if(stopped)report.textContent='Stopped. Return to the left before starting again.'}
   }
 }
 click('measure31',()=>begin(true));click('follow31',()=>begin(false))
})


$('rehearse').insertAdjacentHTML('beforebegin','<button id="setup32" class="solid">Machine setup · V32</button>')
click('setup32',()=>{
 modal('Machine setup · Outputs disabled',`
 <div class="flex"><button id="live32" class="solid">Connect to V32</button><button id="demo32">Try demo</button></div>
 <p id="src32"></p><div id="panel32" hidden>
 <strong id="status32"></strong><p id="adc32"></p>
 <canvas id="bed32" width="1000" height="62" style="width:100%;background:#163b35;border-radius:9px"></canvas>
 <h3>Calibration</h3><div id="pitch32"></div><p id="step32"></p>
 <div style="display:flex;flex-wrap:wrap"><button id="advance32" class="solid"></button><button id="reset32">Reset wizard</button><button id="zero32">Zero here at needle 1</button></div>
 <h3>Virtual solenoids</h3><small>Provisional repeating map, 1–16. No electrical output.</small>
 <div id="lamps32" style="display:grid;grid-template-columns:repeat(8,1fr);gap:5px;margin:8px 0"></div>
 <div style="display:flex;align-items:center;flex-wrap:wrap;gap:5px"><button id="sequence32" class="solid">Run 1–16</button><button id="stop32">Stop</button><input aria-label="Needle" id="needle32" type="number" min="1" max="200" value="1" style="width:80px;margin:0"><button id="map32">Map needle</button></div>
 <p id="last32" role="status"></p><small id="history32" style="white-space:pre-line"></small></div>`,true)
 const box=$('panel32'),src=$('src32'),ctx=$('bed32').getContext('2d')
 let id=null,timeout,busy=false,pending=null,closed=false
 function finish(){
   closed=true;clearTimeout(timeout)
   if(id)api('setup32',{op:'close',id}).catch(()=>{})
 }
 d.addEventListener('close',finish,{once:true})
 function render32(a){
   box.hidden=false
   src.textContent=a.source
   $('status32').textContent=a.status
   $('adc32').textContent=a.sensors
   $('pitch32').textContent=a.details
   $('step32').textContent=(a.stage+1)+' / 7   '+a.step
   $('advance32').textContent=a.action
   $('zero32').disabled=!a.ready
   $('last32').textContent=a.last
   $('history32').textContent=a.history.join('\n')
   ctx.clearRect(0,0,1000,62)
   for(let i=0;i<200;i++){
     ctx.fillStyle=a.position===i+1?'#ff9059':a.channel===i%16+1?'#9fd9bc':'#567a72'
     ctx.fillRect(i*5,a.position===i+1?0:11,4,44)
   }
   Array.from($('lamps32').children).forEach((b,i)=>b.style.background=a.channel===i+1?'#ef9969':a.passed.includes(i+1)?'#8ed1bc':'#dde7e1')
 }
 async function request(op,value=0){
   if(closed)return
   clearTimeout(timeout)
   if(busy){if(op!=='poll'&&op!=='demo'&&op!=='live')pending=[op,value];return}
   busy=true
   try{
     if(op==='demo'||op==='live'){
       box.hidden=true;src.textContent='Connecting…'
       if(id)await api('setup32',{op:'close',id}).catch(()=>{})
       id=null
     }
     const a=await api('setup32',{id,op,value})
     id=a.id
     if(closed||!box.isConnected){finish();return}
     render32(a)
     timeout=setTimeout(()=>request('poll'),170)
   }catch(e){src.textContent='Disconnected · '+e.message;box.hidden=true;id=null;pending=null}
   finally{busy=false;if(pending){const args=pending;pending=null;request(...args)}}
 }
 for(let i=1;i<=16;i++){
   let b=document.createElement('button');b.textContent=i;b.style.padding='0';b.onclick=()=>request('single',i);$('lamps32').append(b)
 }
 for(let op of ['live','demo','sequence','stop','zero','reset','advance'])click(op+'32',()=>request(op))
 click('map32',()=>{let v=$('needle32');v.required=true;if(v.reportValidity())request('map',+v.value)})
 src.textContent=paired?'Connect for live readings or use artificial demo data.':'Pair with the desktop QR code to open machine setup.'
 $('live32').disabled=$('demo32').disabled=!paired
})


function startTransforms(){
 const original=structuredClone(state)
 openTransform(original,{
  texture:yarnTexture,
  library:async()=>{
    catalog??=(await (await fetch('/catalog')).json()).concat(originals.map((name,i)=>[6,i+1,48,32,['#ffefce','#18544e'],sample(i).join('').replaceAll('.','0').replaceAll('#','1'),null,['Studio Originals']]))
    return catalog
  },
  title:titleOf,
  save:async data=>{
    const file=document.createElement('a')
    file.href=URL.createObjectURL(new Blob([JSON.stringify(data)],{type:'application/json'}))
    file.download=data.name+'.stitch'
    file.click()
    setTimeout(()=>URL.revokeObjectURL(file.href),30000)
    remember()
    state={name:data.name,rows:data.rows,colors:data.colors,layers:data.layers}
    fit();save()
    if(window.studioGuide?.active)window.studioGuide.screen('home')
  }
 })
}
$('layout').insertAdjacentHTML('beforebegin','<button class="solid" id="transformStudio">Transform Studio</button>')
click('transformStudio',startTransforms)

