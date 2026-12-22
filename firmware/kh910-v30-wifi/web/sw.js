const cache='studio-v1'
self.oninstall=e=>e.waitUntil(caches.open(cache).then(c=>c.addAll(['/','/catalog','/icon.png','/manifest.webmanifest'])))
self.onfetch=e=>{if(e.request.method==='GET'&&['/','/catalog','/icon.png','/manifest.webmanifest'].includes(new URL(e.request.url).pathname))e.respondWith(fetch(e.request).catch(()=>caches.match(e.request)))}
