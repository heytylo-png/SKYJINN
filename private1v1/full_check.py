import asyncio,json
from pathlib import Path
from websockets.asyncio.client import connect
import server

async def run():
    async with server.serve(server.handle,'127.0.0.1',0,process_request=server.files) as srv:
        host='127.0.0.1:'+str(srv.sockets[0].getsockname()[1])
        def client():return connect('ws://'+host+'/room',origin='http://'+host,proxy=None)
        async def read(w):return json.loads(await asyncio.wait_for(w.recv(),30))
        async with client() as a,client() as b:
            await a.send('{"join":""}')
            room=await read(a)
            await b.send(json.dumps(dict(join=room['code'])))
            assert (await read(b))['side']==1
            async def play(ws,seat):
                proc=await asyncio.create_subprocess_exec('node',str(Path(__file__).with_name('duel.js')),stdin=-1,stdout=-1)
                try:
                    for tick in range(0,12000,6):
                        m=await read(ws)
                        if seat==0 and tick%1800==0:print(tick,flush=True)
                        assert 'error' not in m,m
                        if 'result' in m:
                            assert m['result']==last['end']
                            return m['result']
                        assert (tick==0 and 'start' in m) or m['tick']==tick-6
                        proc.stdin.write((json.dumps(dict(m,seat=seat,next=tick))+'\n').encode())
                        raw=await asyncio.wait_for(proc.stdout.readline(),20)
                        last=json.loads(raw)
                        await ws.send(raw.decode())
                finally:
                    if proc.returncode is None:proc.terminate()
                    await proc.wait()
            x,y=await asyncio.gather(play(a,0),play(b,1))
            print(x)
            assert x==y and all(x['units']) and x['income']==[1,1]
            print('PASS full network match')
asyncio.run(run())
