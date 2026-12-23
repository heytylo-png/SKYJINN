// The match rules of the SKYJINN relay, shared by the local relay (tools/mp-relay.js, Node) and the hosted one
// (relay/src/worker.js, a Cloudflare Worker with one Durable Object per match). Neither transport decides anything
// about a match: they only move JSON messages and call in here.
//
// createRelay(io) -> {message(c, m), gone(c), check(), rooms}
//   c        one connection; any object. The relay stores room, side, player and left on it.
//   message  a parsed JSON message from c.  gone: c's socket closed.  check: run the grace timer (call every ~500 ms).
//   io       {send(c, obj), drop(c) (close c's socket; the transport then calls gone), log(line), now() (ms),
//             seed() (a random uint32), grace (seconds, default 20), later(ms, fn)}
// The message protocol is described at the top of tools/mp-relay.js.
export const V=2;
export function createRelay(io){
const rooms=new Map();   // match id -> room
// ---- rooms ----
// A room holds two seats. A seat survives its socket: when a socket drops without an explicit 'leave' (a locked phone,
// a network blip), the seat is held, the other player is told 'peer away', and the player can come back with 'rejoin'
// (same match and player id). Frames are buffered per side so a returning player gets what it missed and can resend
// what it sent into the dead socket. The one clock that ends a frozen match is here, not in a browser: if neither side
// sends a frame for GRACE seconds, both seats get 'end' (stall) and the room closes. Browsers can suspend a background
// tab's timers, so no client decides that.
const GRACE=io.grace||20,KEEP=3600;   // seconds of no progress before a match ends; frames kept per side (2 min)
function startRoom(r){r.started=true;r.t0=io.now();r.prog=io.now();
  const st={type:'start',match:r.id,seed:io.seed()>>>0,fac:[r.seat[0].fac,r.seat[1].fac],map:'dunes',ua:[r.seat[0].ua,r.seat[1].ua]};
  for(const s of r.seat)io.send(s.c,st);io.log(`match ${r.id}: start, seed ${st.seed}, ${st.fac.join(' vs ')} | side 0: ${r.seat[0].ua} | side 1: ${r.seat[1].ua}`)}
function endRoom(r,why,side){if(r.ended)return;r.ended={why,side};
  io.log(`match ${r.id}: ended by the relay (${why}${side!=null?', side '+side:''}) after ${Math.round((io.now()-r.t0)/1000)} s; last frames: side 0 tick ${r.last[0]}, side 1 tick ${r.last[1]}`);
  for(const s of r.seat)if(s&&s.c)io.send(s.c,{type:'end',why,side});final(r);closeLater(r)}
// one record per match, written once, when the outcome is known (or when the room is dropped, whichever is first).
// status: over (both devices saw the same end, no mismatch), desynced (any hash mismatch, devices that disagree on the
// winner, or a device that never saw the end), stall (the grace timer ended it), left (a player quit or closed the page)
function final(r){if(r.final||!r.started)return;r.final=true;const e=r.ended||{why:'dropped'},b=r.bye;
  const split=e.why==='over'&&(b.some(x=>x&&x.win==null)||!!(b[0]&&b[1])&&b[0].win!==b[1].win);   // a missing report alone (closed too soon) is not a split
  const bad=!!r.dsync||b.some(x=>x&&x.desync>0);
  const status=e.why==='over'?(bad||split?'desynced':'over'):e.why==='desync'?'desynced':e.why;
  const rec={status,ended:e.why,side:e.side!=null?e.side:null,win:b.map(x=>x?x.win:'none'),endTick:b.map(x=>x?x.tick:null),last:r.last,
    desync:r.dsync||null,players:r.seat.map(s=>s&&s.player),ua:r.seat.map(s=>s&&s.ua),secs:Math.round((io.now()-r.t0)/1000)};
  io.log(`match ${r.id}: FINAL ${JSON.stringify(rec)}`)}
function closeLater(r){if(r.closing)return;r.closing=io.later(()=>{final(r);rooms.delete(r.id)},60000)}
function onMsg(c,m){
  if(m.type==='join'||m.type==='rejoin'){
    if(c.room)return;
    if(m.v!==V){io.send(c,{type:'error',msg:'this game version does not match the server; reload the page'});return}
    const id=String(m.match||'').slice(0,32),pl=String(m.player||'').slice(0,16);if(!id||!pl){io.send(c,{type:'error',msg:'no match or player id'});return}
    let r=rooms.get(id);
    if(m.type==='rejoin'){
      const side=r?r.seat.findIndex(s=>s&&s.player===pl):-1;
      if(side<0){io.send(c,{type:'end',why:'gone'});io.log(`match ${id}: ${pl} tried to rejoin a match that is gone`);return}
      if(r.ended&&r.ended.why!=='over'){io.send(c,{type:'end',...r.ended});return}   // after a normal end it may still need frames to finish
      const S=r.seat[side];if(S.c&&S.c!==c){S.c.room=null;io.drop(S.c)}   // an old socket that never noticed it was dead
      S.c=c;c.room=r;c.side=side;c.player=pl;const away=S.away?Math.round((io.now()-S.away)/100)/10:0;S.away=0;
      const have=m.have|0,miss=r.buf[1-side].filter(f=>f.tick>have);
      io.send(c,{type:'resumed',side,mine:r.last[side]});for(const f of miss)io.send(c,f);
      const o=r.seat[1-side];if(o&&o.c)io.send(o.c,{type:'peer',state:'back'});
      io.log(`match ${id}: side ${side} rejoined after ${away} s away; relay has its frames to tick ${r.last[side]}, sent it ${miss.length} missed frames`);return}
    if(!r){r={id,seat:[null,null],started:false,ended:null,buf:[[],[]],last:[-1,-1],t0:0,prog:0,bye:[null,null],dsync:null};rooms.set(id,r)}
    if(r.started&&r.seat.some(s=>s&&s.player===pl)){   // the same player from a fresh page (a reload): its battle state is gone
      io.send(c,{type:'error',msg:'This match can\'t be resumed after a reload. Your seat is held; the match ends for both in about 20 s.'});
      // the grace clock is not touched: r.prog stays at the last real frame, so a reload never buys another 20 s
      const rs=r.seat.findIndex(s=>s&&s.player===pl),o=r.seat[1-rs],left=Math.max(0,Math.round(GRACE-(io.now()-r.prog)/1000));
      if(o&&o.c&&!r.ended)io.send(o.c,{type:'peer',state:'reloaded',left});
      io.log(`match ${id}: side ${rs} (${pl}) came back from a fresh page (reload); it can't resume, its seat stays held; ${left} s left on the grace timer`);return}
    const side=r.started?-1:r.seat[0]?(r.seat[1]?-1:1):0;if(side<0){io.send(c,{type:'full'});return}
    c.room=r;c.side=side;c.player=pl;r.seat[side]={c,player:pl,fac:String(m.fac||'djinn').slice(0,16),ua:String(m.ua||'?').slice(0,160),away:0};
    io.send(c,{type:'joined',side});io.log(`match ${id}: ${pl} joined as side ${side} (${r.seat[side].fac})`);
    if(r.seat[0]&&r.seat[1])startRoom(r);
    return}
  const r=c.room;if(!r||!r.started||m.player!==c.player)return;
  // Only a frame for a new tick counts as progress for the grace timer. A browser sends exactly one frame per simulated
  // tick (mpReady), and only once the other player's frame for the tick it is about to run is there, so a page that is
  // waiting at the barrier sends nothing; resends after a rejoin are dropped here; joins, events and desync reports do not
  // touch r.prog. A quiet battle (nobody buying) still advances ticks, which is real progress: it is not a heartbeat.
  if(m.type==='frame'){if(m.match!==r.id||r.ended)return;if((m.tick|0)<=r.last[c.side])return;   // already have it (a resend after a rejoin)
    m.side=c.side;r.last[c.side]=m.tick|0;r.prog=io.now();const b=r.buf[c.side];b.push(m);if(b.length>KEEP)b.splice(0,b.length-KEEP);
    const o=r.seat[1-c.side];if(o&&o.c)io.send(o.c,m);
    if(m.cmds&&m.cmds.length)io.log(`match ${r.id}: side ${c.side} tick ${m.tick} ${JSON.stringify(m.cmds)}`);return}
  if(m.type==='bye'){const why=m.why==='desync'?'desync':'over',win=m.win==null?null:Math.max(-1,Math.min(1,m.win|0));
    const rep={win,tick:m.tick|0,desync:m.desync|0,first:m.first==null?-1:m.first|0};if(!r.bye[c.side])r.bye[c.side]=rep;
    const o=r.seat[1-c.side];if(o&&o.c)io.send(o.c,{type:'bye',why,win,tick:rep.tick});   // the match ended on that device
    io.log(`match ${r.id}: side ${c.side} says ${why} at tick ${rep.tick}: it saw ${win==null?'no end':win<0?'a draw':'side '+win+' win'}${rep.desync?`, ${rep.desync} hash mismatches from tick ${rep.first}`:''}`);
    if(!r.ended){r.ended={why};closeLater(r)}
    if(r.bye[0]&&r.bye[1]||why==='desync')final(r);return}
  if(m.type==='leave'&&m.why!=='quit'){io.log(`match ${r.id}: side ${c.side} sent leave (${String(m.why).slice(0,12)}), treated as a hint only`);return}
  if(m.type==='leave'){c.left=true;io.log(`match ${r.id}: side ${c.side} left the match (${m.why||'quit'})`);
    const o=r.seat[1-c.side];if(o&&o.c&&!r.ended)io.send(o.c,{type:'left'});if(!r.ended)r.ended={why:'left',side:c.side};final(r);closeLater(r);return}
  if(m.type==='desync'){if(!r.dsync)r.dsync={tick:m.tick|0,side:c.side,mine:String(m.mine).slice(0,16),theirs:String(m.theirs).slice(0,16)};io.log(`match ${r.id}: DESYNC reported by side ${c.side} at tick ${m.tick}: its hash ${m.mine}, the other side's ${m.theirs} | side 0: ${r.seat[0].ua} | side 1: ${r.seat[1].ua}`);return}
  if(m.type==='event'){io.log(`match ${r.id}: side ${c.side} ${String(m.e).slice(0,20)} at tick ${m.tick|0}${m.at?` (device clock ${m.at})`:''}`);return}
}
function gone(c){c.open=false;const r=c.room;if(!r)return;c.room=null;const S=r.seat[c.side];if(!S||S.c!==c)return;S.c=null;
  if(!r.started){r.seat[c.side]=null;io.log(`match ${r.id}: side ${c.side} left the lobby`);if(!r.seat[0]&&!r.seat[1])rooms.delete(r.id);return}
  if(c.left||r.ended){io.log(`match ${r.id}: side ${c.side} socket closed`);return}
  S.away=io.now();const o=r.seat[1-c.side];if(o&&o.c)io.send(o.c,{type:'peer',state:'away'});
  io.log(`match ${r.id}: side ${c.side} socket dropped at tick ${r.last[c.side]}; holding its seat`)}
// the grace timer: no frame from either side for GRACE s ends the match; the side that fell behind is the one that stopped
function check(){const now=io.now();for(const r of rooms.values()){if(!r.started||r.ended)continue;
  if(now-r.prog>=GRACE*1000){const side=r.seat.findIndex(s=>!s.c)>=0?r.seat.findIndex(s=>!s.c):r.last[0]<r.last[1]?0:1;endRoom(r,'stall',side)}}}

return {message:onMsg,gone,check,rooms}}
