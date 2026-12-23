// node tools/mptest.js [only]      (needs Playwright with Chromium: npm install --no-save playwright@1, and git for "solo")
// Two-browser tests of the online match. Starts tools/mp-relay.js and a static server for this folder, then runs real
// pages against them. Taps are real mouse clicks at screen pixels; "at" scheduling (__sky.mpAt) pins which tick they run
// on, so runs can be compared. Prints one JSON line per test and a summary; exits 1 if any test fails.
//   play      host taps alone, guest taps alone, both tap for the same tick: each lands on its own side, on both pages
//   side      cards, income, upgrade and a shield from each player hit the right side; the guest's mirrored tap lands at
//             the battlefield x it pointed at, near its own base
//   mirror    the same abstract tap plan run with the guest mirrored, nobody mirrored and everybody mirrored: identical
//             stateHash logs
//   narrow    phone-sized screens: every control inside the screen, big enough and not overlapping; taps at the
//             battlefield's edges stay on the battlefield and map the right way round
//   full      both players play a whole match (lockstep clock x8); both see the same end, from their own side;
//             the relay's FINAL record says 'over' with the same winner from both devices
//   desync    a battle changed on one page: logged on both pages and at the relay, with both devices; the match goes on, and
//             its end reads 'Result unconfirmed' on both pages and 'desynced' in the relay's FINAL record
//   desyncEnd the same with ?desync=end: the match ends on both
//   oneEnd    only one page's battle reaches the end: both show 'Result unconfirmed', the relay records 'desynced'
//   stall     a page that stops ticking but stays connected: the relay ends the match on both after its grace time (20 s);
//             the waiting page stopped sending at the barrier, so the relay saw no progress from it either
//   drop5     a page's socket drops and its battle freezes for 5 s: the relay holds the seat, the page rejoins, both go on
//   drop25    the same for 25 s: the relay ends the match at 20 s; the page that comes back is told it timed out
//   left      the pause button (leave, confirmed): the other page's match ends at once
//   close     a page that closes without Leave: only a lifecycle hint (pagehide), the seat is held, the relay ends it
//             as a stall after 20 s
//   reload    a page freezes 8 s, then reloads: seat held, it's told it can't resume, the other page is told it reloaded,
//             and the relay ends it as a stall 20 s after the last real frame (the reload doesn't reset the clock)
//   solo      tools/detcheck.js gives the same solo hashes as the tag Solo_baseline_v0
// Pass a test name to run only that one (e.g. node tools/mptest.js mirror).
const {spawn,execFileSync}=require('child_process'),http=require('http'),fs=require('fs'),path=require('path'),os=require('os');
const {chromium,devices}=require('playwright');
const ROOT=path.join(__dirname,'..'),RP=8796,HP=8797,SEED=12345,ONLY=process.argv[2]||'';
const TYPES={'.html':'text/html','.js':'text/javascript','.webp':'image/webp','.png':'image/png','.mp3':'audio/mpeg','.json':'application/json','.webmanifest':'application/manifest+json'};
const web=http.createServer((q,r)=>{const f=path.join(ROOT,decodeURIComponent(q.url.split('?')[0]).replace(/^\/$/,'/index.html'));
  if(!f.startsWith(ROOT)||!fs.existsSync(f)||fs.statSync(f).isDirectory()){r.writeHead(404);r.end();return}
  r.writeHead(200,{'content-type':TYPES[path.extname(f)]||'application/octet-stream'});fs.createReadStream(f).pipe(r)}).listen(HP,'127.0.0.1');
const RLOG=path.join(os.tmpdir(),`mp-relay-test-${process.pid}.log`);try{fs.unlinkSync(RLOG)}catch(e){}
// MPTEST_RELAY=cf runs the same tests against the hosted relay's code (relay/, Cloudflare) under `wrangler dev`
// (cd relay && npm ci first); its log lines are taken from wrangler's output
const CF=process.env.MPTEST_RELAY==='cf';
const relay=CF?spawn(path.join(ROOT,'relay','node_modules','.bin','wrangler'),['dev','--port',String(RP),'--ip','127.0.0.1','--var',`MP_SEED:${SEED}`,'--log-level','log'],{cwd:path.join(ROOT,'relay'),env:{...process.env,CI:'1',WRANGLER_SEND_METRICS:'false'},stdio:['ignore','pipe','inherit'],detached:true})
  :spawn(process.execPath,[path.join(__dirname,'mp-relay.js'),String(RP)],{env:{...process.env,MP_QUIET:'1',MP_SEED:String(SEED),MP_LOG:RLOG},stdio:'inherit'});
