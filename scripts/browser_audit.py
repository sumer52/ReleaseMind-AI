"""Production-build smoke checks against an isolated demo backend."""
import json
import base64
import os
from pathlib import Path
from urllib.parse import quote
from playwright.sync_api import sync_playwright

BASE = os.environ.get('SMOKE_URL', 'http://127.0.0.1:8000')
ROOT = Path(__file__).resolve().parents[1]
WIDTHS = [320, 375, 390, 430, 768, 1024, 1280, 1440, 1920]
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
        page.set_viewport_size({'width':1440,'height':900})
        page.goto(BASE+'/#landing')
        page.get_by_role('button',name='Dependency',exact=True).click()
        assert page.get_by_text('Dependency version changed',exact=True).is_visible()
        assert page.get_by_text('Illustrative demo',exact=True).is_visible()
        page.locator('.sg-flow-node').filter(has_text='Memory recall').click()
        assert page.get_by_text('Compare relevant recorded incidents',exact=False).is_visible()
        page.get_by_role('button',name='Features',exact=True).click()
        assert page.get_by_role('heading',name='Engineered around evidence.').is_visible()
        page.goto(BASE+'/#overview')
        page.get_by_role('button',name='Collapse sidebar').click()
        assert page.get_by_role('button',name='Expand sidebar').is_visible()
        page.get_by_role('button',name='Expand sidebar').click()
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
        message_count = page.locator('.advisor-message').count()
        page.get_by_role('button',name='Regenerate response').click()
        page.get_by_role('button',name='Regenerate response').wait_for()
        assert page.locator('.advisor-message').count()==message_count
        page.get_by_role('button',name='New conversation').click()
        assert page.locator('.advisor-message').count()==0
        page.get_by_role('button',name='Open navigation').click()
        page.keyboard.press('Escape')
        assert page.get_by_role('button',name='Open navigation').get_attribute('aria-expanded')=='false'
        audits=[]
        screenshots=[]
        for width in [390,1440]:
            page.set_viewport_size({'width':width,'height':900})
            for route in ['landing','overview','advisor','analyze','settings']:
                page.goto(BASE+'/#'+route)
                page.locator('h1').wait_for()
                if route == 'landing':
                    heading = page.locator('.sg-case-top h2')
                    assert heading.evaluate("el => (getComputedStyle(el).letterSpacing === 'normal' || parseFloat(getComputedStyle(el).letterSpacing) >= -0.1)"), 'Demo title has crowded tracking'
                    assert heading.evaluate("el => el.scrollWidth <= el.clientWidth+1"), 'Demo title is clipped'
                    assert page.locator('.skip-link').evaluate("el => el.clientWidth <= 1 || el.matches(':focus-visible')"), 'Skip link visible without keyboard focus'
                if route in ('landing','overview','advisor'):
                    page.locator('h1').focus() if page.locator('h1').get_attribute('tabindex') is not None else None
                    page.evaluate("window.scrollTo(0,0)")
                    screenshots.append({'width':width,'route':route,'png_base64':base64.b64encode(page.screenshot(full_page=True)).decode('ascii')})
                page.add_script_tag(path=str(AXE))
                results=page.evaluate('async () => (await axe.run()).violations.map(({id,impact,nodes})=>({id,impact,count:nodes.length,targets:nodes.slice(0,3).map(n=>n.target)}))')
                audits.append({'width':width,'route':route,'violations':results})
        browser.close()
    output={'layout':outcomes,'accessibility':audits,'javascript_errors':errors,'screenshots':screenshots}
    (ROOT/'browser-audit.json').write_text(json.dumps(output,indent=2),encoding='utf-8')
    assert not errors, errors
    blocking=[x for a in audits for x in a['violations'] if x['impact'] in ('critical','serious')]
    assert not blocking, blocking
    print(f'{len(outcomes)} layout checks; {len(audits)} axe scans; {len(errors)} JavaScript exceptions')

if __name__=='__main__':
    main()
