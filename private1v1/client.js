// Injected inside the battle closure by the dedicated test server only.
setTimeout(()=>{
 const panel=document.createElement('div');
 panel.style.cssText='position:fixed;z-index:99999;bottom:0;left:0;right:0;background:#14212f;color:white;padding:6px;font:15px sans-serif;overflow:auto;white-space:nowrap';
 document.body.append(panel);
 panel.innerHTML='<button>Create private match</button> <input maxlength="8" placeholder="Room code"><button>Join</button> <span></span>';
 const buttons=panel.querySelectorAll('button');
 buttons[0].onclick=()=>connect('');
 buttons[1].onclick=()=>{const code=panel.querySelector('input').value.trim().toUpperCase();if(code)connect(code)};
 function connect(join){
  for(const b of buttons)b.disabled=true;const ws=new WebSocket('ws://'+location.host+'/room');
  let side,closed=false,tick=0,actions=[],info,due=0;
  function stop(msg){closed=true;ws.close();panel.textContent=msg+' • Reload to play again'}
  ws.onopen=()=>ws.send(JSON.stringify({join}));
  ws.onclose=()=>{if(!closed)stop('Connection ended')};
  function send(){
   if(closed)return;
   if(G.hold){setTimeout(send,50);return}
   ws.send(JSON.stringify({tick,hash:stateHash()+JSON.stringify([G.queue,G.aw,G.incLvl,G.relT,G.tcd]),actions:actions.splice(0),end:G.over?{winner:G.res.win,reason:G.res.why}:null}));
  }
  ws.onmessage=({data})=>{
   const m=JSON.parse(data);
   if(m.error)return stop(m.error);
   if(m.result)return stop('Confirmed result • '+JSON.stringify(m.result));
   if('side' in m){side=m.side;panel.textContent='Room '+m.code+' • Waiting for both players';return}
   if('start' in m){
    pickFac='djinn';pickEnemy='verdant';optMap='dunes';optGold=300;
    SIMOPT={seed:m.start,ai:false,forge:[{},{}]};
    try{newGame('easy',true)}finally{SIMOPT=null}
    G.lock=1;G.privateRoom=true;G.paused=false;G.aw=[2,2];
    panel.replaceChildren();info=document.createElement('span');panel.append(info);
    const add=(label,c)=>{const b=document.createElement('button');b.textContent=label;b.style.padding='9px';b.onclick=()=>{if(actions.length<6)actions.push(c)};panel.append(b)};
    add('Income',{t:'inc'});
    for(const k of keysOf(side)){add(k+' '+TYPES[k].cost,{t:'buy',k});add('↑ '+k,{t:'up',k})}
    document.getElementById('bar').style.display='none';
    document.getElementById('end').style.display='none';
    document.getElementById('bPause').style.display='none';
    send();return
   }
   if(m.tick!==tick)return stop('Unexpected tick');
   for(const c of m.commands){
    if(c.t==='inc'||(['buy','up'].includes(c.t)&&keysOf(c.side).includes(c.k)))applyInput(c)
   }
   // Advance only agreed batches. Local render timing cannot advance the match.
   due=Math.max(performance.now(),due);
   let steps=0;
   function advance(){
    if(closed)return;
    if(!G.over){lockTick();updJuice(STEP)}
    due+=1000/30;
    if(++steps<6&&!G.over)return setTimeout(advance,Math.max(0,due-performance.now()));
    tick+=6;
    info.textContent=(side?'Right':'Left')+' • '+G.fac[side]+' • '+G.gold[side]+' gold • wave '+G.wave+'  ';
    send()
   }
   setTimeout(advance,Math.max(0,due-performance.now()))
  }
 }
},0);
