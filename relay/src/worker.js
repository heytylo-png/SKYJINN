// The hosted SKYJINN match relay (Cloudflare Workers + Durable Objects). Same messages and the same match rules as the
// local relay, tools/mp-relay.js: both run relay/src/rooms.js. This file is only the transport.
//
//   wss://<host>/?match=ID     a player's WebSocket. Each match id gets its own Durable Object (Match), so the two
//                              players of a match always meet in the same place, whichever Cloudflare location
//                              they connect through.
//   https://<host>/log         the relay log of the most recent matches (?n=30), oldest first, as plain text: the
//                              hosted version of relay-log.txt. ?match=ID for one match. If the LOG_KEY secret is
//                              set, add &key=<it>.
//   https://<host>/            a one-line hello.
// Vars (wrangler.toml [vars] or the dashboard): MP_GRACE (seconds, default 20); MP_SEED (tests only: a fixed seed).
import {createRelay} from './rooms.js';

const MAXMSG=64*1024,TICK=500,KEEP_LINES=20000;
const okId=s=>typeof s==='string'&&s.length>=1&&s.length<=32;
const text=(body,status=200)=>new Response(body,{status,headers:{'content-type':'text/plain; charset=utf-8','cache-control':'no-store','access-control-allow-origin':'*'}});

export default {
  async fetch(req,env){
    const u=new URL(req.url);
    if((req.headers.get('Upgrade')||'').toLowerCase()==='websocket'){
      const match=u.searchParams.get('match');if(!okId(match))return text('a match id is needed: ?match=ID',400);
      return env.MATCH.get(env.MATCH.idFromName(match)).fetch(req);
    }
    if(u.pathname==='/log'){
      if(env.LOG_KEY&&u.searchParams.get('key')!==env.LOG_KEY)return text('forbidden',403);
      const one=u.searchParams.get('match');let ids;
      if(one!=null){if(!okId(one))return text('bad match id',400);ids=[one]}
      else{const n=Math.max(1,Math.min(200,+u.searchParams.get('n')||30));
        ids=await (await env.INDEX.get(env.INDEX.idFromName('index')).fetch('https://index/list?n='+n)).json()}
      const parts=await Promise.all(ids.map(id=>env.MATCH.get(env.MATCH.idFromName(id)).fetch('https://room/log').then(r=>r.text())));
      return text(parts.join(''));
    }
    return text('SKYJINN match relay\n');
  }
};

// One match. Holds the two players' sockets, runs the shared rules, keeps its log in its own storage, and uses an
// alarm as its clock (the grace timer and delayed clean-up), so nothing depends on a browser's timers.
export class Match {
  constructor(ctx,env){
    this.ctx=ctx;this.env=env;this.match=null;this.pend=[];this.timers=[];this.n=0;this.registered=false;
    const seed=env.MP_SEED!=null&&env.MP_SEED!==''?()=>+env.MP_SEED>>>0:()=>crypto.getRandomValues(new Uint32Array(1))[0];
    this.relay=createRelay({
      send:(c,o)=>{try{c.ws.send(JSON.stringify(o))}catch(e){}},
      drop:c=>{if(c.closed)return;c.closed=true;try{c.ws.close(1000,'replaced')}catch(e){}this.relay.gone(c)},
      log:l=>this.log(l),now:()=>Date.now(),seed,grace:+env.MP_GRACE||20,
      later:(ms,fn)=>{this.timers.push({at:Date.now()+ms,fn});this.arm();return this.timers.length},
    });
  }
  log(line){const l=new Date().toISOString().slice(11,23)+' '+line;console.log(l);this.pend.push(l);this.arm()}
  async fetch(req){
    const u=new URL(req.url);
    if(u.pathname==='/log'){await this.flush();
      const rows=await this.ctx.storage.list({prefix:'log:'});let out='';for(const v of rows.values())out+=v;
      return text(out+this.pend.map(l=>l+'\n').join(''))}
    const match=u.searchParams.get('match');if(!okId(match))return text('a match id is needed',400);
    this.match=match;
    const [client,server]=Object.values(new WebSocketPair());server.accept();
    const c={ws:server,closed:false};
    server.addEventListener('message',ev=>{
      if(typeof ev.data!=='string'||ev.data.length>MAXMSG)return;
      let m;try{m=JSON.parse(ev.data)}catch(e){return}if(!m||typeof m!=='object')return;
      if((m.type==='join'||m.type==='rejoin')&&String(m.match||'').slice(0,32)!==match){
        try{server.send(JSON.stringify({type:'error',msg:'the match id does not match the connection'}))}catch(e){}return}
      this.relay.message(c,m);this.arm();
    });
    const bye=()=>{if(c.closed)return;c.closed=true;this.relay.gone(c);this.arm()};
    server.addEventListener('close',bye);server.addEventListener('error',bye);
    return new Response(null,{status:101,webSocket:client});
  }
  // the clock: every TICK ms while a match is live, a timer is pending or log lines wait to be stored
  active(){for(const r of this.relay.rooms.values())if(r.started&&!r.ended)return true;return false}
  arm(){if(this.armed)return;this.armed=true;this.ctx.storage.setAlarm(Date.now()+TICK)}
  async alarm(){
    this.armed=false;this.relay.check();
    const now=Date.now(),due=this.timers.filter(t=>t.at<=now);this.timers=this.timers.filter(t=>t.at>now);for(const t of due)t.fn();
    await this.flush();
    if(this.active()||this.timers.length||this.pend.length)this.arm();
  }
  async flush(){
    if(!this.pend.length)return;
    if(!this.registered&&this.match){this.registered=true;
      try{await this.env.INDEX.get(this.env.INDEX.idFromName('index')).fetch('https://index/add?match='+encodeURIComponent(this.match))}catch(e){this.registered=false}}
    const batch=this.pend.splice(0).map(l=>l+'\n').join('');
    if(!this.n){const last=await this.ctx.storage.get('n');this.n=last||0}
    this.n++;await this.ctx.storage.put({['log:'+String(this.n).padStart(8,'0')]:batch,n:this.n});
    if(this.n>KEEP_LINES/10){const old=await this.ctx.storage.list({prefix:'log:',limit:50});await this.ctx.storage.delete([...old.keys()])}
  }
}

// The list of recent match ids, for /log.
export class MatchIndex {
  constructor(ctx){this.ctx=ctx}
  async fetch(req){
    const u=new URL(req.url);let ids=(await this.ctx.storage.get('ids'))||[];
    if(u.pathname==='/add'){const id=u.searchParams.get('match');
      if(okId(id)){ids=ids.filter(x=>x!==id);ids.push(id);if(ids.length>200)ids=ids.slice(-200);await this.ctx.storage.put('ids',ids)}
      return text('ok')}
    const n=Math.max(1,Math.min(200,+u.searchParams.get('n')||30));
    return Response.json(ids.slice(-n));
  }
}
