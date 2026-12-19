// Reuse the game's existing stub page and load its real battle closure.
const fs=require('fs'),path=require('path');
const src=fs.readFileSync(path.join(__dirname,'../tools/detcheck.js'),'utf8');
const init=src.slice(src.indexOf('const html='),src.indexOf('(0,eval)(code);'));
const adapter=`
window.batch=m=>{
 if('start' in m){
  pickFac='djinn';pickEnemy='verdant';optMap='dunes';optGold=300;
  SIMOPT={seed:m.start,ai:false,forge:[{},{}]};
  newGame('easy',true);SIMOPT=null;G.hold=0;G.lock=1;G.aw=[2,2];G.privateRoom=true
 }else{
  for(const c of m.commands)applyInput(c);
  for(let i=0;i<6&&!G.over;i++){lockTick();updJuice(STEP)}
 }
 const s=m.seat,k=keysOf(s)[0],actions=[];
 if(!G.tick)actions.push({t:'inc'},{t:'buy',k},{t:'buy',k});
 else if(G.tick<=1080&&G.tick%180===0)actions.push({t:G.tick%540===0?'up':'buy',k});
 return {tick:m.next,hash:stateHash()+JSON.stringify([G.queue,G.aw,G.incLvl,G.relT,G.tcd]),actions,
 end:G.over?{winner:G.res.win,reason:G.res.why,tick:G.tick,seed:G.seed,base:G.anchor,gold:G.gold,kills:G.kills,units:G.roster,tiers:G.tier,income:G.incLvl,hash:stateHash()}:null}
};`;
eval(init+'(0,eval)(code.replace("function lockTick(){",adapter+"function lockTick(){"));');
require('readline').createInterface({input:process.stdin}).on('line',line=>console.log(JSON.stringify(globalThis.batch(JSON.parse(line)))));
