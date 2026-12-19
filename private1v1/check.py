import asyncio,json
from websockets.asyncio.client import connect
import server
async def run():
    async with server.serve(server.handle,'127.0.0.1',0,process_request=server.files) as srv:
        host='127.0.0.1:'+str(srv.sockets[0].getsockname()[1])
        def client():return connect('ws://'+host+'/room',origin='http://'+host,proxy=None)
        async def read(w):return json.loads(await asyncio.wait_for(w.recv(),2))
        async def send(w,**d):await w.send(json.dumps(d))
        for mismatch in (True,False):
            async with client() as a,client() as b,client() as c:
                await send(a,join='')
                room=await read(a)
                assert room['side']==0
                await send(b,join=room['code'])
                assert (await read(b))['side']==1
                assert await read(a)==await read(b)
                await send(c,join=room['code'])
                assert 'error' in await read(c)
                for w in (a,b):await send(w,tick=0,hash='ok',actions=[dict(t='inc',side=0)],end=None)
                m=await read(a)
                assert m==await read(b) and [x['side'] for x in m['commands']]==[0,1]
                for w in (a,b):await send(w,tick=6,hash=str(mismatch and w is b),actions=[],end=dict(winner=1))
                m=await read(a)
                assert m==await read(b) and ('error' if mismatch else 'result') in m
        print('PASS rooms, seat assignment, shared start, third player rejection, input ordering, mismatch and final agreement')
asyncio.run(run())
