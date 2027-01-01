"""Browser smoke of isolated preview UI with synthetic API fixtures, no GitHub sign-in."""
import json
import os
from playwright.sync_api import sync_playwright

BASE=os.environ.get('SMOKE_URL','http://127.0.0.1:8000')

def main():
    opts={}
    if os.environ.get('CHROMIUM_EXECUTABLE'):opts['executable_path']=os.environ['CHROMIUM_EXECUTABLE']
    with sync_playwright() as p:
        browser=p.chromium.launch(**opts)
        page=browser.new_page()
        errors=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        # Unconfigured live-like fixture: do not present a broken sign-in link.
        for width in (320,390,768,1440):
            page.set_viewport_size({'width':width,'height':900})
            page.goto(BASE+'/#connect-github')
            page.get_by_text('The GitHub App owner preview is not configured.',exact=False).wait_for()
            assert page.get_by_role('link',name='Sign in with GitHub').count()==0
            assert page.get_by_text('Enter the APP_ACCESS_TOKEN',exact=False).count()==0
            assert page.evaluate('document.documentElement.scrollWidth')<=width+1
        state={'signed_in':False,'github_app_configured':True,'login':None}
        page.route('**/api/auth/me',lambda route:route.fulfill(json=state))
        page.reload()
        page.get_by_role('link',name='Sign in with GitHub').wait_for()
        assert page.get_by_role('link',name='Sign in with GitHub').get_attribute('href')=='/api/auth/github/start'
        state.update(signed_in=True,login='fixture-owner',install_url='https://github.com/apps/fixture/installations/new')
        page.route('**/api/github/repositories?*',lambda route:route.fulfill(json=[{'id':'1','full_name':'fixture-owner/sample','private':True}]))
        page.route('**/api/github/repositories/fixture-owner/sample/disconnect',lambda route:route.fulfill(json={'ok':True}))
        page.route('**/api/auth/logout',lambda route:route.fulfill(json={'ok':True}))
        page.reload()
        page.get_by_text('fixture-owner/sample',exact=True).wait_for()
        assert page.get_by_text('Private · connected for discovery',exact=True).count()==1
        page.get_by_role('button',name='Disconnect',exact=True).click()
        page.get_by_text('Repository disconnected from this preview.').wait_for()
        assert page.get_by_text('fixture-owner/sample',exact=True).count()==0
        page.get_by_role('button',name='Sign out',exact=True).click()
        page.get_by_role('link',name='Sign in with GitHub').wait_for()
        assert not errors,errors
        browser.close()
    print(json.dumps({'responsive_widths':4,'configured_and_unconfigured_views':'passed','disconnect_logout_fixture':'passed','javascript_errors':0}))

if __name__=='__main__':main()
