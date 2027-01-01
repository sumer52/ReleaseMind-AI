import json,hmac,hashlib
import pytest,httpx
from fastapi.testclient import TestClient
from backend.app.config import Settings
from backend.app.models import Database
from backend.app.main import make_app
from backend.app.engine import Engine
from backend.app.schemas import AnalyzeRequest,Change
from backend.app.integrations import Hindsight,Groq,GitHub,IntegrationError
from backend.app.security import verify_signature,redact,sensitive_path
from backend.app.demo import CASES,CONTRACT,run_check,request

@pytest.fixture
def client():
 s=Settings(mode='demo',database_url='sqlite:///:memory:',access_token='',repos=('owner/repo','owner/other'),controlled_demo=True,webhook_secret='',github_token='')
 with TestClient(make_app(s)) as c:yield c

def test_health_and_empty(client):
 assert client.get('/health').json()['status']=='ok'
 assert client.get('/api/dashboard').json()['counts']['analyses']==0
 assert client.get('/api/status').json()['mode']=='demo'

def test_repo_scope(client):
 assert client.post('/api/analyze',json={'repository':'wrong/repo','title':'not allowed'}).status_code==403

def test_validation(client):
 assert client.post('/api/analyze',json={'title':'x'}).status_code==422

def test_secret_redaction(client):
 p={'title':'Review credential file','changes':[{'path':'.env','patch':'foo=topsecretvalue'},{'path':'example.py','patch':'GROQ_API_KEY=gsk_ABCDEFGHIJKLMNOPQRSTUVWXYZ123456789'}]}
 r=client.post('/api/analyze',json=p).json();serialized=json.dumps(r)
 assert 'topsecretvalue' not in serialized and 'ABCDEFGHIJKLMNOPQRSTUVWXYZ123456789' not in serialized

def test_demo_end_to_end(client):
 base=client.post('/api/demo/port/baseline',json={}).json();assert base['run']['status']=='failure'
 learn=client.post('/api/demo/port/learn',json={}).json();assert learn['passed_run']['status']=='success' and learn['experience']['sync_status']=='local'
 r=client.post('/api/demo/port/predict',json={}).json();assert r['candidate_run']['status']=='failure' and r['corrected_run']['status']=='success'
 assert r['with_memory']['result']['risk']['level']=='high' and r['with_memory']['result']['evidence']
 assert r['baseline']['result']['memory_provider']=='disabled'
 assert client.get('/api/dashboard').json()['counts']['verified_experiences']==1

@pytest.mark.parametrize('case',list(CASES))
def test_contract_runner_real_exit(case):
 c=CASES[case];bad=run_check({**CONTRACT,c['field']:c['repeat']});good=run_check(CONTRACT)
 assert bad['exit_code']==1 and not bad['passed'];assert good['exit_code']==0 and good['passed']

def test_scope_environment_and_repo(client):
 client.post('/api/demo/port/learn',json={})
 req=request('port',9091).model_dump()
 for changes in ({'repository':'owner/repo'},{'environment':'production'}):
  r=client.post('/api/analyze',json={**req,**changes}).json();assert r['result']['evidence']==[]

def test_feedback_requires_confirmed_and_dedup(client):
 a=client.post('/api/analyze',json={'title':'Test migration change','notes':'migration change'}).json()
 path=f'/api/analyses/{a["id"]}/feedback'
 p={'outcome':'resolved','root_cause':'Test issue','attempted_action':'Fixed configuration','verification':'CI test passed on a safe fixture','confirmed':False}
 assert client.post(path,json=p).status_code==422
 p['confirmed']=True;r=client.post(path,json=p).json();q=client.post(path,json=p).json();assert r['id']==q['id'] and r['source']=='developer_confirmed'
 assert len(client.get('/api/memories').json())==1

def test_dataset_ingestion_only_train(client):
 p={'repository':'demo/releasemind','environment':'staging','limit':6,'confirm':True}
 r=client.post('/api/dataset/import',json=p).json();assert r['selected']==6
 rows=client.get('/api/memories').json();assert len(rows)==6 and all(x['source']=='dataset_source_reported' for x in rows)
 client.post('/api/dataset/import',json=p);assert len(client.get('/api/memories').json())==6

def test_reflect(client):
 r=client.post('/api/reflect',json={}).json();assert r['provider']=='local_demo' and '0 stored' in r['text']

