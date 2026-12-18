// node simrun.js <reps> <out.json> : every ordered faction pair x 3 maps x {normal,hard}, reps each, 4 pages in parallel
// env: FACS=a,b,... (factions), FOCUS=<faction> (only the pairs that include it), DIFFS=normal,hard
const {chromium}=require('playwright');const fs=require('fs');
const D2=(process.env.DIFFS||'normal,hard').split(',');const F=(process.env.FACS||'djinn,verdant,mutant,knight,goblin,undead,auto,dragon,demon,frost,void,kitsune,abyss,para,dwarf,valk').split(','),M=['dunes','bridge','volcano'],D=['normal','hard'];
const reps=+process.argv[2]||1,outF=process.argv[3]||'simres.json';
const jobs=[];for(let r=0;r<reps;r++)for(const a of F)for(const b of F)if(a!==b&&(!process.env.FOCUS||a===process.env.FOCUS||b===process.env.FOCUS))for(const m of M)for(const d of D2)jobs.push([a,b,m,d]);
// served over local http: faction art is in separate files, and file:// would taint the canvases that read them
const http=require('http'),path=require('path'),ROOT=path.resolve(__dirname,'..');
const srv=http.createServer((q,r)=>{const f=path.join(ROOT,decodeURIComponent(q.url.split('?')[0]));
  if(!f.startsWith(ROOT))return r.writeHead(403).end();fs.readFile(f,(e,b)=>{if(e)return r.writeHead(404).end();
  r.writeHead(200,{'Content-Type':{'.html':'text/html','.webp':'image/webp','.js':'text/javascript','.mp3':'audio/mpeg'}[path.extname(f)]||'application/octet-stream'}).end(b)})});
(async()=>{await new Promise(ok=>srv.listen(0,'127.0.0.1',ok));const URL='http://127.0.0.1:'+srv.address().port+'/index.html';const t0=Date.now();const res=[];let next=0;
 const worker=async()=>{const br=await chromium.launch();const p=await br.newPage();await p.goto(URL);await p.waitForTimeout(1200);
   while(true){const i=next;next+=6;if(i>=jobs.length)break;const batch=jobs.slice(i,i+6);
     const r=await p.evaluate(B=>B.map(([a,b,m,d])=>{const x=window.__sky.sim(a,d,true,b,m);return {a,b,m,d,win:x.win,why:x.why,t:x.t,an:x.a.map(v=>Math.round(v)),w:x.w}}),batch);res.push(...r);
     fs.writeFileSync(outF,JSON.stringify(res));if(res.length%60<6)process.stderr.write(res.length+'/'+jobs.length+' '+((Date.now()-t0)/1000|0)+'s\n')}
   await br.close()};
 await Promise.all(Array.from({length:+process.env.WORKERS||4},worker));fs.writeFileSync(outF,JSON.stringify(res));console.log('done',res.length,((Date.now()-t0)/1000|0)+'s');srv.close()})();
