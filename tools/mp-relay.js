// node tools/mp-relay.js [port]        (default 8790; no npm packages needed)
// Local match relay for the online-match prototype. Each match id is a room for two players: the first to join is
// side 0, the second side 1. When both are in, the relay picks a seed and sends both the same 'start'; after that it
// only forwards each player's per-tick frames to the other player, untouched except for the sender's side. It never
// runs the battle: both browsers simulate it in lockstep and compare stateHash themselves (see index.html, mpReady).
// One room here is meant to become one Cloudflare Durable Object in the hosted version (docs/multiplayer-design.md).
//
// Messages (JSON text frames):
//   client -> relay  {type:'join', v, match, player, fac, ua}   or, after a dropped socket, {type:'rejoin', v, match, player, have}
//   relay -> client  {type:'joined', side} | {type:'full'} | {type:'error', msg}
//   relay -> both    {type:'start', match, seed, fac:[f0,f1], map, ua:[ua0,ua1]}
//   client -> relay -> other client   {type:'frame', match, player, side, tick, seq, cmds:[{t,k?,x?,seq}], hash:{tick,h}}
//   relay -> rejoiner {type:'resumed', side, mine}  (mine: the last tick the relay has from it), then the frames it missed
//   relay -> other   {type:'peer', state:'away'|'back'|'reloaded', left?}   (the other player's socket dropped / came back /
//                     came back from a reloaded page and can't resume; left = seconds until the grace timer ends it)
//   client -> relay  {type:'leave', why:'quit'}   (the Leave button: the other gets {type:'left'} at once. Nothing else is a
//                     leave: a closed tab, reload, lock or crash is a dropped socket, and the seat is held)
//   client -> relay -> other client   {type:'bye', why:'over'|'desync', win, tick, desync, first}   (the match ended on the
//                     sender's device: win is the side it saw win, -1 a draw, null if it never saw an end; desync/first:
//                     how many hash mismatches it found and the first one's tick)
//   relay -> both    {type:'end', why:'stall'|'gone', side}   (no frame from either side for MP_GRACE s; side = the one that stopped)
//   client -> relay  {type:'desync', tick, mine, theirs} | {type:'event', e, tick}   (logged here, for device tests)
// Every match that started ends with one log line 'FINAL {...}': status over|desynced|stall|left, what each device
// reported, both sides' last ticks, the first desync report, player ids, browsers and the duration (see final()).
// Env: MP_GRACE (seconds, default 20), MP_LOG (append log lines to a file), MP_SEED (tests: fixed seed), MP_QUIET.
const http=require('http'),crypto=require('crypto'),fs=require('fs');
const PORT=+process.argv[2]||8790,V=2,MAX=64*1024,QUIET=!!process.env.MP_QUIET,SEED=process.env.MP_SEED;   // MP_SEED: tests only, every match gets this seed
const rooms=new Map();   // match id -> {p:[conn|null, conn|null], started}
const LOGF=process.env.MP_LOG;   // also append every log line to this file (for device tests)
const log=(...a)=>{const l=new Date().toISOString().slice(11,23)+' '+a.join(' ');if(!QUIET)console.log(l);if(LOGF)try{fs.appendFileSync(LOGF,l+'\n')}catch(e){}};