def test_auth_required():
 s=Settings(mode='demo',access_token='test-token',database_url='sqlite:///:memory:')
 with TestClient(make_app(s)) as c:
  assert c.get('/api/status').status_code==401
  assert c.get('/api/status',headers={'Authorization':'Bearer test-token'}).status_code==200

def test_live_fails_closed():
 with pytest.raises(ValueError):Settings(mode='live',access_token='',hindsight_key='',groq_key='',github_token='',webhook_secret='',repos=()).validate()

def test_signature():
 b=b'Hello, World!';secret="It's a Secret to Everybody";sig='sha256='+hmac.new(secret.encode(),b,hashlib.sha256).hexdigest()
 assert verify_signature(secret,b,sig);assert not verify_signature(secret,b+'!'.encode(),sig);assert not verify_signature('',b,sig)

def test_webhook_and_duplicate():
 s=Settings(mode='demo',database_url='sqlite:///:memory:',access_token='',repos=('owner/repo',),webhook_secret='test-secret',github_token='test-token')
 def provider(r):
  assert r.url.host=='api.github.com'
  return httpx.Response(200,json={'files':[{'filename':'Dockerfile','patch':'FROM python:3.12'}]})
 gh=GitHub(s,httpx.MockTransport(provider))
 with TestClient(make_app(s,github=gh)) as c:
  payload={'repository':{'full_name':'owner/repo'},'before':'a'*40,'after':'b'*40,'head_commit':{'message':'Update build'},'ref':'refs/heads/main'}
  b=json.dumps(payload).encode();sig='sha256='+hmac.new(s.webhook_secret.encode(),b,hashlib.sha256).hexdigest();h={'X-GitHub-Event':'push','X-GitHub-Delivery':'test-1','X-Hub-Signature-256':sig,'Content-Type':'application/json'}
  assert c.post('/api/github/webhook',content=b,headers={**h,'X-Hub-Signature-256':'sha256=nope'}).status_code==403
  assert c.post('/api/github/webhook',content=b,headers=h).status_code==202
  assert c.post('/api/github/webhook',content=b,headers=h).json()['duplicate']
  assert len(c.get('/api/analyses').json())==1
  assert c.get('/api/events').json()[0]['state']=='done'

def test_hindsight_contract_mock():
 seen=[]
 def provider(r):
  seen.append((r.method,r.url.path))
  if r.method=='GET':return httpx.Response(404,json={})
  if r.method=='PUT':return httpx.Response(200,json={'bank_id':'x'})
  if r.url.path.endswith('/memories'):assert json.loads(r.content)['items'][0]['document_id']=='record';return httpx.Response(200,json={'success':True})
  if r.url.path.endswith('/recall'):return httpx.Response(200,json={'results':[{'id':'memory1','text':'Prior failure'}]})
  if r.url.path.endswith('/reflect'):return httpx.Response(200,json={'text':'Summary'})
  return httpx.Response(400,json={})
 adapter=Hindsight(Settings(hindsight_key='test'),httpx.MockTransport(provider))
 assert adapter.bank('owner/repo','ci')!=adapter.bank('owner/repo','prod')
 assert adapter.bank('owner/repo','ci')!=adapter.bank('other/repo','ci')
 assert adapter.retain('owner/repo','ci','record',{'title':'failure'})['success']
 assert adapter.recall('owner/repo','ci','retry')[0]['id']=='memory1'
 assert adapter.reflect('owner/repo','ci','what')=='Summary'
 assert any(x[1].endswith('/config') for x in seen)

def test_groq_contract_filters_unknown_evidence():
 body={'level':'high','category':'runtime','summary':'Possible issue','affected_files':[],'checks':[],'recommendation':'Review tests','evidence_ids':['real','fake'],'evidence_quality':'verified','limitation':'Hypothesis'}
 def provider(r):
  assert r.url.path=='/openai/v1/chat/completions';return httpx.Response(200,json={'choices':[{'message':{'content':json.dumps(body)}}]})
 model=Groq(Settings(groq_key='test'),httpx.MockTransport(provider));risk=model.analyze({'title':'test'},[{'id':'real','text':'previous'}],[])
 assert risk.evidence_ids==['real'] and risk.evidence_quality=='historical'

