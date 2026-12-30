import json
import pytest
from fastapi.testclient import TestClient
from backend.app.config import Settings
from backend.app.main import make_app
from backend.app.models import Database, Run, Experience

@pytest.fixture
def setup():
    settings=Settings(mode='demo',database_url='sqlite:///:memory:',access_token='test-advisor-token',repos=('owner/one','owner/two'),controlled_demo=False,github_token='',webhook_secret='')
    db=Database(settings.database_url)
    with TestClient(make_app(settings,db=db)) as client:
        client.headers.update({'Authorization':'Bearer test-advisor-token'})
        yield client,db

def chat(client,question,repo='owner/one',environment='staging',focus=None):
    return client.post('/api/advisor/chat',json={'question':question,'repository':repo,'environment':environment,'focus':focus})

def analyze(client,repo='owner/one',environment='staging',title='Update deployment runtime'):
    return client.post('/api/analyze',json={'repository':repo,'environment':environment,'title':title,'changes':[{'path':'Dockerfile','patch':'FROM python:3.12'}]}).json()

@pytest.mark.parametrize('question,intent',[
    ('Hi','greeting'),('Thanks!','acknowledgment'),('What is CI/CD?','concept'),
    ('What is a rollback?','concept'),('What is my latest risk?','analysis'),
    ('Can I deploy safely?','readiness'),('What failed?','workflow'),
    ('Show previous experiences','memory'),('Deploy now','action_boundary'),
    ('Can you deploy now?','action_boundary'),('What can you do?','help'),
    ('tell me something','clarify'),
])
def test_intents(setup,question,intent):
    c,_=setup
    response=chat(c,question)
    assert response.status_code==200,response.text
    assert response.json()['intent']==intent
    assert response.json()['evidence']==[]

def test_auth_and_validation(setup):
    c,_=setup
    body={'question':'latest risk','repository':'owner/one'}
    del c.headers['Authorization']
    assert c.post('/api/advisor/chat',json=body).status_code==401
    c.headers.update({'Authorization':'Bearer test-advisor-token'})
    assert chat(c,'latest risk',repo='private/no').status_code==403
    assert chat(c,' ').status_code==422
    assert chat(c,'x'*2001).status_code==422
    assert c.post('/api/advisor/chat',json={**body,'execute':True}).status_code==422

def test_analysis_and_context_are_scoped(setup):
    c,_=setup
    one=analyze(c,title='Staging runtime')
    analyze(c,repo='owner/two',title='Other repository secret assessment')
    analyze(c,environment='production',title='Other environment secret assessment')
    result=chat(c,'latest risk').json()
    assert result['focus']['id']==one['id']
    assert result['evidence'][0]['id']==one['id']
    assert 'Other repository' not in result['answer'] and 'Other environment' not in result['answer']
    continuation=chat(c,'Why is this relevant?',focus=result['focus']).json()
    assert continuation['intent']=='followup' and continuation['focus']==result['focus']
    assert 'Evidence quality' in continuation['answer']
    assert chat(c,'Why?',repo='owner/two',focus=result['focus']).status_code==404
    assert chat(c,'Why?',environment='production',focus=result['focus']).status_code==404
    assert chat(c,'What is the risk for owner/two?').json()['intent']=='scope'
    assert chat(c,'What is the risk in production?').json()['intent']=='scope'
    assert chat(c,'Can I deploy to production?').json()['intent']=='scope'

def test_no_false_readiness_and_no_mutation(setup):
    c,_=setup
    assert 'cannot infer' in chat(c,'Can I deploy safely?').json()['answer']
    report=analyze(c)
    before=c.get('/api/dashboard').json()['counts']
    answer=chat(c,'Can I deploy safely?').json()
    assert answer['focus']['id']==report['id']
    assert 'not a verified outcome' in answer['answer']
    assert 'human approval' in answer['answer']
    chat(c,'deploy now')
    assert c.get('/api/dashboard').json()['counts']==before

def test_verified_and_source_reported_experience(setup):
    c,db=setup
    with db.session() as s:
        for id,source,category in [('verified','developer_confirmed','migration'),('candidate','dataset_source_reported','network')]:
            s.add(Experience(id=id,repository='owner/one',environment='staging',source=source,category=category,outcome='resolved' if id=='verified' else 'source_reported',content={'title':category+' incident','attempted_action':'review prior checks','root_cause':'Recorded '+category+' finding','verification':'Observed passing CI'},sync_status='local'))
        s.add(Experience(id='different',repository='owner/two',environment='staging',source='developer_confirmed',category='migration',outcome='resolved',content={'title':'Other repository secret'},sync_status='local'))
        s.commit()
    a=chat(c,'previous migration experience').json()
    assert a['focus']['id']=='verified' and 'Historical action' in a['answer']
    b=chat(c,'previous network experience').json()
    assert b['focus']['id']=='candidate' and 'not been independently verified' in b['answer']
    assert 'review prior checks' not in b['answer']
    assert chat(c,'previous timeout experience').json()['evidence']==[]

def test_failure_filter_and_workflow_scope(setup):
    c,db=setup
    with db.session() as s:
        s.add_all([Run(id='one-failed',repository='owner/one',commit_sha='a'*40,name='Build failure',status='failure',source='github'),Run(id='one-passed',repository='owner/one',commit_sha='b'*40,name='Build passed',status='success',source='github'),Run(id='two-secret',repository='owner/two',commit_sha='c'*40,name='Other repo failure',status='failure',source='github')])
        s.commit()
    answer=chat(c,'What failed?').json()
    assert answer['focus']['id']=='one-failed'
    assert 'repository-scoped, not environment-specific' in answer['answer']
    assert 'Other repo failure' not in answer['answer']
    assert chat(c,'Why?',repo='owner/two',focus=answer['focus']).status_code==404

def test_missing_focus_and_secrets(setup):
    c,db=setup
    assert chat(c,'why',focus={'kind':'analysis','id':'not-found'}).status_code==404
    with db.session() as s:
        s.add(Experience(id='secret',repository='owner/one',environment='staging',source='developer_confirmed',category='configuration',outcome='resolved',content={'title':'Secret handling','root_cause':'GROQ_API_KEY=gsk_ABCDEFGHIJKLMNOPQRSTUVWXYZ123456789'},sync_status='local'))
        s.commit()
    reply=chat(c,'previous experience').json()
    assert 'ABCDEFGHIJKLMNOPQRSTUVWXYZ' not in json.dumps(reply)
    assert 'REDACTED' in reply['answer']
