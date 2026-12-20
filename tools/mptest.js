// node tools/mptest.js [seconds]      (needs Playwright with Chromium: npm install --no-save playwright@1)
// Two-browser check of the online-match prototype: starts tools/mp-relay.js and a static server for this folder, opens a
// host page and a guest page on the same match id, has the host tap unit cards, an upgrade and income, then checks that
// (1) the guest's battle received and ran the host's taps, (2) both pages compared stateHash every tick with no desync,
// and (3) a deliberate change to one page's gold is caught as a desync. Prints one JSON line; exits 1 on a failure.
const {spawn}=require('child_process'),http=require('http'),fs=require('fs'),path=require('path');
const {chromium}=require('playwright');
const ROOT=path.join(__dirname,'..'),SECS=+process.argv[2]||40,RP=8790,HP=8794;
const TYPES={'.html':'text/html','.js':'text/javascript','.webp':'image/webp','.png':'image/png','.mp3':'audio/mpeg','.json':'application/json','.webmanifest':'application/manifest+json'};
const web=http.createServer((q,r)=>{const f=path.join(ROOT,decodeURIComponent(q.url.split('?')[0]).replace(/^\/$/,'/index.html'));
  if(!f.startsWith(ROOT)||!fs.existsSync(f)||fs.statSync(f).isDirectory()){r.writeHead(404);r.end();return}
  r.writeHead(200,{'content-type':TYPES[path.extname(f)]||'application/octet-stream'});fs.createReadStream(f).pipe(r)}).listen(HP,'127.0.0.1');
const relay=spawn(process.execPath,[path.join(__dirname,'mp-relay.js'),String(RP)],{env:{...process.env,MP_QUIET:'1'},stdio:'inherit'});
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
(async()=>{let ok=false,out={};
  const b=await chromium.launch();
  try{await sleep(400);
    const match='t'+Date.now().toString(36),url=`http://127.0.0.1:${HP}/?mp=${match}&relay=ws://127.0.0.1:${RP}`;
    const open=async fac=>{const ctx=await b.newContext({viewport:{width:1280,height:720}});const p=await ctx.newPage();const errs=[];
      p.on('pageerror',e=>errs.push(String(e)));p.on('console',m=>{if(m.type()==='warning'&&/\[mp\]/.test(m.text()))errs.push(m.text())});
      await p.goto(url);await p.waitForFunction(()=>window.__sky);await p.click(`#start .fac button[data-f="${fac}"]`);return {p,errs}};
    const H=await open('djinn'),Gu=await open('knight');
    await H.p.click('#bPlay');await sleep(300);await Gu.p.click('#bPlay');
    for(const x of [H,Gu])await x.p.waitForFunction(()=>window.__sky.game()&&window.__sky.game().mp&&window.__sky.game().tick>10,null,{timeout:30000});
    const st=p=>p.evaluate(()=>{const g=window.__sky.game(),m=window.__sky.mp();return {...m,fac:g.fac,seed:g.seed,roster:g.roster,tier:g.tier,inc:g.incLvl,gold:g.gold,over:g.over}});
    // the host plays: a few unit cards, an upgrade of the first card, one income level
    const cards=await H.p.$$('#units .card');
    const t0=Date.now();let taps=0;
    while(Date.now()-t0<SECS*1000){const g=await st(H.p);
      if(g.over)break;
      const c=cards[taps%Math.min(3,cards.length)];await c.dispatchEvent('pointerdown');await c.dispatchEvent('pointerup');taps++;
      if(taps===6)await H.p.click('#bInc');
      if(taps===8){await cards[0].dispatchEvent('pointerdown');await sleep(500);await cards[0].dispatchEvent('pointerup');await sleep(100);
        await H.p.click('#shUp').catch(()=>{});await H.p.click('#shX').catch(()=>{})}
      await sleep(1500)}
    await sleep(800);
    const [h,g]=await Promise.all([st(H.p),st(Gu.p)]);
    // both battles must hold the host's army; then break one page on purpose and expect the desync to be caught
    const same=JSON.stringify([h.roster,h.tier,h.inc,h.fac,h.seed])===JSON.stringify([g.roster,g.tier,g.inc,g.fac,g.seed]);
    const bought=Object.values(h.roster[0]).reduce((a,b)=>a+b,0);
    const clean=h.desync===0&&g.desync===0&&H.errs.length===0&&Gu.errs.length===0;
    await Gu.p.evaluate(()=>{window.__sky.game().gold[1]+=1});
    await Gu.p.waitForFunction(()=>window.__sky.mp().desync>0,null,{timeout:5000}).catch(()=>{});
    const caught=(await st(Gu.p)).desync>0;
    out={match,secs:Math.round((Date.now()-t0)/1000),taps,bought,host:{side:h.side,tick:h.tick,checked:h.checked,desync:h.desync},guest:{side:g.side,tick:g.tick,checked:g.checked,desync:g.desync},
      fac:h.fac,sameArmy:same,inc:h.inc,tier:h.tier[0],clean,desyncCaught:caught,errors:[...H.errs,...Gu.errs].filter(e=>!/\[mp\] desync/.test(e)||!caught).slice(0,5)};
    ok=same&&bought>0&&clean&&caught&&h.checked>100&&g.checked>100&&h.side===0&&g.side===1;
  }catch(e){out.error=String(e&&e.stack||e)}
  finally{await b.close();relay.kill();web.close()}
  out.ok=ok;console.log(JSON.stringify(out));process.exit(ok?0:1)})();
