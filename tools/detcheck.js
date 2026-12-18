// node tools/detcheck.js [seeds] [map]   or   bun tools/detcheck.js [seeds] [map]
// Runs the game's headless battle (window.__sky.sim) outside a browser, with a do-nothing stand-in for the page
// (canvas, DOM, audio, images). Node runs Chrome's JavaScript engine (V8) and Bun runs Safari's (JavaScriptCore),
// so the same seeds printing the same hashes under both shows the battle maths is identical in both engines.
// Prints one JSON line per match: seed, factions, map, winner, match time, and the stateHash of the final state.
// tools/simrun.js --det does the same check in real Chromium and WebKit pages through Playwright.
const fs=require('fs'),path=require('path');
const html=fs.readFileSync(path.join(__dirname,'..','index.html'),'utf8');
const a=html.indexOf('<script>'),b=html.lastIndexOf('</script>');
const code=html.slice(a+8,b);

// ---- a page that accepts every call and draws nothing ----
const noop=function(){};
const stub=new Proxy(noop,{
  get(t,k){if(k===Symbol.toPrimitive)return ()=>0;if(k==='length')return 0;if(k===Symbol.iterator)return function*(){};
    if(k==='then')return undefined;if(k in t)return t[k];return stub},
  set(t,k,v){t[k]=v;return true},apply(){return stub},construct(){return stub}});
const store={};
const bag=()=>new Proxy({},{get(t,k){if(k in t)return t[k];return stub},set(t,k,v){t[k]=v;return true}});
function el(){
  const e={style:bag(),dataset:{},classList:{add(){},remove(){},toggle(){},contains(){return false}},children:[],
    width:1280,height:720,innerHTML:'',textContent:'',value:'',
    getContext(){return stub},getBoundingClientRect(){return {left:0,top:0,right:1280,bottom:720,width:1280,height:720}},
    addEventListener(){},removeEventListener(){},appendChild(c){return c},removeChild(){},append(){},prepend(){},remove(){},
    querySelector(){return el()},querySelectorAll(){return []},setAttribute(){},getAttribute(){return null},
    toDataURL(){return 'data:,'},focus(){},blur(){},click(){},closest(){return null},insertBefore(c){return c},
    setPointerCapture(){},releasePointerCapture(){},animate(){return stub},scrollTo(){}};
  return new Proxy(e,{get(t,k){if(k in t)return t[k];return stub},set(t,k,v){t[k]=v;return true}})}
const g=globalThis;
g.window=g;g.self=g;
g.document={getElementById(){return el()},createElement(){return el()},querySelector(){return el()},querySelectorAll(){return []},
  addEventListener(){},removeEventListener(){},body:el(),documentElement:el(),head:el(),hidden:false,visibilityState:'visible',
  fonts:{ready:Promise.resolve(),load(){return Promise.resolve()}},createElementNS(){return el()},exitFullscreen(){},fullscreenElement:null};
g.Image=function(){return el()};g.Audio=function(){return el()};
g.AudioContext=g.webkitAudioContext=function(){return stub};
g.ResizeObserver=function(){return {observe(){},disconnect(){}}};
g.requestAnimationFrame=()=>0;g.cancelAnimationFrame=noop;
g.matchMedia=()=>({matches:false,addEventListener(){},addListener(){}});
g.localStorage={getItem(k){return k in store?store[k]:null},setItem(k,v){store[k]=String(v)},removeItem(k){delete store[k]}};
g.devicePixelRatio=1;g.innerWidth=1280;g.innerHeight=720;
g.addEventListener=noop;g.removeEventListener=noop;
g.location={search:'',hash:'',href:'http://localhost/',protocol:'http:',host:'localhost',pathname:'/'};
g.history={replaceState(){},pushState(){}};g.screen={orientation:{lock(){return Promise.reject()}}};
g.createImageBitmap=()=>Promise.reject();g.OffscreenCanvas=function(){return el()};
g.fetch=()=>Promise.reject(new Error('offline'));
try{Object.defineProperty(g,'navigator',{value:{userAgent:'detcheck',vibrate(){},maxTouchPoints:0,serviceWorker:undefined,storage:undefined,languages:['en']},configurable:true})}catch(e){}
const setT=g.setTimeout;g.setTimeout=(f,ms)=>0;g.setInterval=()=>0;   // the battle never waits on timers
(0,eval)(code);
g.setTimeout=setT;

const FAC=['djinn','verdant','mutant','knight','goblin','undead','auto','dragon','demon','frost','void','kitsune','abyss','para','dwarf','valk'];
// flags: --live (run the on-screen code path with lockstep timing), --draw (draw every tick too), --trace=N (hash every N ticks),
// --script (add scripted player actions and Forge levels on both sides, as a versus match will have)
const args=process.argv.slice(2),flag=k=>args.includes('--'+k),num=args.filter(a=>!a.startsWith('--'));
const tr=+((args.find(a=>a.startsWith('--trace='))||'').split('=')[1]||0);
const n=+num[0]||6,mapArg=num[1];
const engine=typeof Bun!=='undefined'?'JavaScriptCore (bun '+Bun.version+')':'V8 (node '+process.version+')';
console.error('engine: '+engine+(flag('live')?' · live path':' · sim path')+(flag('draw')?' · drawing':''));
const maps=mapArg?[mapArg]:['dunes','bridge','volcano','frozen','tech','forest'];
for(let i=0;i<n;i++){const seed=(1000+i*7919)>>>0,f=FAC[i%FAC.length],e=FAC[(i*5+3)%FAC.length]===f?FAC[(i+1)%FAC.length]:FAC[(i*5+3)%FAC.length],m=maps[i%maps.length];
  const o0={seed,live:flag('live'),draw:flag('draw'),trace:tr};
  if(flag('script')){o0.forge=[{hp:10,dmg:10,gold:10},{hp:4,dmg:7,gold:2}];o0.inputs=[];
    for(let t=240;t<9000;t+=420){const s=(t/420|0)%2;o0.inputs.push({tick:t,side:s,t:'inc'},{tick:t+30,side:s,t:t%840<420?'wish':'shield',x:600+((t*37)%900)})}}
  const r=window.__sky.sim(f,'hard',true,e,m,o0);
  const o={seed,f,e,m,win:r.win,why:r.why,t:r.t,ticks:r.ticks,hash:r.hash,ms:r.ms};if(tr)o.trace=r.trace;
  console.log(JSON.stringify(o))}
