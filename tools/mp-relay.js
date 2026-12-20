// node tools/mp-relay.js [port]        (default 8790; no npm packages needed)
// Local match relay for the online-match prototype. Each match id is a room for two players: the first to join is
// side 0, the second side 1. When both are in, the relay picks a seed and sends both the same 'start'; after that it
// only forwards each player's per-tick frames to the other player, untouched except for the sender's side. It never
// runs the battle: both browsers simulate it in lockstep and compare stateHash themselves (see index.html, mpReady).
// One room here is meant to become one Cloudflare Durable Object in the hosted version (docs/multiplayer-design.md).
//
// Messages (JSON text frames):
//   client -> relay  {type:'join', v, match, player, fac}
//   relay -> client  {type:'joined', side} | {type:'full'} | {type:'error', msg}
//   relay -> both    {type:'start', match, seed, fac:[f0,f1], map}
//   client -> relay -> other client   {type:'frame', match, player, side, tick, seq, cmds:[{t,k?,x?,seq}], hash:{tick,h}}
//   client -> relay -> other client   {type:'bye', why:'over'|'desync'|'stall'}  (the match ended on the sender's side)
//   relay -> client  {type:'left'}  (the other player disconnected)
const http=require('http'),crypto=require('crypto');
const PORT=+process.argv[2]||8790,V=1,MAX=64*1024,QUIET=!!process.env.MP_QUIET,SEED=process.env.MP_SEED;   // MP_SEED: tests only, every match gets this seed
const rooms=new Map();   // match id -> {p:[conn|null, conn|null], started}
const log=(...a)=>{if(!QUIET)console.log(new Date().toISOString().slice(11,19),...a)};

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
function onMsg(c,m){
  if(m.type==='join'){
    if(c.room)return;
    if(m.v!==V){send(c,{type:'error',msg:'this game version does not match the server; reload the page'});return}
    const id=String(m.match||'').slice(0,32);if(!id){send(c,{type:'error',msg:'no match id'});return}
    let r=rooms.get(id);if(!r){r={id,p:[null,null],started:false};rooms.set(id,r)}
    const side=r.started?-1:r.p[0]?(r.p[1]?-1:1):0;if(side<0){send(c,{type:'full'});return}
    c.room=r;c.side=side;c.player=String(m.player||'').slice(0,16);c.fac=String(m.fac||'djinn').slice(0,16);r.p[side]=c;
    send(c,{type:'joined',side});log(`match ${id}: ${c.player} joined as side ${side} (${c.fac})`);
    if(r.p[0]&&r.p[1]){r.started=true;const st={type:'start',match:id,seed:SEED!=null?(+SEED>>>0):crypto.randomBytes(4).readUInt32LE(0),fac:[r.p[0].fac,r.p[1].fac],map:'dunes'};
      for(const p of r.p)send(p,st);log(`match ${id}: start, seed ${st.seed}, ${st.fac.join(' vs ')}`)}
    return}
  if(m.type==='frame'){const r=c.room;if(!r||!r.started||m.match!==r.id||m.player!==c.player)return;
    m.side=c.side;const o=r.p[1-c.side];if(o)send(o,m);
    if(m.cmds&&m.cmds.length)log(`match ${r.id}: side ${c.side} tick ${m.tick} ${JSON.stringify(m.cmds)}`);return}
  if(m.type==='bye'){const r=c.room;if(!r||!r.started||m.player!==c.player)return;const o=r.p[1-c.side];   // the match ended here (over, desync or timed out)
    if(o)send(o,{type:'bye',why:String(m.why||'').slice(0,12)});log(`match ${r.id}: side ${c.side} ended (${m.why})`)}
}
function gone(c){c.open=false;const r=c.room;if(!r)return;c.room=null;
  if(r.p[c.side]===c)r.p[c.side]=null;const o=r.p[1-c.side];if(o)send(o,{type:'left'});
  log(`match ${r.id}: side ${c.side} left`);if(!r.p[0]&&!r.p[1])rooms.delete(r.id)}

const srv=http.createServer((req,res)=>{res.writeHead(200,{'content-type':'text/plain'});res.end('SKYJINN match relay\n')});
srv.on('upgrade',accept);
srv.listen(PORT,()=>log(`relay on ws://localhost:${PORT}`));
