"""Run against private1v1/server.py using Playwright and Chromium."""
import os
from playwright.sync_api import sync_playwright
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM'))
    pages=[browser.new_page(viewport={'width':w,'height':390},has_touch=True,is_mobile=True) for w in (844,915)]
    errors=[]
    for p in pages:
        p.on('pageerror',lambda e: errors.append(str(e)))
        if not os.getenv('REALTIME'):
            def accelerate(route):
                response=route.fetch()
                html=response.text()
                assert 'due+=1000/30;' in html
                route.fulfill(response=response,body=html.replace('due+=1000/30;','due+=0;').replace('return setTimeout(advance,Math.max(0,due-performance.now()));','return advance();'))
            p.route('http://127.0.0.1:8765/',accelerate)
        p.goto('http://127.0.0.1:8765/',wait_until='domcontentloaded')
    a,b=pages
    try:
        a.get_by_text('Create private match',exact=True).tap(timeout=5000)
        code=a.get_by_text('Waiting for both players').inner_text(timeout=5000).split()[1]
        b.get_by_placeholder('Room code').fill(code)
        b.get_by_text('Join',exact=True).tap()
        for p in pages:
            p.wait_for_function('window.__sky?.game()?.privateRoom',timeout=6000)
            p.evaluate("""()=>{const panel=[...document.querySelectorAll('button')].find(b=>b.textContent==='Income'&&b.parentNode.style.zIndex==='99999').parentNode;
                const buttons=panel.querySelectorAll('button');
                buttons[0].click();buttons[1].click();buttons[1].click();
                window.shop=setInterval(()=>{const g=__sky.game();if(g.over)return clearInterval(shop);
                if(g.gold>=parseInt(buttons[1].textContent.split(' ').pop()))buttons[1].click()},250)}""")
        for p in pages:
            p.wait_for_function('window.__sky.game().incLvl.join() === "1,1" && window.__sky.game().tick >= 90',timeout=25000)
        print('Both players advanced 90 ticks',flush=True)
        states=[]
        for p in pages:
            p.wait_for_function("""()=>/Confirmed result|Simulation mismatch|Connection ended|Unexpected tick/.test(document.body.innerText)""",timeout=500000)
            assert 'Confirmed result' in p.locator('body').inner_text()
            states.append(p.evaluate("""()=>{let g=__sky.game();return [g.over,g.tick,g.seed,g.anchor,g.gold,g.kills,g.roster,g.res.win,g.res.why,__sky.stateHash()]}"""))
        print(states,flush=True)
        assert states[0]==states[1] and states[0][0] and all(states[0][6])
        assert not errors,errors[:3]
        print('PASS full match')
    finally:
        print(errors[:3])
        browser.close()
