"""Owner-preview OAuth, grant and webhook regression tests. No live providers."""
import hashlib
import hmac
import json
import time
from urllib.parse import parse_qs,urlsplit

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from backend.app.config import Settings
from backend.app.github_app import GitHubApp,session_token
from backend.app.main import make_app
from backend.app.models import Database,User,Installation,ConnectedRepo,OAuthState
from backend.app.integrations import IntegrationError

ORIGIN='https://shipguard-preview.example'
STATE='__Host-sg_oauth_state'
SESSION='__Host-sg_session'
OWNER='1001'
OTHER='2002'

def configured(**overrides):
    args=dict(mode='demo',database_url='sqlite:///:memory:',access_token='o'*40,
        github_app_enabled=True,github_app_owner_id=OWNER,github_app_id='42',
        github_app_slug='shipguard-private-beta',github_client_id='fixture-client',
        github_client_secret='fixture-secret',github_private_key='fixture-key',
        session_secret='s'*40,github_app_webhook_secret='w'*40,webhook_secret='l'*40,
        frontend_url=ORIGIN,controlled_demo=False)
    args.update(overrides)
    return Settings(**args)

@pytest.fixture
def preview(monkeypatch):
    settings=configured()
    db=Database(settings.database_url)
    data={'user':{'id':1001,'login':'octo'},
          'insts':[{'id':123,'account':{'id':1001,'login':'octo','type':'User'}},
                   {'id':456,'account':{'id':2002,'login':'other','type':'Organization'}}],
          'repos':[{'full_name':'octo/app','private':True},{'full_name':'octo/docs','private':False}],
          'calls':[]}
    def user_repos(self,token,iid):
        data['calls'].append(iid)
        assert iid=='123'
        return data['repos']
    monkeypatch.setattr(GitHubApp,'exchange_code',lambda self,code:'mock-user-token')
    monkeypatch.setattr(GitHubApp,'user',lambda self,token:data['user'])
    monkeypatch.setattr(GitHubApp,'user_installations',lambda self,token:data['insts'])
    monkeypatch.setattr(GitHubApp,'user_installation_repositories',user_repos)
    monkeypatch.setattr(GitHubApp,'installation_repos',lambda *a:pytest.fail('app token used'))
    with TestClient(make_app(settings,db=db),base_url=ORIGIN) as c:
        yield c,db,data,settings

def start(c):
    r=c.get('/api/auth/github/start',follow_redirects=False)
    assert r.status_code==307
    q=parse_qs(urlsplit(r.headers['location']).query)
    assert q['redirect_uri']==[ORIGIN+'/api/auth/github/callback']
    assert 'Secure' in r.headers['set-cookie'] and 'HttpOnly' in r.headers['set-cookie']
    assert 'SameSite=lax' in r.headers['set-cookie']
    return q['state'][0]

def callback(c,st):
    return c.get('/api/auth/github/callback',params={'code':'fixture','state':st},follow_redirects=False)

def login(c):
    r=callback(c,start(c));assert r.status_code==307
    assert r.headers['location']==ORIGIN+'/#connect-github'
    assert c.cookies.get(SESSION)
    return r

def post(c,path):
    return c.post(path,headers={'Origin':ORIGIN})

def hook(c,settings,event,body,secret=None):
    body=json.dumps(body).encode()
    sig='sha256='+hmac.new((secret or settings.github_app_webhook_secret).encode(),body,hashlib.sha256).hexdigest()
    return c.post('/api/github/app/webhook',content=body,headers={'X-Hub-Signature-256':sig,'X-GitHub-Event':event})

def test_default_off_and_no_legacy_signed_session():
    s=configured(github_app_enabled=False)
    with TestClient(make_app(s),base_url=ORIGIN) as c:
        c.cookies.set('sg_session',session_token(s.session_secret,OWNER,'octo'))
        assert c.get('/api/auth/github/start').status_code==503
        assert c.get('/api/auth/me').json()['signed_in'] is False
        assert c.get('/api/github/repositories').status_code==401

@pytest.mark.parametrize('kw',[
    {'github_app_owner_id':''},{'session_secret':'weak'},
    {'github_app_webhook_secret':'l'*40},{'github_app_webhook_secret':'s'*40},
    {'frontend_url':'http://example.test'},{'frontend_url':'https://example.test/path'},{'github_client_secret':''},{'access_token':''}
])
def test_misconfiguration_rejected(kw):
    with pytest.raises(ValueError):configured(**kw).validate()