def test_provider_failure_is_not_fabricated():
 provider=lambda r:httpx.Response(401,json={'secret':'do not expose'})
 adapter=Hindsight(Settings(hindsight_key='test'),httpx.MockTransport(provider))
 with pytest.raises(IntegrationError,match='HTTP 401'):adapter.recall('owner/repo','ci','test')

def test_memory_correction_updates_record_and_audit(client):
 e=client.post('/api/demo/port/learn',json={}).json()['experience']
 body={'root_cause':'Updated deployment contract','attempted_action':'Review new listener rule','verification':'New controlled check passed after reviewed change','reason':'Service contract was updated after verification','outcome':'resolved','confirmed':True}
 r=client.post(f'/api/memories/{e["id"]}/correct',json=body)
 assert r.status_code==200 and r.json()['id']==e['id']
 assert r.json()['content']['root_cause']==body['root_cause']
 assert r.json()['content']['correction_history'][0]['root_cause']==e['content']['root_cause']
 assert 'constraint' not in r.json()['content']

def test_persistence_across_restart(tmp_path):
 url='sqlite:///'+str(tmp_path/'persist.db')
 cfg=Settings(mode='demo',database_url=url,access_token='',controlled_demo=True)
 with TestClient(make_app(cfg)) as c:
  assert c.post('/api/demo/health/learn',json={}).status_code==200
 with TestClient(make_app(cfg)) as c:
  res=c.post('/api/analyze',json=request('health','/new-health').model_dump()).json()
  assert res['result']['evidence'] and res['result']['risk']['level']=='high'

def test_repository_activity(client):
    r=client.get('/api/repositories').json()
    assert {x['repository'] for x in r}=={'owner/repo','owner/other','demo/releasemind'}
    client.post('/api/demo/port/learn',json={})
    demo=next(x for x in client.get('/api/repositories').json() if x['controlled_demo'])
    assert demo['runs']>0 and demo['memories']==1
    assert next(x for x in client.get('/api/repositories').json() if x['repository']=='owner/repo')['runs']==0

def test_separate_signed_ci_outcome_and_run_deduplication():
    s=Settings(mode='demo',database_url='sqlite:///:memory:',access_token='',repos=('owner/repo',),webhook_secret='test-github-secret',outcome_webhook_secret='test-outcome-secret',github_token='test-token')
    gh=GitHub(s,httpx.MockTransport(lambda r:httpx.Response(200,json={'jobs':[]})))
    b=json.dumps({'repository':{'full_name':'owner/repo'},'action':'completed','workflow_run':{'id':314,'run_attempt':1,'head_sha':'a'*40,'conclusion':'success','name':'contract','html_url':'https://github.com/owner/repo/actions/runs/314'}}).encode()
    def headers(secret,delivery='test-abc',event='workflow_run'):
        return {'X-Hub-Signature-256':'sha256='+hmac.new(secret.encode(),b,hashlib.sha256).hexdigest(),'X-GitHub-Event':event,'X-GitHub-Delivery':delivery}
    with TestClient(make_app(s,github=gh)) as c:
        assert c.post('/api/v1/outcomes/ci',content=b,headers=headers(s.webhook_secret)).status_code==403
        assert c.post('/api/v1/outcomes/ci',content=b,headers=headers(s.outcome_webhook_secret,event='push')).status_code==400
        assert c.post('/api/v1/outcomes/ci',content=b,headers=headers(s.outcome_webhook_secret)).status_code==202
        assert c.post('/api/v1/outcomes/ci',content=b,headers=headers(s.outcome_webhook_secret)).json()['duplicate']
        assert c.post('/api/v1/webhooks/github',content=b,headers=headers(s.webhook_secret,'test-def')).status_code==202
        runs=c.get('/api/runs').json()
        assert len(runs)==1 and runs[0]['status']=='success'
        assert runs[0]['details']['root_cause_verified'] is False
        assert c.get('/api/memories').json()==[] # outcome alone is not a verified fix

def test_paired_comparison(client):
    client.post('/api/demo/port/learn',json={})
    p=request('port',9090).model_dump()
    res=client.post('/api/analyze/compare',json=p)
    assert res.status_code==200
    data=res.json()
    assert data['without_memory']['result']['memory_provider']=='disabled'
    assert data['without_memory']['result']['evidence']==[]
    assert data['with_memory']['result']['evidence']
    assert data['with_memory']['result']['risk']['level']=='high'
    assert data['without_memory']['context']['changes']==data['with_memory']['context']['changes']
    assert data['without_memory']['result']['reasoning_provider']==data['with_memory']['result']['reasoning_provider']