if(CF){let rest='';relay.stdout.on('data',d=>{rest+=d;const ls=rest.split('\n');rest=ls.pop();
  for(const l of ls){const m=l.replace(/\x1b\[[0-9;]*m/g,'').match(/\d\d:\d\d:\d\d\.\d{3} match .*/);if(m)fs.appendFileSync(RLOG,m[0]+'\n')}})}
const relayUp=async()=>{for(let i=0;i<120;i++){try{await new Promise((ok,no)=>http.get(`http://127.0.0.1:${RP}/`,r=>{r.resume();r.statusCode===200?ok():no()}).on('error',no));return}catch(e){await sleep(500)}}throw new Error('relay did not start')};
const rlog=match=>{try{return fs.readFileSync(RLOG,'utf8').split('\n').filter(l=>l.includes(`match ${match}:`)).map(l=>l.replace(/^\S+ match \S+ /,''))}catch(e){return []}};
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
let B,N=0;

// ---- a host page and a guest page in one match ----
async function pair(o={}){const match=`t${Date.now().toString(36)}${N++}`;const P=[];
  for(const [i,fac] of [[0,o.hf||'djinn'],[1,o.gf||'knight']]){
    const q=new URLSearchParams({mp:match,relay:`ws://127.0.0.1:${RP}`});if(o.desync)q.set('desync',o.desync);const mi=(o.mirror||[])[i];if(mi!=null)q.set('mirror',String(mi));if(o.rate)q.set('mprate',String(o.rate));if(o.dtest&&o.dtest[i])q.set('mpdesync',String(o.dtest[i]));
    const ctx=await B.newContext(o.device?{...devices[o.device]}:{viewport:o.vp||{width:1280,height:720}});const p=await ctx.newPage();const errs=[];
    p.on('pageerror',e=>errs.push(String(e)));p.on('console',m=>{if(m.type()==='warning'&&/\[mp\]/.test(m.text()))errs.push(m.text())});
    await p.goto(`http://127.0.0.1:${HP}/?${q}`);await p.waitForFunction(()=>window.__sky);await p.click(`#start .fac button[data-f="${fac}"]`);P.push({p,ctx,errs})}
  await P[0].p.click('#bPlay');await sleep(250);await P[1].p.click('#bPlay');
  for(const x of P)await x.p.waitForFunction(()=>{const g=window.__sky.game();return g&&g.mp&&g.tick>3},null,{timeout:30000});
  return {match,H:P[0],U:P[1],all:P,close:async()=>{for(const x of P)await x.ctx.close()}}}
const st=p=>p.evaluate(()=>{const g=window.__sky.game(),m=window.__sky.mp();return {...m,fac:g.fac,roster:g.roster,tier:g.tier,inc:g.incLvl,gold:g.gold,over:g.over,res:g.res,shields:g.shields.map(s=>({side:s.side,x:s.x})),wave:g.wave,hash:window.__sky.stateHash(),endT:document.getElementById('endT').textContent,endShown:!document.getElementById('end').classList.contains('hide')}});
const tick=p=>p.evaluate(()=>window.__sky.game().tick);
const waitTick=async(p,t,ms=30000)=>p.waitForFunction(t=>window.__sky.game().tick>=t||window.__sky.game().over,t,{timeout:ms});
const waitWish=async(p,ms=60000)=>p.waitForFunction(()=>{const b=document.getElementById('bShield');return b&&!b.disabled},null,{timeout:ms});
// the tick both pages' taps are scheduled for: comfortably ahead of both pages' clocks
async function at(Pr,ahead=40){const t=Math.max(await tick(Pr.H.p),await tick(Pr.U.p))+ahead;for(const x of Pr.all)await x.p.evaluate(t=>window.__sky.mpAt(t),t);return t}
async function unAt(Pr){for(const x of Pr.all)await x.p.evaluate(()=>window.__sky.mpAt(null))}
async function tapCard(p,i){const c=(await p.$$('#units .card'))[i];const b=await c.boundingBox();await p.mouse.click(b.x+b.width/2,b.y+b.height/2)}
async function longPress(p,i){const c=(await p.$$('#units .card'))[i];const b=await c.boundingBox();await p.mouse.move(b.x+b.width/2,b.y+b.height/2);await p.mouse.down();await sleep(550);await p.mouse.up()}
// a shield tap at a plain-view canvas pixel px (the mirrored view taps the mirror image of it: the same battlefield point)
async function shieldAtPx(p,px){await p.click('#bShield');const r=await p.evaluate(()=>{const b=document.getElementById('cv').getBoundingClientRect();return {l:b.left,t:b.top,w:b.width,h:b.height,mir:window.__sky.mp().mirror}});
  const x=r.l+(r.mir?r.w-px:px),y=r.t+r.h*0.62;await p.mouse.click(x,y)}
const same=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
const sum=o=>Object.values(o).reduce((a,b)=>a+b,0);
const results=[];
async function test(name,fn){if(ONLY&&ONLY!==name)return;const t0=Date.now();let r;
  try{r=await fn()}catch(e){r={ok:false,error:String(e&&e.message||e).split('\n')[0]}}
  r={test:name,ok:!!r.ok,s:Math.round((Date.now()-t0)/1000),...r};results.push(r);console.log(JSON.stringify(r))}

(async()=>{await relayUp();B=await chromium.launch();await sleep(300);
try{
await test('play',async()=>{const Pr=await pair();try{const {H,U}=Pr;
  // 1. host alone
  let T=await at(Pr);await tapCard(H.p,0);await unAt(Pr);await waitTick(H.p,T+2);await waitTick(U.p,T+2);
  let h=await st(H.p),u=await st(U.p);const host1=sum(h.roster[0])===1&&sum(h.roster[1])===0&&same(h.roster,u.roster)&&same(h.gold,u.gold);
  // 2. guest alone
  T=await at(Pr);await tapCard(U.p,0);await unAt(Pr);await waitTick(H.p,T+2);await waitTick(U.p,T+2);
  h=await st(H.p);u=await st(U.p);const guest1=sum(h.roster[0])===1&&sum(h.roster[1])===1&&same(h.roster,u.roster)&&same(h.gold,u.gold);
  // 3. both for the same tick
  T=await at(Pr);await Promise.all([tapCard(H.p,1),tapCard(U.p,1)]);await unAt(Pr);await waitTick(H.p,T+2);await waitTick(U.p,T+2);
  h=await st(H.p);u=await st(U.p);const both=sum(h.roster[0])===2&&sum(h.roster[1])===2&&same(h.roster,u.roster)&&same(h.gold,u.gold);
  const clean=h.desync===0&&u.desync===0&&h.late===0&&u.late===0&&!H.errs.length&&!U.errs.length;
  return {ok:host1&&guest1&&both&&clean,host1,guest1,both,clean,roster:h.roster,checked:[h.checked,u.checked],errors:[...H.errs,...U.errs].slice(0,3)}}finally{await Pr.close()}});

await test('side',async()=>{const Pr=await pair({rate:4});try{const {H,U}=Pr;
  // income and an upgrade from each side (the upgrade opens the info sheet with a long press)
  let T=await at(Pr,150);await H.p.click('#bInc');await U.p.click('#bInc');await unAt(Pr);await waitTick(H.p,T+2);await waitTick(U.p,T+2);
  let h=await st(H.p),u=await st(U.p);const inc=same(h.inc,[1,1])&&same(u.inc,[1,1]);
  await H.p.waitForFunction(()=>window.__sky.game().gold[0]>=200&&window.__sky.game().gold[1]>=200,null,{timeout:60000});
  T=await at(Pr,480);for(const x of [H,U]){await longPress(x.p,0);await x.p.click('#shUp');await x.p.click('#shX')}await unAt(Pr);await waitTick(H.p,T+2);await waitTick(U.p,T+2);
  h=await st(H.p);u=await st(U.p);const up=Object.values(h.tier[0]).includes(2)&&Object.values(h.tier[1]).includes(2)&&same(h.tier,u.tier);
  // a shield from each player, aimed through each player's own view: pin both cameras to the same place first
  await waitWish(H.p);await waitWish(U.p);
  // the host's camera over its own (left) end of the world, the guest's over its own (right) end
  const cams=[await H.p.evaluate(()=>window.__sky.pinCam(0))];
  const gcam=await U.p.evaluate(()=>window.__sky.pinCam(1e6));
  T=await at(Pr,300);
  await shieldAtPx(H.p,300);
  const ug=await U.p.evaluate(()=>{const b=document.getElementById('cv').getBoundingClientRect();return {w:b.width}});
  await shieldAtPx(U.p,ug.w-300);   // plain pixel w-300 = 300 px from the guest's own (mirrored) left edge
  await unAt(Pr);await waitTick(H.p,T+2);await waitTick(U.p,T+2);
  h=await st(H.p);u=await st(U.p);
  const s0=h.shields.find(s=>s.side===0),s1=h.shields.find(s=>s.side===1);
  const scr=await Promise.all([H.p.evaluate(x=>window.__sky.toScreen(x).x,s0?s0.x:0),U.p.evaluate(x=>window.__sky.toScreen(x).x,s1?s1.x:0)]);
  // each shield is on its own side's half of the world, and shows on screen where its player tapped (300 px from that
  // player's left edge; the guest's view is mirrored, so its base is on its left too)
  const shield=!!s0&&!!s1&&same(h.shields,u.shields)&&s0.x<s1.x&&Math.abs(scr[0]-300)<=2&&Math.abs(scr[1]-300)<=2;
  const clean=h.desync===0&&u.desync===0&&h.late===0&&u.late===0&&!H.errs.length&&!U.errs.length;
  return {ok:inc&&up&&shield&&clean,inc,up,shield,shields:h.shields,onScreen:scr.map(Math.round),cams:[cams[0],gcam],mirror:[h.mirror,u.mirror],clean,errors:[...H.errs,...U.errs].slice(0,3)}}finally{await Pr.close()}});

await test('mirror',async()=>{
  // one abstract plan: card taps, income, and shields at plain-view pixels with the camera pinned, all at fixed ticks
  const PLAN=[{t:90,a:[['card',0],['card',1]]},{t:120,a:[['inc']]},{t:200,a:[['card',2],['card',0]]},{t:300,a:[['card',1]]},{t:360,a:[['shield',260]]}];
  const END=420,runs={};
  for(const [name,mirror] of [['guestMirrored',[null,null]],['noneMirrored',[0,0]],['allMirrored',[1,1]]]){
    const Pr=await pair({mirror});try{
      for(const x of Pr.all)await x.p.evaluate(()=>window.__sky.pinCam(600));
      for(const step of PLAN){await Promise.all(Pr.all.map(x=>x.p.waitForFunction(t=>window.__sky.game().tick>=t-75,step.t,{timeout:30000})));
        for(const x of Pr.all)await x.p.evaluate(t=>window.__sky.mpAt(t),step.t);
        for(const x of Pr.all)for(const [k,v] of step.a){if(k==='card')await tapCard(x.p,v);else if(k==='inc')await x.p.click('#bInc');else if(k==='shield'){await waitWish(x.p);await shieldAtPx(x.p,v)}}
        for(const x of Pr.all)await x.p.evaluate(()=>window.__sky.mpAt(null))}
      await Promise.all(Pr.all.map(x=>waitTick(x.p,END+30)));
      const [h,u]=await Promise.all(Pr.all.map(x=>st(x.p)));
      const log=t=>Object.keys(h.log).map(Number).filter(t=>t<=END).sort((a,b)=>a-b).map(t=>h.log[t]);
      runs[name]={log:log(),mirror:[h.mirror,u.mirror],desync:h.desync+u.desync,late:h.late+u.late,shields:h.shields,roster:h.roster,errs:[...Pr.H.errs,...Pr.U.errs]}}finally{await Pr.close()}}
  const R=Object.values(runs),ref=R[0].log;
  const identical=R.every(r=>same(r.log,ref)),clean=R.every(r=>r.desync===0&&r.late===0&&!r.errs.length),planned=R.every(r=>r.shields.length===2&&sum(r.roster[0])>=2&&sum(r.roster[1])>=2);
  return {ok:identical&&clean&&planned&&ref.length>=14,identical,clean,planned,hashes:ref.length,last:ref[ref.length-1],roster:R[0].roster,shields:R[0].shields,mirrors:Object.fromEntries(Object.entries(runs).map(([k,v])=>[k,v.mirror])),errors:R.flatMap(r=>r.errs).slice(0,3)}});

await test('narrow',async()=>{const out=[];let ok=true;
  for(const [label,o] of [['568x320',{vp:{width:568,height:320}}],['640x360',{vp:{width:640,height:360}}],['iPhone SE',{device:'iPhone SE landscape'}],['Pixel 5',{device:'Pixel 5 landscape'}]]){
    const Pr=await pair(o);try{const r={screen:label};
      for(const [who,x] of [['host',Pr.H],['guest',Pr.U]]){
        const m=await x.p.evaluate(()=>{const W=innerWidth,H=innerHeight,els=[...document.querySelectorAll('#units .card'),...['bInc','bBolt','bShield','bPause'].map(i=>document.getElementById(i))].filter(e=>e&&e.offsetParent!==null);
          const R=els.map(e=>{const b=e.getBoundingClientRect();return {id:e.id||'card',l:b.left,t:b.top,r:b.right,b:b.bottom,w:b.width,h:b.height}});
          const inside=R.every(b=>b.l>=0&&b.t>=0&&b.r<=W+0.5&&b.b<=H+0.5);let overlap=0;
          for(let i=0;i<R.length;i++)for(let j=i+1;j<R.length;j++){const a=R[i],b=R[j];if(Math.min(a.r,b.r)-Math.max(a.l,b.l)>1&&Math.min(a.b,b.b)-Math.max(a.t,b.t)>1)overlap++}
          return {n:R.length,inside,overlap,minW:Math.round(Math.min(...R.map(b=>b.w))),minH:Math.round(Math.min(...R.map(b=>b.h)))}});
        r[who]=m;ok=ok&&m.inside&&m.overlap===0&&m.minW>=28&&m.minH>=28}
      // battlefield edges: with the shield armed, the left-most and right-most canvas pixels map inside the world and
      // the right way round (mirrored: the left edge is the larger battlefield x)
      const edge=[];for(const x of [Pr.H,Pr.U]){edge.push(await x.p.evaluate(()=>{const g=window.__sky.game(),cv=document.getElementById('cv'),b=cv.getBoundingClientRect(),y=b.top+b.height*0.6;
        const tap=px=>{window.__sky.mpAt(null);g.armed='shield';const e=t=>cv.dispatchEvent(new PointerEvent(t,{clientX:px,clientY:y,bubbles:true}));e('pointerdown');e('pointerup')};
        // read the x each tap queued without running it: peek the queue, then drop the command again
        const xs=[];for(const px of [b.left+0.5,b.right-0.5]){const q=g.mp.pend,n=q.length;tap(px);xs.push(q.length>n?q[q.length-1].x:null);q.length=n}
        return {xs,mirror:window.__sky.mp().mirror}}))}
      const edgeOk=edge.every(e=>e.xs.every(v=>v!=null&&v>=30)&&(e.mirror?e.xs[0]>e.xs[1]:e.xs[0]<e.xs[1]));
      r.edges=edge;ok=ok&&edgeOk;out.push(r)}finally{await Pr.close()}}
  return {ok,screens:out}});

await test('full',async()=>{const Pr=await pair({rate:8,hf:'verdant',gf:'undead',vp:{width:640,height:360}});try{const {H,U}=Pr;
  // both players keep spending: a card every second, income now and then, shield or wish when charged
  let n=0;const t0=Date.now();
  while(Date.now()-t0<540000){const [h,u]=await Promise.all([st(H.p),st(U.p)]);if(h.over&&u.over)break;
    for(const x of [H,U]){const s=await st(x.p);if(s.over)continue;
      await tapCard(x.p,n%4).catch(()=>{});if(n%7===3)await x.p.click('#bInc').catch(()=>{});
      if(n%5===0&&await x.p.evaluate(()=>!document.getElementById('bBolt').disabled)){await x.p.click(n%10?'#bBolt':'#bShield').catch(()=>{});const b=await x.p.evaluate(()=>{const b=document.getElementById('cv').getBoundingClientRect();return [b.left+b.width*0.55,b.top+b.height*0.6]});await x.p.mouse.click(b[0],b[1]).catch(()=>{})}}
    n++;await sleep(500)}
  await sleep(1500);const [h,u]=await Promise.all([st(H.p),st(U.p)]);
  const win=h.res&&h.res.win,agree=h.over&&u.over&&same(h.res,u.res)&&h.hash===u.hash;
  const view=win<0?h.endT==='Draw'&&u.endT==='Draw':(h.endT===(win===0?'Victory!':'Defeat')&&u.endT===(win===1?'Victory!':'Defeat'));
  const clean=h.desync===0&&u.desync===0&&!H.errs.length&&!U.errs.length;
  const fin=rlog(Pr.match).find(l=>/FINAL/.test(l))||'',rec=/"status":"over"/.test(fin)&&fin.includes(`"win":[${win},${win}]`);
  return {ok:agree&&view&&clean&&rec&&h.endShown&&u.endShown,agree,view,clean,rec,final:fin.replace(/"ua":\[[^\]]*\]/,'"ua":[…]'),res:h.res,endT:[h.endT,u.endT],wave:h.wave,ticks:h.tick,checked:[h.checked,u.checked],taps:n,errors:[...H.errs,...U.errs].slice(0,3)}}finally{await Pr.close()}});

await test('desync',async()=>{const Pr=await pair({dtest:[0,30]});try{const {H,U}=Pr;   // the guest alone adds 1 gold at tick 30 (?mpdesync=30)
  await Promise.all([H,U].map(x=>x.p.waitForFunction(()=>window.__sky.mp().desync>0,null,{timeout:8000}).catch(()=>{})));
  const t1=await tick(H.p);await sleep(1500);const [h,u]=await Promise.all([st(H.p),st(U.p)]);
  const rl=rlog(Pr.match).filter(l=>/DESYNC/.test(l));
  const goesOn=h.desync>0&&u.desync>0&&!h.over&&!u.over&&h.tick>t1&&rl.length>=1&&/side 0: .+\| side 1: /.test(rl[0]);
  // then knock down the guest's base on both pages: each still reaches an end, which must not read as a clean result
  for(const x of [H,U])await x.p.evaluate(()=>{window.__sky.game().anchor[1]=0});
  await Promise.all([H,U].map(x=>x.p.waitForFunction(()=>window.__sky.game().over,null,{timeout:20000}).catch(()=>{})));await sleep(800);
  const [h2,u2]=await Promise.all([st(H.p),st(U.p)]);
  const fl=rlog(Pr.match).filter(l=>/FINAL/.test(l)),fin=fl[0]?JSON.parse(fl[0].replace(/^.*FINAL /,'')):{};
  const unsure=[h2,u2].every(x=>x.endShown&&x.endT==='Result unconfirmed');
  const rec=fl.length===1&&fin.status==='desynced'&&fin.desync&&fin.desync.tick===h.first&&fin.desync.mine&&fin.desync.theirs&&fin.players.every(Boolean)&&fin.ua.every(u=>/Chrome|Mozilla/.test(u||''));
  return {ok:goesOn&&unsure&&rec,first:[h.first,u.first],goesOn,relayLog:rl[0]&&rl[0].slice(0,160),endT:[h2.endT,u2.endT],final:fl[0]&&fl[0].replace(/"ua":\[[^\]]*\]/,'"ua":[…]')}}finally{await Pr.close()}});

// only one page reaches the end (its battle had drifted): the other runs out of frames and must not wait forever or
// show a result of its own
await test('oneEnd',async()=>{const Pr=await pair();try{const {H,U}=Pr;
  await H.p.evaluate(()=>{window.__sky.game().anchor[1]=0});
  await Promise.all([H,U].map(x=>x.p.waitForFunction(()=>window.__sky.game().over,null,{timeout:20000}).catch(()=>{})));await sleep(800);
  const [h,u]=await Promise.all([st(H.p),st(U.p)]);
  const fin=rlog(Pr.match).find(l=>/FINAL/.test(l))||'';
  return {ok:h.endT==='Result unconfirmed'&&u.ended==='unconfirmed'&&u.endT==='Result unconfirmed'&&/"status":"desynced"/.test(fin),endT:[h.endT,u.endT],ended:[h.ended,u.ended],first:[h.first,u.first],final:fin.replace(/"ua":\[[^\]]*\]/,'"ua":[…]')}}finally{await Pr.close()}});

await test('desyncEnd',async()=>{const Pr=await pair({desync:'end'});try{const {H,U}=Pr;
  await U.p.evaluate(()=>{window.__sky.game().gold[1]+=1});
  await Promise.all([H,U].map(x=>x.p.waitForFunction(()=>window.__sky.game().over,null,{timeout:8000}).catch(()=>{})));
  const [h,u]=await Promise.all([st(H.p),st(U.p)]);
  return {ok:h.ended==='desync'&&u.ended==='desync'&&h.endShown&&u.endShown,ended:[h.ended,u.ended],endT:[h.endT,u.endT],first:[h.first,u.first]}}finally{await Pr.close()}});

await test('stall',async()=>{const Pr=await pair();try{const {H,U}=Pr;
  await H.p.evaluate(()=>{window.__sky.game().paused=true});   // the host stops ticking (like a frozen page) but stays connected
  const t0=Date.now();await U.p.waitForFunction(()=>window.__sky.game().over,null,{timeout:40000});const waited=Math.round((Date.now()-t0)/1000);
  await H.p.waitForFunction(()=>window.__sky.game().over,null,{timeout:5000}).catch(()=>{});
  const [h,u]=await Promise.all([st(H.p),st(U.p)]);
  // the guest kept its socket open and kept rendering, yet the relay saw no progress from it either: it stopped sending
  // at the barrier, at most MP_DELAY ticks past the host's last frame (plus the one it sends before it checks)
  const rl=rlog(Pr.match),m=(rl.find(l=>/ended by the relay/.test(l))||'').match(/side 0 tick (\d+), side 1 tick (\d+)/)||[],last=[+m[1],+m[2]];
  const fin=rl.find(l=>/FINAL/.test(l))||'';
  const barrier=last[1]-last[0]>=0&&last[1]-last[0]<=8;
  return {ok:u.ended==='stall'&&h.ended==='stall'&&waited>=19&&waited<=23&&barrier&&/"status":"stall"/.test(fin),waited,last,endT:[h.endT,u.endT],relay:rl.filter(l=>/ended/.test(l))}}finally{await Pr.close()}});

for(const [name,ms] of [['drop5',5000],['drop25',25000]])await test(name,async()=>{const Pr=await pair();try{const {H,U}=Pr;
  const t0=await tick(H.p);await U.p.evaluate(ms=>window.__sky.mpDrop(ms),ms);
  await sleep(1500);const away=await H.p.evaluate(()=>document.getElementById('toast').textContent);
  await sleep(ms-1500+4000);
  const [h,u]=await Promise.all([st(H.p),st(U.p)]);const rl=rlog(Pr.match).filter(l=>/dropped|rejoin|ended|gone/.test(l));
  if(ms<20000)return {ok:!h.over&&!u.over&&h.tick>t0+60&&u.tick>t0+60&&h.desync===0&&u.desync===0&&u.open&&rl.some(l=>/rejoined/.test(l)),hostSaw:away,ticks:[h.tick-t0,u.tick-t0],checked:[h.checked,u.checked],relay:rl};
  return {ok:h.ended==='stall'&&u.ended==='stall'&&/stopped responding/.test(h.endT)&&/while you were away/.test(u.endT),hostSaw:away,endT:[h.endT,u.endT],relay:rl}}finally{await Pr.close()}});

await test('left',async()=>{const Pr=await pair();try{const {H,U}=Pr;
  H.p.once('dialog',d=>d.accept());await H.p.click('#bPause');
  const t0=Date.now();await U.p.waitForFunction(()=>window.__sky.game().over,null,{timeout:8000}).catch(()=>{});const [h,u]=await Promise.all([st(H.p),st(U.p)]);
  return {ok:h.ended==='quit'&&u.ended==='left'&&u.endShown&&Date.now()-t0<3000,ended:[h.ended,u.ended],endT:[h.endT,u.endT]}}finally{await Pr.close()}});

await test('close',async()=>{const Pr=await pair();try{const {H,U}=Pr;
  await H.p.close({runBeforeUnload:true});const t0=Date.now();
  await sleep(3000);const mid=await st(U.p);   // still waiting, not ended: a closed tab is not a leave
  await U.p.waitForFunction(()=>window.__sky.game().over,null,{timeout:30000}).catch(()=>{});const u=await st(U.p),after=Math.round((Date.now()-t0)/1000);
  const rl=rlog(Pr.match),fin=rl.find(l=>/FINAL/.test(l))||'';
  return {ok:!mid.over&&u.ended==='stall'&&after>=19&&after<=23&&rl.some(l=>/pagehide final/.test(l))&&rl.some(l=>/socket dropped/.test(l))&&!rl.some(l=>/left the match/.test(l))&&/"status":"stall"/.test(fin),
    overAt3s:mid.over,ended:u.ended,after,endT:u.endT,relay:rl.filter(l=>/pagehide|left|dropped|ended/.test(l))}}finally{await Pr.close().catch(()=>{})}});

// a page that freezes for 8 s (like a lock), then reloads and presses PLAY again: a reload is a dropped socket too, not a
// leave. It must not reset the grace clock (the match ends ~20 s after the last real frame, not 20 s after the reload),
// the reloaded page is told it can't resume, and the other page is told its opponent reloaded
await test('reload',async()=>{const Pr=await pair();try{const {H,U}=Pr;
  await H.p.evaluate(()=>{window.__sky.game().paused=true});const t0=Date.now();await sleep(8000);
  await H.p.reload();await H.p.waitForFunction(()=>window.__sky);await H.p.click('#start .fac button[data-f="djinn"]');await H.p.click('#bPlay');
  const told=await H.p.waitForFunction(()=>/resumed after a reload/.test(document.body.innerText),null,{timeout:8000}).then(()=>true,()=>false);
  const peerTold=await U.p.waitForFunction(()=>/opponent reloaded/.test(document.body.innerText),null,{timeout:5000}).then(()=>true,()=>false);
  const mid=await st(U.p);
  await U.p.waitForFunction(()=>window.__sky.game().over,null,{timeout:30000}).catch(()=>{});const u=await st(U.p),after=Math.round((Date.now()-t0)/1000);
  const rl=rlog(Pr.match),fins=rl.filter(l=>/FINAL/.test(l));
  return {ok:!mid.over&&told&&peerTold&&u.ended==='stall'&&after>=19&&after<=23&&fins.length===1&&/"status":"stall"/.test(fins[0])&&!rl.some(l=>/left the match/.test(l)),
    told,peerTold,ended:u.ended,secsFromFreeze:after,finals:fins.length,relay:rl.filter(l=>/reload|left|dropped|ended/.test(l))}}finally{await Pr.close().catch(()=>{})}});

await test('solo',async()=>{const dir=fs.mkdtempSync(path.join(os.tmpdir(),'sky-base-'));fs.mkdirSync(path.join(dir,'tools'));
  let base;try{base=execFileSync('git',['show','Solo_baseline_v0:index.html'],{cwd:ROOT,maxBuffer:1<<26})}catch(e){return {ok:false,error:'tag Solo_baseline_v0 not found (git fetch --tags)'}}
  fs.writeFileSync(path.join(dir,'index.html'),base);fs.copyFileSync(path.join(__dirname,'detcheck.js'),path.join(dir,'tools','detcheck.js'));
  const run=f=>execFileSync(process.execPath,[f,'8','--script'],{maxBuffer:1<<24,stdio:['ignore','pipe','ignore']}).toString().trim().split('\n').map(l=>JSON.parse(l).hash);
  const now=run(path.join(__dirname,'detcheck.js')),then=run(path.join(dir,'tools','detcheck.js'));fs.rmSync(dir,{recursive:true,force:true});
  return {ok:now.length===8&&same(now,then),now:now.join(' '),baseline:then.join(' ')}});
}finally{await B.close();try{CF?process.kill(-relay.pid):relay.kill()}catch(e){}web.close()}
const bad=results.filter(r=>!r.ok).map(r=>r.test);console.log(JSON.stringify({passed:results.length-bad.length,failed:bad}));process.exit(bad.length?1:0)})();
