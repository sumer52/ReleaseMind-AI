"""Production-build smoke checks against an isolated demo backend."""
import json
import os
from pathlib import Path
from urllib.parse import quote
from playwright.sync_api import sync_playwright

BASE = os.environ.get('SMOKE_URL', 'http://127.0.0.1:8000')
ROOT = Path(__file__).resolve().parents[1]
WIDTHS = [320, 375, 390, 430, 768, 1024, 1440, 1920]
AXE = ROOT / 'frontend/node_modules/axe-core/axe.min.js'

def main():
    outcomes = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        context = browser.new_context(viewport={'width':1440,'height':900})
        page = context.new_page()
        errors = []
        page.on('pageerror', lambda err: errors.append(str(err)))
        seed = context.request.post(BASE+'/api/analyze', data={'title':'Browser smoke test','repository':'demo/releasemind','environment':'staging','notes':'migration change'})
        assert seed.ok, seed.text()
        report_id = seed.json()['id']
        routes = ['landing','login','overview','repositories','repository/'+quote('demo/releasemind',safe=''),'advisor','analyze','workflows','report/'+report_id,'lab','memory','benchmark','settings']
        for width in WIDTHS:
            page.set_viewport_size({'width':width,'height':900})
            for route in routes:
                page.goto(BASE+'/#'+route)
                if route not in ('landing','login'):
                    page.locator('main .pagehead h1').wait_for()
                else:
                    page.locator('h1').wait_for()
                page.wait_for_timeout(100)
                actual = page.evaluate('document.documentElement.scrollWidth')
                assert actual <= width+1, f'{route} overflow: {actual} > {width}'
                outcomes.append({'route':route,'width':width,'overflow':False})
        page.set_viewport_size({'width':390,'height':844})
        page.goto(BASE+'/#advisor')
        box=page.get_by_role('textbox',name='Your question')
        box.fill('Hi')
        page.get_by_role('button',name='Send question').click()
        page.get_by_text('Hello! Ask about',exact=False).wait_for()
        assert page.locator('.advisor-evidence').count()==0
        box.fill('Show recent risks')
        page.get_by_role('button',name='Send question').click()
        page.locator('.advisor-evidence').first.wait_for()
        page.get_by_role('button',name='New conversation').click()
        assert page.locator('.advisor-message').count()==0
        page.get_by_role('button',name='Open navigation').click()
        page.keyboard.press('Escape')
        assert page.get_by_role('button',name='Open navigation').get_attribute('aria-expanded')=='false'
        # Network failure must stay actionable across navigation, and a 401 must unlock access.
        page.set_viewport_size({'width':1440,'height':900})
        page.route('**/api/status',lambda route:route.abort())
        page.goto(BASE+'/#advisor')
        page.reload()
        page.get_by_role('heading',name='Workspace connection unavailable').wait_for()
        assert page.get_by_role('button',name='Retry connection').is_visible()
        assert page.evaluate("document.querySelector('.sidebar').scrollWidth <= document.querySelector('.sidebar').clientWidth + 1")
        page.get_by_role('button',name='Repositories',exact=True).click()
        page.get_by_role('heading',name='Workspace connection unavailable').wait_for()
        page.unroute('**/api/status')
        page.route('**/api/status',lambda route:route.fulfill(status=401,content_type='application/json',body='{"detail":"Dashboard access token required"}'))
        page.reload()
        page.get_by_role('heading',name='Access your workspace').wait_for()
        assert page.get_by_label('Access token').is_visible()
        page.unroute('**/api/status')
        page.reload()
        page.locator('main .pagehead h1').wait_for()
        audits=[]
        for width in [390,1440]:
            page.set_viewport_size({'width':width,'height':900})
            for route in ['landing','overview','advisor','analyze','settings']:
                page.goto(BASE+'/#'+route)
                page.locator('h1').wait_for()
                page.add_script_tag(path=str(AXE))
                results=page.evaluate('async () => (await axe.run()).violations.map(({id,impact,nodes})=>({id,impact,count:nodes.length,targets:nodes.slice(0,3).map(n=>n.target)}))')
                audits.append({'width':width,'route':route,'violations':results})
        browser.close()
    output={'layout':outcomes,'accessibility':audits,'javascript_errors':errors}
    (ROOT/'browser-audit.json').write_text(json.dumps(output,indent=2),encoding='utf-8')
    assert not errors, errors
    blocking=[x for a in audits for x in a['violations'] if x['impact'] in ('critical','serious')]
    assert not blocking, blocking
    print(f'{len(outcomes)} layout checks; {len(audits)} axe scans; {len(errors)} JavaScript exceptions')

if __name__=='__main__':
    main()