// ---- the WebSocket protocol, just enough of RFC 6455 for small JSON text messages ----
function accept(req,sock){
  const key=req.headers['sec-websocket-key'];
  if(!key||(req.headers.upgrade||'').toLowerCase()!=='websocket'){sock.end('HTTP/1.1 400 Bad Request\r\n\r\n');return}
  const acc=crypto.createHash('sha1').update(key+'258EAFA5-E914-47DA-95CA-C5AB0DC85B11').digest('base64');
  sock.write(`HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Accept: ${acc}\r\n\r\n`);
  sock.setNoDelay(true);
  const c={sock,buf:Buffer.alloc(0),frag:[],room:null,side:-1,player:'',open:true};
  sock.on('data',d=>{c.buf=Buffer.concat([c.buf,d]);try{parse(c)}catch(e){drop(c)}});
  sock.on('close',()=>gone(c));sock.on('error',()=>gone(c));
}
function parse(c){
  for(;;){const b=c.buf;if(b.length<2)return;
    const fin=b[0]&0x80,op=b[0]&0x0f,masked=b[1]&0x80;let len=b[1]&0x7f,o=2;
    if(len===126){if(b.length<4)return;len=b.readUInt16BE(2);o=4}else if(len===127){if(b.length<10)return;len=Number(b.readBigUInt64BE(2));o=10}
    if(len>MAX||!masked){drop(c);return}   // clients must mask; nothing here needs big messages
    if(b.length<o+4+len)return;
    const mask=b.subarray(o,o+4),data=Buffer.from(b.subarray(o+4,o+4+len));for(let i=0;i<len;i++)data[i]^=mask[i&3];
    c.buf=b.subarray(o+4+len);
    if(op===8){send(c,null,8);drop(c);return}
    if(op===9){send(c,data,10);continue}
    if(op===10)continue;
    if(op===1||op===0){c.frag.push(data);if(!fin)continue;const txt=Buffer.concat(c.frag).toString('utf8');c.frag=[];
      let m;try{m=JSON.parse(txt)}catch(e){continue}onMsg(c,m)}
  }
}
function send(c,payload,op=1){if(!c.open)return;
  const d=payload==null?Buffer.alloc(0):Buffer.isBuffer(payload)?payload:Buffer.from(typeof payload==='string'?payload:JSON.stringify(payload));
  const h=d.length<126?Buffer.from([0x80|op,d.length]):d.length<65536?Buffer.from([0x80|op,126,d.length>>8,d.length&255]):null;
  if(!h)return;c.sock.write(Buffer.concat([h,d]))}
function drop(c){if(c.open){c.open=false;try{c.sock.end()}catch(e){}}gone(c)}

// ---- rooms ----
// A room holds two seats. A seat survives its socket: when a socket drops without an explicit 'leave' (a locked phone,
// a network blip), the seat is held, the other player is told 'peer away', and the player can come back with 'rejoin'
// (same match and player id). Frames are buffered per side so a returning player gets what it missed and can resend
// what it sent into the dead socket. The one clock that ends a frozen match is here, not in a browser: if neither side
// sends a frame for GRACE seconds, both seats get 'end' (stall) and the room closes. Browsers can suspend a background
// tab's timers, so no client decides that.
const GRACE=+process.env.MP_GRACE||20,KEEP=3600;   // seconds of no progress before a match ends; frames kept per side (2 min)
function seatOf(r,c){return r.seat[c.side]}
function startRoom(r){r.started=true;r.t0=Date.now();r.prog=Date.now();
  const st={type:'start',match:r.id,seed:SEED!=null?(+SEED>>>0):crypto.randomBytes(4).readUInt32LE(0),fac:[r.seat[0].fac,r.seat[1].fac],map:'dunes',ua:[r.seat[0].ua,r.seat[1].ua]};
  for(const s of r.seat)send(s.c,st);log(`match ${r.id}: start, seed ${st.seed}, ${st.fac.join(' vs ')} | side 0: ${r.seat[0].ua} | side 1: ${r.seat[1].ua}`)}
function endRoom(r,why,side){if(r.ended)return;r.ended={why,side};
  log(`match ${r.id}: ended by the relay (${why}${side!=null?', side '+side:''}) after ${Math.round((Date.now()-r.t0)/1000)} s; last frames: side 0 tick ${r.last[0]}, side 1 tick ${r.last[1]}`);
  for(const s of r.seat)if(s&&s.c)send(s.c,{type:'end',why,side});final(r);closeLater(r)}
// one record per match, written once, when the outcome is known (or when the room is dropped, whichever is first).
// status: over (both devices saw the same end, no mismatch), desynced (any hash mismatch, devices that disagree on the
// winner, or a device that never saw the end), stall (the grace timer ended it), left (a player quit or closed the page)
function final(r){if(r.final||!r.started)return;r.final=true;const e=r.ended||{why:'dropped'},b=r.bye;
  const split=e.why==='over'&&(b.some(x=>x&&x.win==null)||!!(b[0]&&b[1])&&b[0].win!==b[1].win);   // a missing report alone (closed too soon) is not a split
  const bad=!!r.dsync||b.some(x=>x&&x.desync>0);
  const status=e.why==='over'?(bad||split?'desynced':'over'):e.why==='desync'?'desynced':e.why;
  const rec={status,ended:e.why,side:e.side!=null?e.side:null,win:b.map(x=>x?x.win:'none'),endTick:b.map(x=>x?x.tick:null),last:r.last,
    desync:r.dsync||null,players:r.seat.map(s=>s&&s.player),ua:r.seat.map(s=>s&&s.ua),secs:Math.round((Date.now()-r.t0)/1000)};
  log(`match ${r.id}: FINAL ${JSON.stringify(rec)}`)}
