"""Local private room test server. Run from a SKYJINN checkout."""
import asyncio, json, secrets, os, mimetypes
from pathlib import Path
from urllib.parse import urlsplit
from http import HTTPStatus
from websockets.asyncio.server import serve
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
rooms = {}

def page():
    html = (ROOT/'index.html').read_text(encoding='utf8')
    marker = 'function lockTick(){'
    assert html.count(marker)==1
    return html.replace('if(G&&!G.over&&!G.paused&&!G.hold)', 'if(G&&!G.privateRoom&&!G.over&&!G.paused&&!G.hold)').replace(marker,(HERE/'client.js').read_text(encoding='utf8')+'\n'+marker).encode()

def files(conn, req):
    path = urlsplit(req.path).path
    if path == '/health': return conn.respond(HTTPStatus.OK,'ok')
    if path == '/room':
        if req.headers.get('Origin') != ('https://' if os.getenv('HOSTED') else 'http://')+req.headers.get('Host',''):
            return conn.respond(HTTPStatus.FORBIDDEN,'Origin mismatch')
        return
    if path == '/':
        data, mime = page(), 'text/html; charset=utf-8'
    else:
        p = (ROOT/path.lstrip('/')).resolve()
        if not any(p.is_relative_to(ROOT/d) for d in ('assets','audio','icons')) or not p.is_file():
            return conn.respond(HTTPStatus.NOT_FOUND,'Missing')
        data, mime = p.read_bytes(), mimetypes.guess_type(p)[0] or 'application/octet-stream'
    r = conn.respond(HTTPStatus.OK,'')
    r.body = data
    r.headers['Cache-Control']='no-store'
    for k,v in [('Content-Length',str(len(data))),('Content-Type',mime)]:
        del r.headers[k]
        r.headers[k]=v
    return r

async def recv(ws):
    return json.loads(await asyncio.wait_for(ws.recv(),30))

async def play(pair):
    async def both(msg):
        await asyncio.gather(*(w.send(json.dumps(msg)) for w in pair))
    await both(dict(start=secrets.randbits(32)))
    for tick in range(0,12000,6):
        replies = await asyncio.gather(*(recv(w) for w in pair))
        if any(x.get('tick')!=tick for x in replies) or replies[0]['hash']!=replies[1]['hash'] or replies[0]['end']!=replies[1]['end']:
            await both(dict(error='Simulation mismatch at tick '+str(tick)))
            return
        if replies[0]['end'] is not None:
            await both(dict(result=replies[0]['end']))
            return
        commands=[]
        for side,x in enumerate(replies):
            for c in x['actions'][:6]:
                if c.get('t') in ('buy','up','inc'):
                    commands.append(dict(side=side,t=c['t'],k=c.get('k'),x=c.get('x')))
        await both(dict(tick=tick,commands=commands))

async def handle(ws):
    try:
        code=(await recv(ws))['join']
        if not code:
            code=secrets.token_hex(4).upper()
            future=asyncio.get_running_loop().create_future()
            rooms[code]=(ws,future)
            try:
                await ws.send(json.dumps(dict(side=0,code=code)))
                try:
                    await asyncio.wait_for(asyncio.shield(future),300)
                except asyncio.TimeoutError:
                    if code in rooms: return
                    await future
            finally:
                rooms.pop(code,None)
        else:
            entry=rooms.pop(code,None)
            if not entry:
                await ws.send(json.dumps(dict(error='Room unavailable')))
                return
            host,done=entry
            try:
                await ws.send(json.dumps(dict(side=1,code=code)))
                await play([host,ws])
            finally:
                if not done.done(): done.set_result(None)
    except Exception as exc:
        print(type(exc).__name__,flush=True)

async def main():
    async with serve(handle,os.getenv('BIND','127.0.0.1'),int(os.getenv('PORT','8765')),process_request=files,max_size=4096,max_queue=4):
        if os.getenv('HOSTED'): print('Hosted relay ready',flush=True)
        else: print('Open on both phones: http://'+os.getenv('BIND','127.0.0.1')+':8765/   Keep this window open. Ctrl+C stops hosting.',flush=True)
        await asyncio.Future()
if __name__=='__main__': asyncio.run(main())
