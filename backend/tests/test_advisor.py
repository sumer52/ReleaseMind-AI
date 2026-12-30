import pytest
from fastapi.testclient import TestClient
from backend.app.config import Settings
from backend.app.main import make_app

@pytest.fixture
def advisor_client():
    settings = Settings(mode='demo', database_url='sqlite:///:memory:', access_token='advisor-test', repos=('owner/repo','owner/other'), controlled_demo=True, webhook_secret='', github_token='')
    with TestClient(make_app(settings)) as client:
        yield client

def ask(client, question, repository='owner/repo', environment='staging', previous_question=''):
    return client.post('/api/advisor', headers={'Authorization':'Bearer advisor-test'}, json=dict(repository=repository,environment=environment,question=question,previous_question=previous_question))

def test_greeting_and_definition_no_cards(advisor_client):
    for question, intent in [('Hi','greeting'),('What is CI/CD?','definition')]:
        response = ask(advisor_client,question)
        assert response.status_code == 200
        assert response.json()['intent'] == intent
        assert response.json()['evidence'] == []
        assert response.json()['readiness'] is None

def test_auth_and_repository_scope(advisor_client):
    payload = dict(repository='owner/repo',environment='staging',question='Hi')
    assert advisor_client.post('/api/advisor',json=payload).status_code == 401
    assert ask(advisor_client,'Show risks','unauthorized/repo').status_code == 403

def test_risk_scope_and_readiness(advisor_client):
    headers = {'Authorization':'Bearer advisor-test'}
    res = advisor_client.post('/api/analyze',headers=headers,json={'repository':'owner/repo','environment':'staging','title':'Migration review','notes':'migration change'})
    assert res.status_code == 200
    record = res.json()
    answers = ask(advisor_client,'Show recent risks').json()
    assert answers['intent'] == 'risk'
    assert answers['evidence'][0]['id'] == record['id']
    assert ask(advisor_client,'Show recent risks','owner/other').json()['evidence'] == []
    assert ask(advisor_client,'Show recent risks',environment='production').json()['evidence'] == []
    assert ask(advisor_client,'Can we deploy?').json()['readiness'] == 'review_required'
    assert ask(advisor_client,'Can we deploy?',environment='production').json()['readiness'] == 'insufficient_evidence'
    assert ask(advisor_client,'Tell me more',previous_question='Show recent risks').json()['intent'] == 'risk'

def test_no_invented_incidents_or_workflows(advisor_client):
    assert ask(advisor_client,'Previous incidents').json()['evidence'] == []
    answer=ask(advisor_client,'Show workflow failures').json()
    assert answer['intent']=='workflow' and answer['evidence']==[]
    assert ask(advisor_client,'Tell me a joke').json()['intent']=='clarify'

def test_controlled_experience_provenance(advisor_client):
    headers={'Authorization':'Bearer advisor-test'}
    result=advisor_client.post('/api/demo/port/learn',headers=headers,json={})
    assert result.status_code==200
    record=ask(advisor_client,'Previous incidents','demo/releasemind').json()['evidence'][0]
    assert record['kind']=='experience' and 'controlled_test' in record['provenance']
    assert ask(advisor_client,'Previous incidents','demo/releasemind','production').json()['evidence']==[]
    answer=ask(advisor_client,'Show workflow failures','demo/releasemind').json()
    assert answer['evidence'] and all(x['status']=='failure' and x['environment'] is None for x in answer['evidence'])

def test_unsupported_payload_rejected(advisor_client):
    headers={'Authorization':'Bearer advisor-test'}
    assert advisor_client.post('/api/advisor',headers=headers,json={'repository':'owner/repo','environment':'staging','question':'Hi','evidence':[{'id':'invented'}]}).status_code==422