function closeLater(r){if(r.closing)return;r.closing=setTimeout(()=>{final(r);rooms.delete(r.id)},60000)}
function onMsg(c,m){
  if(m.type==='join'||m.type==='rejoin'){
    if(c.room)return;
    if(m.v!==V){send(c,{type:'error',msg:'this game version does not match the server; reload the page'});return}
    const id=String(m.match||'').slice(0,32),pl=String(m.player||'').slice(0,16);if(!id||!pl){send(c,{type:'error',msg:'no match or player id'});return}
    let r=rooms.get(id);
    if(m.type==='rejoin'){
      const side=r?r.seat.findIndex(s=>s&&s.player===pl):-1;
      if(side<0){send(c,{type:'end',why:'gone'});log(`match ${id}: ${pl} tried to rejoin a match that is gone`);return}
      if(r.ended&&r.ended.why!=='over'){send(c,{type:'end',...r.ended});return}   // after a normal end it may still need frames to finish
      const S=r.seat[side];if(S.c&&S.c!==c){S.c.room=null;drop(S.c)}   // an old socket that never noticed it was dead
      S.c=c;c.room=r;c.side=side;c.player=pl;const away=S.away?Math.round((Date.now()-S.away)/100)/10:0;S.away=0;
      const have=m.have|0,miss=r.buf[1-side].filter(f=>f.tick>have);
      send(c,{type:'resumed',side,mine:r.last[side]});for(const f of miss)send(c,f);
      const o=r.seat[1-side];if(o&&o.c)send(o.c,{type:'peer',state:'back'});
      log(`match ${id}: side ${side} rejoined after ${away} s away; relay has its frames to tick ${r.last[side]}, sent it ${miss.length} missed frames`);return}
    if(!r){r={id,seat:[null,null],started:false,ended:null,buf:[[],[]],last:[-1,-1],t0:0,prog:0,bye:[null,null],dsync:null};rooms.set(id,r)}
    if(r.started&&r.seat.some(s=>s&&s.player===pl)){   // the same player from a fresh page (a reload): its battle state is gone
      send(c,{type:'error',msg:'This match can\'t be resumed after a reload. Your seat is held; the match ends for both in about 20 s.'});
      // the grace clock is not touched: r.prog stays at the last real frame, so a reload never buys another 20 s
      const rs=r.seat.findIndex(s=>s&&s.player===pl),o=r.seat[1-rs],left=Math.max(0,Math.round(GRACE-(Date.now()-r.prog)/1000));
      if(o&&o.c&&!r.ended)send(o.c,{type:'peer',state:'reloaded',left});
      log(`match ${id}: side ${rs} (${pl}) came back from a fresh page (reload); it can't resume, its seat stays held; ${left} s left on the grace timer`);return}
    const side=r.started?-1:r.seat[0]?(r.seat[1]?-1:1):0;if(side<0){send(c,{type:'full'});return}
    c.room=r;c.side=side;c.player=pl;r.seat[side]={c,player:pl,fac:String(m.fac||'djinn').slice(0,16),ua:String(m.ua||'?').slice(0,160),away:0};
    send(c,{type:'joined',side});log(`match ${id}: ${pl} joined as side ${side} (${r.seat[side].fac})`);
    if(r.seat[0]&&r.seat[1])startRoom(r);
    return}
  const r=c.room;if(!r||!r.started||m.player!==c.player)return;
  // Only a frame for a new tick counts as progress for the grace timer. A browser sends exactly one frame per simulated
  // tick (mpReady), and only once the other player's frame for the tick it is about to run is there, so a page that is
  // waiting at the barrier sends nothing; resends after a rejoin are dropped here; joins, events and desync reports do not
  // touch r.prog. A quiet battle (nobody buying) still advances ticks, which is real progress: it is not a heartbeat.
  if(m.type==='frame'){if(m.match!==r.id||r.ended)return;if((m.tick|0)<=r.last[c.side])return;   // already have it (a resend after a rejoin)
    m.side=c.side;r.last[c.side]=m.tick|0;r.prog=Date.now();const b=r.buf[c.side];b.push(m);if(b.length>KEEP)b.splice(0,b.length-KEEP);
    const o=r.seat[1-c.side];if(o&&o.c)send(o.c,m);
    if(m.cmds&&m.cmds.length)log(`match ${r.id}: side ${c.side} tick ${m.tick} ${JSON.stringify(m.cmds)}`);return}
  if(m.type==='bye'){const why=m.why==='desync'?'desync':'over',win=m.win==null?null:Math.max(-1,Math.min(1,m.win|0));
    const rep={win,tick:m.tick|0,desync:m.desync|0,first:m.first==null?-1:m.first|0};if(!r.bye[c.side])r.bye[c.side]=rep;
    const o=r.seat[1-c.side];if(o&&o.c)send(o.c,{type:'bye',why,win,tick:rep.tick});   // the match ended on that device
    log(`match ${r.id}: side ${c.side} says ${why} at tick ${rep.tick}: it saw ${win==null?'no end':win<0?'a draw':'side '+win+' win'}${rep.desync?`, ${rep.desync} hash mismatches from tick ${rep.first}`:''}`);
    if(!r.ended){r.ended={why};closeLater(r)}
    if(r.bye[0]&&r.bye[1]||why==='desync')final(r);return}
  if(m.type==='leave'&&m.why!=='quit'){log(`match ${r.id}: side ${c.side} sent leave (${String(m.why).slice(0,12)}), treated as a hint only`);return}
  if(m.type==='leave'){c.left=true;log(`match ${r.id}: side ${c.side} left the match (${m.why||'quit'})`);
    const o=r.seat[1-c.side];if(o&&o.c&&!r.ended)send(o.c,{type:'left'});if(!r.ended)r.ended={why:'left',side:c.side};final(r);closeLater(r);return}
  if(m.type==='desync'){if(!r.dsync)r.dsync={tick:m.tick|0,side:c.side,mine:String(m.mine).slice(0,16),theirs:String(m.theirs).slice(0,16)};log(`match ${r.id}: DESYNC reported by side ${c.side} at tick ${m.tick}: its hash ${m.mine}, the other side's ${m.theirs} | side 0: ${r.seat[0].ua} | side 1: ${r.seat[1].ua}`);return}
  if(m.type==='event'){log(`match ${r.id}: side ${c.side} ${String(m.e).slice(0,20)} at tick ${m.tick|0}${m.at?` (device clock ${m.at})`:''}`);return}
}
function gone(c){c.open=false;const r=c.room;if(!r)return;c.room=null;const S=r.seat[c.side];if(!S||S.c!==c)return;S.c=null;
  if(!r.started){r.seat[c.side]=null;log(`match ${r.id}: side ${c.side} left the lobby`);if(!r.seat[0]&&!r.seat[1])rooms.delete(r.id);return}
  if(c.left||r.ended){log(`match ${r.id}: side ${c.side} socket closed`);return}
  S.away=Date.now();const o=r.seat[1-c.side];if(o&&o.c)send(o.c,{type:'peer',state:'away'});
  log(`match ${r.id}: side ${c.side} socket dropped at tick ${r.last[c.side]}; holding its seat`)}
// the grace timer: no frame from either side for GRACE s ends the match; the side that fell behind is the one that stopped
setInterval(()=>{const now=Date.now();for(const r of rooms.values()){if(!r.started||r.ended)continue;
  if(now-r.prog>=GRACE*1000){const side=r.seat.findIndex(s=>!s.c)>=0?r.seat.findIndex(s=>!s.c):r.last[0]<r.last[1]?0:1;endRoom(r,'stall',side)}}},500);

const srv=http.createServer((req,res)=>{res.writeHead(200,{'content-type':'text/plain'});res.end('SKYJINN match relay\n')});
srv.on('upgrade',accept);
srv.listen(PORT,()=>log(`relay on ws://localhost:${PORT} (grace ${GRACE} s)${LOGF?', log file '+LOGF:''}`));
