// node simrun.js <reps> <out.json> : every ordered faction pair x 3 maps x {normal,hard}, reps each, 4 pages in parallel
// env: FACS=a,b,... (factions), FOCUS=<faction> (only the pairs that include it), DIFFS=normal,hard
// MAPS=dunes,frozen,... (default dunes,bridge,volcano), MODS=0 turns the map modifiers off ({mods:false}). Every match gets a
// seed from its job, so a MODS=0 run and a MODS=1 run play the same seeds and can be compared pair by pair.
// node simrun.js --det [seeds] : the determinism check in real browsers. Plays the same seeded matches in Chromium and WebKit
// (Safari's engine), twice each, and fails unless every final stateHash matches. Needs: npm i playwright && npx playwright install chromium webkit
const fs=require('fs'),http=require('http'),path=require('path'),ROOT=path.resolve(__dirname,'..');
// served over local http: faction art is in separate files, and file:// would taint the canvases that read them
function serve(){const srv=http.createServer((q,r)=>{const f=path.join(ROOT,decodeURIComponent(q.url.split('?')[0]));
  if(!f.startsWith(ROOT))return r.writeHead(403).end();fs.readFile(f,(e,b)=>{if(e)return r.writeHead(404).end();
  r.writeHead(200,{'Content-Type':{'.html':'text/html','.webp':'image/webp','.js':'text/javascript','.mp3':'audio/mpeg'}[path.extname(f)]||'application/octet-stream'}).end(b)})});
  return new Promise(ok=>srv.listen(0,'127.0.0.1',()=>ok(srv)))}
// the same matches as tools/detcheck.js: plain AI matches, AI matches with scripted wishes and Forge on both sides, and the
// on-screen code path (lockstep timing, drawing every tick) for the first 50 s of the first two seeds (drawing whole matches is slow)
function detJobs(n){const F=['djinn','verdant','mutant','knight','goblin','undead','auto','dragon','demon','frost','void','kitsune','abyss','para','dwarf','valk'],M=['dunes','bridge','volcano','frozen','tech','forest'],J=[];
  for(let i=0;i<n;i++){const seed=(1000+i*7919)>>>0,f=F[i%F.length],e0=F[(i*5+3)%F.length],e=e0===f?F[(i+1)%F.length]:e0,m=M[i%M.length];
    J.push({name:'ai',f,e,m,o:{seed}});
    const inputs=[];for(let t=240;t<9000;t+=420){const s=(t/420|0)%2;inputs.push({tick:t,side:s,t:'inc'},{tick:t+30,side:s,t:t%840<420?'wish':'shield',x:600+((t*37)%900)})}
    J.push({name:'script',f,e,m,o:{seed,forge:[{hp:10,dmg:10,gold:10},{hp:4,dmg:7,gold:2}],inputs}});
    if(i<2)J.push({name:'live+draw',f,e,m,o:{seed,live:true,draw:true,maxTicks:1500}})}
  return J}
async function detMain(){const pw=require('playwright'),n=+process.argv[3]||8,jobs=detJobs(n),srv=await serve(),URL='http://127.0.0.1:'+srv.address().port+'/index.html';
  const runs={},t0=Date.now();
  // the browsers run side by side; each plays every match twice, on two screen shapes
  await Promise.all(['chromium','webkit'].map(async bn=>{const br=await pw[bn].launch();
    for(const rep of [1,2]){const p=await br.newPage({viewport:rep===1?{width:1280,height:720}:{width:1024,height:768}});
      await p.goto(URL);await p.waitForTimeout(1500);
      const out=[];for(const j of jobs){const r=await p.evaluate(j=>{const x=window.__sky.sim(j.f,'hard',true,j.e,j.m,j.o);return {win:x.win,why:x.why,ticks:x.ticks,hash:x.hash,ms:x.ms}},j);out.push(r);
        console.error(bn+' #'+rep+' '+out.length+'/'+jobs.length+' '+j.name+' seed '+j.o.seed+' '+r.hash+' '+r.ms+' ms · '+((Date.now()-t0)/1000|0)+' s')}
      runs[bn+' #'+rep]=out;await p.close()}
    await br.close()}));
  srv.close();
  const keys=Object.keys(runs).sort(),base=runs[keys[0]];let bad=0;
  jobs.forEach((j,i)=>{const hs=keys.map(k=>runs[k][i].hash),same=hs.every(h=>h===hs[0]);if(!same)bad++;
    console.log((same?'same ':'DIFF ')+j.name.padEnd(10)+' seed '+String(j.o.seed).padEnd(6)+j.f+' vs '+j.e+' on '+j.m+': '+keys.map((k,q)=>k+' '+hs[q]).join(' · ')+' · '+base[i].ticks+' ticks')});
  for(const k of keys){const ms=runs[k].filter((r,i)=>jobs[i].name==='ai').map(r=>r.ms),tk=runs[k].filter((r,i)=>jobs[i].name==='ai').map(r=>r.ticks);
    console.log(k+': full headless replay '+Math.round(ms.reduce((a,b)=>a+b,0)/ms.length)+' ms on average for '+Math.round(tk.reduce((a,b)=>a+b,0)/tk.length)+' ticks (slowest '+Math.max(...ms)+' ms)')}
  console.log(bad?bad+' of '+jobs.length+' matches differ':'all '+jobs.length+' matches identical in '+keys.join(', '));
  process.exit(bad?1:0)}
if(process.argv[2]==='--det')detMain().catch(e=>{console.error(e);process.exit(1)});
else balanceMain();
function balanceMain(){
const {chromium}=require('playwright');
const D2=(process.env.DIFFS||'normal,hard').split(',');const F=(process.env.FACS||'djinn,verdant,mutant,knight,goblin,undead,auto,dragon,demon,frost,void,kitsune,abyss,para,dwarf,valk').split(','),M=(process.env.MAPS||'dunes,bridge,volcano').split(','),D=['normal','hard'],MODS=process.env.MODS!=='0';
const reps=+process.argv[2]||1,outF=process.argv[3]||'simres.json';
const jobs=[];for(let r=0;r<reps;r++)for(const a of F)for(const b of F)if(a!==b&&(!process.env.FOCUS||a===process.env.FOCUS||b===process.env.FOCUS))for(const m of M)for(const d of D2)jobs.push([a,b,m,d,(jobs.length*2654435761+r*97)>>>0,MODS]);
(async()=>{const srv=await serve();const URL='http://127.0.0.1:'+srv.address().port+'/index.html';const t0=Date.now();const res=[];let next=0;
 const worker=async()=>{const br=await chromium.launch();const p=await br.newPage();await p.goto(URL);await p.waitForTimeout(1200);
   while(true){const i=next;next+=6;if(i>=jobs.length)break;const batch=jobs.slice(i,i+6);
     const r=await p.evaluate(B=>B.map(([a,b,m,d,seed,mods])=>{const x=window.__sky.sim(a,d,true,b,m,{seed,mods});return {a,b,m,d,win:x.win,why:x.why,t:x.t,an:x.a.map(v=>Math.round(v)),w:x.w}}),batch);res.push(...r);
     fs.writeFileSync(outF,JSON.stringify(res));if(res.length%60<6)process.stderr.write(res.length+'/'+jobs.length+' '+((Date.now()-t0)/1000|0)+'s\n')}
   await br.close()};
 await Promise.all(Array.from({length:+process.env.WORKERS||4},worker));fs.writeFileSync(outF,JSON.stringify(res));console.log('done',res.length,((Date.now()-t0)/1000|0)+'s');srv.close()})();
}
