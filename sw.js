// SKYJINN offline cache. Bump VERSION whenever index.html changes.
// Cache first: a return visit loads from this cache and downloads nothing. The browser re-checks this small file on
// each visit; a new VERSION downloads the game once in the background, then takes over (the page reloads on the menu).
// Install keeps only the core (the game page, icons, menu music); faction art (assets/*.webp) and battle music are
// cached the first time they are used, so the first visit downloads only what it plays.
const VERSION='skyjinn-v67';
const FILES=['./index.html','./manifest.json','./icon-192.png','./icon-maskable-192.png','./privacy/','./support/',
  './audio/music_menu.mp3','./audio/sting_victory.mp3','./audio/sting_defeat.mp3'];
// no-cache: revalidate with the server (a 304 when the page has just been downloaded) instead of downloading again
self.addEventListener('install',e=>{e.waitUntil(caches.open(VERSION).then(c=>c.addAll(FILES.map(f=>new Request(f,{cache:'no-cache'})))));self.skipWaiting()});
self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(ks=>Promise.all(ks.filter(k=>k!==VERSION).map(k=>caches.delete(k)))).then(()=>self.clients.claim()))});
const isRoot=q=>q.mode==='navigate'&&new URL(q.url).pathname===new URL(self.registration.scope).pathname;   // the bare URL is the game page
async function answer(q){const c=await caches.open(VERSION);
  const hit=await c.match(q,{ignoreSearch:true})||(isRoot(q)?await c.match('./index.html'):null);if(hit)return hit;
  try{const r=await fetch(q);if(r.status===200)c.put(q,r.clone());return r}
  catch(e){if(q.mode==='navigate')return c.match('./index.html');throw e}}   // offline and not cached: the game
// audio asks for byte ranges: keep the whole file in the cache and answer each range from it (works offline)
async function ranged(q){const c=await caches.open(VERSION);let r=await c.match(q.url,{ignoreSearch:true});
  if(!r){try{r=await fetch(q.url);if(r.status===200)await c.put(q.url,r.clone())}catch(e){return fetch(q)}}
  if(r.status!==200)return r;const b=await r.arrayBuffer(),n=b.byteLength,m=/bytes=(\d*)-(\d*)/.exec(q.headers.get('range')||'');
  const s=m&&m[1]?+m[1]:0,e=Math.min(n-1,m&&m[2]?+m[2]:n-1);
  return new Response(b.slice(s,e+1),{status:206,headers:{'Content-Type':r.headers.get('Content-Type')||'audio/mpeg','Content-Range':`bytes ${s}-${e}/${n}`,'Content-Length':String(e-s+1),'Accept-Ranges':'bytes'}})}
self.addEventListener('fetch',e=>{const q=e.request;if(q.method!=='GET'||new URL(q.url).origin!==location.origin)return;e.respondWith(q.headers.has('range')?ranged(q):answer(q))});
