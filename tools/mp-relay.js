// node tools/mp-relay.js [port]        (default 8790; no npm packages needed)
// Local match relay for the online-match prototype. Each match id is a room for two players: the first to join is
// side 0, the second side 1. When both are in, the relay picks a seed and sends both the same 'start'; after that it
// only forwards each player's per-tick frames to the other player, untouched except for the sender's side. It never
// runs the battle: both browsers simulate it in lockstep and compare stateHash themselves (see index.html, mpReady).
// The match rules are in relay/src/rooms.js; the hosted relay (relay/, Cloudflare) runs the same file, one room per
// Durable Object. This file is only the local transport: a minimal WebSocket server.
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
const PORT=+process.argv[2]||8790,MAX=64*1024,QUIET=!!process.env.MP_QUIET,SEED=process.env.MP_SEED;   // MP_SEED: tests only, every match gets this seed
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

// ---- rooms: the rules live in relay/src/rooms.js, shared with the hosted relay (relay/src/worker.js) ----
const GRACE=+process.env.MP_GRACE||20;
let R=null;const onMsg=(c,m)=>R&&R.message(c,m),gone=c=>R&&R.gone(c);
const srv=http.createServer((req,res)=>{res.writeHead(200,{'content-type':'text/plain'});res.end('SKYJINN match relay\n')});
srv.on('upgrade',accept);
import('../relay/src/rooms.js').then(m=>{
  R=m.createRelay({send,drop,log,now:Date.now,seed:()=>SEED!=null?(+SEED>>>0):crypto.randomBytes(4).readUInt32LE(0),grace:GRACE,later:setTimeout});
  setInterval(R.check,500);   // the grace timer
  srv.listen(PORT,()=>log(`relay on ws://localhost:${PORT} (grace ${GRACE} s)${LOGF?', log file '+LOGF:''}`))});