def test_strict_upstream_json_adapter():
    from backend.app.integrations import decode_model_json
    assert decode_model_json('{"a": 1}')=={"a":1}
    assert decode_model_json('```json\n{"a": 2}\n```')=={"a":2}
    for value in ('intro {"a":1}','{"a":1,}','["a"]','',None):
        with pytest.raises((ValueError,TypeError)):decode_model_json(value)

def test_feedback_linked_observed_run(client):
    lab=client.post('/api/demo/port/learn',json={}).json()
    a=client.post('/api/analyze',json={'title':'Listener contract update','repository':'demo/releasemind'}).json()
    path=f'/api/analyses/{a["id"]}/feedback'
    p={'outcome':'resolved','root_cause':'Listener mismatch','attempted_action':'Correct port','verification':'Controlled test returned zero','confirmed':True}
    assert client.post(path,json={**p,'observed_run_id':lab['failed_run']['id']}).status_code==422
    assert client.post(path,json={**p,'observed_run_id':'does-not-exist'}).status_code==422
    result=client.post(path,json={**p,'observed_run_id':lab['passed_run']['id']})
    assert result.status_code==200
    e=result.json()
    assert e['content']['verification_type']=='developer_attested_with_observed_run'
    assert e['content']['observed_run']['status']=='success'
    other=client.post('/api/analyze',json={'title':'Other repo','repository':'owner/repo'}).json()
    assert client.post(f'/api/analyses/{other["id"]}/feedback',json={**p,'observed_run_id':lab['passed_run']['id']}).status_code==422

def test_stitch_repository_details_filtered(client):
    for repo in ('owner/repo','owner/other'):
        r=client.post('/api/analyze',json={'repository':repo,'title':'Inspect a deployment change'})
        assert r.status_code==200
    rows=client.get('/api/analyses',params={'repository':'owner/repo'}).json()
    assert len(rows)==1 and rows[0]['repository']=='owner/repo'
    assert client.get('/api/analyses/'+rows[0]['id']).json()['id']==rows[0]['id']
    assert client.get('/api/runs',params={'repository':'not/allowed'}).status_code==403
    assert client.get('/api/analyses',params={'repository':'not/allowed'}).status_code==403

def test_live_lab_without_github():
    s=Settings(mode='live',access_token='x'*40,hindsight_key='test',groq_key='test',
               github_token='',webhook_secret='',outcome_webhook_secret='',repos=(),controlled_demo=True)
    s.validate()
    assert s.authorized_repos==('demo/releasemind',)
    with pytest.raises(ValueError):
        Settings(mode='live',access_token='x'*40,hindsight_key='test',groq_key='test',
                 github_token='test',webhook_secret='',repos=(),controlled_demo=True).validate()

def test_demo_status_and_degraded_reasoning(client):
    s=client.get('/api/status').json()
    assert not s['providers']['groq']['active']
    assert not s['providers']['hindsight']['active']
    r=client.post('/api/analyze',json={'title':'Inspect a deployment change'}).json()
    assert r['result']['degraded'] is True


def test_shipguard_cors_alias(monkeypatch):
    monkeypatch.setenv('CORS_ORIGINS', 'https://releasemind-ai.vercel.app')
    cfg = Settings(mode='demo', database_url='sqlite:///:memory:', access_token='')
    with TestClient(make_app(cfg)) as c:
        for origin in ('https://releasemind-ai.vercel.app', 'https://shipguard-ai-sumer.vercel.app'):
            result = c.options('/api/status', headers={'Origin': origin, 'Access-Control-Request-Method': 'GET', 'Access-Control-Request-Headers': 'authorization,content-type'})
            assert result.status_code == 200
            assert result.headers['access-control-allow-origin'] == origin
        result = c.options('/api/status', headers={'Origin': 'https://example.org', 'Access-Control-Request-Method': 'GET'})
        assert result.status_code == 400
    monkeypatch.setenv('CORS_ORIGINS', 'http://localhost:5173')
    assert Settings().cors == ('http://localhost:5173',)

def test_public_demo_and_headers_and_auth_messages(client):
    r=client.get('/api/public/demo');assert r.status_code==200 and r.headers['x-content-type-options']=='nosniff'
    assert 'execution_requires_operator_token' in r.json()
