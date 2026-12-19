import asyncio,json,os
from websockets.asyncio.client import connect
import server

async def run():
    async with server.serve(server.handle,'127.0.0.1',0,process_request=server.files) as srv:
        base=os.getenv('DUEL_URL','http://127.0.0.1:'+str(srv.sockets[0].getsockname()[1]))
        def client(): return connect('ws'+base[4:]+'/room',origin=base)
        async def read(w): return json.loads(await asyncio.wait_for(w.recv(),12))
        async def send(w,**msg): await w.send(json.dumps(msg))
        async with client() as a,client() as b:
            await send(a,join='')
            room=await read(a)
            await send(b,join=room['code'])
            assert (await read(b))['side']==1
            assert await read(a)==await read(b)
            order=dict(tick=0,hash='same',actions=[dict(t='inc')],end=None)
            await send(a,**order)
            await a.close()
            await send(b,tick=0,hash='same',actions=[],end=None)
            batch=await read(b)
            assert len(batch['commands'])==1
            async with client() as c:
                await send(c,resume=room['token'])
                assert (await read(c))['resumed']
                await send(c,**order)
                assert await read(c)==batch
                for w in [b,c]:await send(w,tick=6,hash='next',actions=[],end=None)
                assert await read(b)==await read(c)==dict(tick=6,commands=[])
                for w in [b,c]:await send(w,tick=12,hash='done',actions=[],end=dict(winner=1))
                assert await read(b)==await read(c)==dict(result=dict(winner=1))
            print('PASS seat resumes after lost response, one purchase, matching next batch and finish')
asyncio.run(run())