def test_state_requires_same_browser_and_single_use(preview):
    c,db,data,s=preview
    st=start(c)
    c.cookies.delete(STATE)
    assert callback(c,st).status_code==400
    c.cookies.set(STATE,st)
    assert callback(c,st).status_code==307
    c.cookies.set(STATE,st)
    assert callback(c,st).status_code==400

def test_expired_state(preview):
    c,db,data,s=preview
    st=start(c)
    with db.session() as tx:
        row=tx.scalar(select(OAuthState));row.expires_at=int(time.time())-1;tx.commit()
    assert callback(c,st).status_code==400

def test_other_user_denied_before_discovery(preview):
    c,db,data,s=preview
    data['user']={'id':2002,'login':'other'}
    assert callback(c,start(c)).status_code==403
    assert data['calls']==[]
    assert c.get('/api/github/repositories').status_code==401

def test_verified_owner_grants_only_and_operator_routes_separate(preview):
    c,db,data,s=preview
    with db.session() as tx:
        tx.add(User(id=OTHER,github_login='other'))
        tx.add(ConnectedRepo(id=OTHER+':other/private',user_id=OTHER,
             installation_id='456',full_name='other/private',private=1));tx.commit()
    login(c)
    assert data['calls']==['123']
    assert [r['full_name'] for r in c.get('/api/github/repositories').json()]==['octo/app','octo/docs']
    assert c.get('/api/dashboard').status_code==401
    assert c.get('/api/metrics').status_code==401
    assert post(c,'/api/github/repositories/other/private/disconnect').status_code==404

def test_installation_never_reassigned(preview):
    c,db,data,s=preview
    with db.session() as tx:
        tx.add(Installation(id='123',user_id=OTHER,account_login='other'));tx.commit()
    assert callback(c,start(c)).status_code==403
    with db.session() as tx:assert tx.get(Installation,'123').user_id==OTHER

def test_reauthorization_reconciles_grants_and_preserves_disconnect(preview):
    c,db,data,s=preview
    login(c)
    assert c.post('/api/github/repositories/octo/app/disconnect').status_code==403
    assert post(c,'/api/github/repositories/octo/app/disconnect').status_code==200
    assert post(c,'/api/github/sync').json()=={'reauthorize':True,'url':'/api/auth/github/start'}
    data['repos']=[{'full_name':'octo/app','private':True},{'full_name':'octo/new','private':False}]
    login(c)
    assert [r['full_name'] for r in c.get('/api/github/repositories').json()]==['octo/new']
    with db.session() as tx:assert tx.get(ConnectedRepo,OWNER+':octo/docs') is None

def test_failed_grant_fetch_does_not_commit_empty_list(preview,monkeypatch):
    c,db,data,s=preview
    login(c)
    def fail(*a):raise IntegrationError('fixture')
    monkeypatch.setattr(GitHubApp,'user_installation_repositories',fail)
    assert callback(c,start(c)).status_code==502
    assert len(c.get('/api/github/repositories').json())==2

def test_logout_revokes_server_session(preview):
    c,db,data,s=preview;login(c)
    raw=c.cookies.get(SESSION)
    assert c.post('/api/auth/logout',headers={'Origin':'https://evil.example'}).status_code==403
    assert post(c,'/api/auth/logout').status_code==200
    c.cookies.set(SESSION,raw)
    assert c.get('/api/github/repositories').status_code==401

def test_app_webhook_different_secret_and_revocations(preview):
    c,db,data,s=preview;login(c)
    p={'action':'removed','installation':{'id':123,'account':{'id':1001,'type':'User'}},
       'repositories_removed':[{'full_name':'octo/app'}]}
    assert hook(c,s,'installation_repositories',p,secret=s.webhook_secret).status_code==403
    assert len(c.get('/api/github/repositories').json())==2
    assert hook(c,s,'installation_repositories',p).status_code==202
    assert [r['full_name'] for r in c.get('/api/github/repositories').json()]==['octo/docs']
    assert hook(c,s,'push',{'repository':{'full_name':'octo/app'}}).json()['ignored']
    p['action']='suspend'
    assert hook(c,s,'installation',p).status_code==202
    assert c.get('/api/github/repositories').status_code==401

def test_app_install_event_never_grants_access(preview):
    c,db,data,s=preview
    p={'action':'created','installation':{'id':123,'account':{'id':1001,'type':'User'}},
       'repositories':[{'full_name':'octo/app'}]}
    assert hook(c,s,'installation',p).status_code==202
    with db.session() as tx:assert tx.get(Installation,'123') is None
