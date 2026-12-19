"""Run with playwright and Chromium installed, while server.py is running."""
from playwright.sync_api import sync_playwright
with sync_playwright() as pw:
    browser=pw.chromium.launch()
    pages=[browser.new_page(viewport={'width':1200,'height':650}) for _ in range(2)]
    for p in pages:
        p.on('pageerror',lambda e: print('Browser error',e))
        p.goto('http://127.0.0.1:8765/',wait_until='domcontentloaded')
    a,b=pages
    a.get_by_text('Create private match',exact=True).click()
    code=a.get_by_text('Waiting for both players').inner_text().split()[1]
    b.get_by_placeholder('Room code').fill(code)
    b.get_by_text('Join',exact=True).click()
    for p in pages:
        p.wait_for_function('window.__sky?.game()?.tick >= 6')
        p.get_by_role('button',name='Income',exact=True).last.click()
    for p in pages:
        p.wait_for_function('window.__sky.game().incLvl.join() === "1,1" && window.__sky.game().tick >= 90')
        assert p.evaluate('window.__sky.game().noAI')
    print('PASS both browsers applied both income commands and advanced 90 ticks')
    browser.close()
