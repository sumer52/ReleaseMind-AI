"""Production-readiness regressions (audit 2027-01-02).

Covers: OAuth callback host (cookie domain), rate-limiter budget ownership,
body-size cap, security headers, webhook signature spellings and malformed
payloads, deployment-sync allowlist filtering, dashboard readiness formula,
and GitHub App webhook-secret config validation. No network, no real secrets.
"""
import hashlib, hmac, json
from urllib.parse import parse_qs, urlparse

import pytest
from fastapi.testclient import TestClient

from backend.app.config import Settings
from backend.app.github_app import GitHubApp
from backend.app.main import make_app
from backend.app.models import Analysis, Database, Deployment, Run
from backend.app.security import verify_signature

OPERATOR = 'o' * 40


def make_client(**over):
    kw = dict(mode='demo', database_url='sqlite:///:memory:', access_token=OPERATOR,
              session_secret='s' * 40, repos=('owner/app',))
    kw.update(over)
    db = Database(kw['database_url'])
    return TestClient(make_app(Settings(**kw), db=db), raise_server_exceptions=False), db


def sign(body, secret, prefix=True):
    digest = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    return ('sha256=' + digest) if prefix else digest


# --- OAuth callback must return to the frontend host (cookie domain) -------
def test_oauth_callback_uses_frontend_host():
    s = Settings(mode='demo', frontend_url='https://shipguard-ai-sumer.vercel.app',
                 backend_url='https://releasemind-ai-api.onrender.com',
                 github_client_id='cid')
    url = GitHubApp(s).oauth_url('state123')
    qs = parse_qs(urlparse(url).query)
    assert qs['redirect_uri'] == ['https://shipguard-ai-sumer.vercel.app/api/auth/github/callback']
    assert qs['state'] == ['state123']


# --- Rate limiter: anonymous floods cannot exhaust the operator budget -----
def test_anonymous_expensive_flood_does_not_lock_out_operator():
    c, _ = make_client()
    for _ in range(25):
        assert c.post('/api/risk/assess', json={'changes': []}).status_code == 401
    r = c.post('/api/risk/assess', json={'changes': []},
               headers={'Authorization': 'Bearer ' + OPERATOR})
    assert r.status_code == 200


def test_authenticated_expensive_requests_still_limited():
    c, _ = make_client()
    h = {'Authorization': 'Bearer ' + OPERATOR}
    codes = [c.post('/api/risk/assess', json={'changes': []}, headers=h).status_code
             for _ in range(21)]
    assert codes[:20] == [200] * 20 and codes[20] == 429


def test_oversized_body_rejected_before_parsing():
    c, _ = make_client()
    r = c.post('/api/risk/assess', content=b'x' * 600_001,
               headers={'Authorization': 'Bearer ' + OPERATOR,
                        'Content-Type': 'application/json'})
    assert r.status_code == 413


def test_security_headers_present():
    c, _ = make_client()
    r = c.get('/health')
    assert r.headers['strict-transport-security'].startswith('max-age=')
    assert "default-src 'none'" in r.headers['content-security-policy']
    assert r.json()['database'] == 'ok'


# --- Webhook signatures and malformed payloads ------------------------------
def test_verify_signature_accepts_bare_hex_and_prefixed():
    body = b'{"a":1}'
    assert verify_signature('secret', body, sign(body, 'secret'))
    assert verify_signature('secret', body, sign(body, 'secret', prefix=False))
    assert not verify_signature('secret', body, 'sha256=nope')
    assert not verify_signature('secret', body, '')


def test_vercel_webhook_bare_signature_and_allowlist():
    c, db = make_client(vercel_webhook_secret='v' * 40)
    payload = {'type': 'deployment.ready',
               'payload': {'target': 'production',
                           'deployment': {'id': 'd1', 'url': 'x.vercel.app',
                                          'meta': {'githubOrg': 'owner', 'githubRepo': 'app',
                                                   'githubCommitSha': 'abc1234'}},
                           'project': {'name': 'shipguard'}}}
    body = json.dumps(payload).encode()
    r = c.post('/api/webhooks/vercel', content=body,
               headers={'X-Vercel-Signature': sign(body, 'v' * 40, prefix=False),
                        'Content-Type': 'application/json'})
    assert r.status_code == 202 and r.json()['accepted']
    with db.session() as s:
        row = s.get(Deployment, 'vercel:d1')
        assert row is not None and row.repository == 'owner/app' and row.status == 'success'
    # Non-allowlisted repository is acknowledged but not recorded.
    payload['payload']['deployment']['id'] = 'd2'
    payload['payload']['deployment']['meta']['githubOrg'] = 'victim'
    body = json.dumps(payload).encode()
    r = c.post('/api/webhooks/vercel', content=body,
               headers={'X-Vercel-Signature': sign(body, 'v' * 40, prefix=False),
                        'Content-Type': 'application/json'})
    assert r.status_code == 202 and r.json().get('ignored') is True
    with db.session() as s:
        assert s.get(Deployment, 'vercel:d2') is None


def test_webhook_malformed_json_is_400_not_500():
    c, _ = make_client(vercel_webhook_secret='v' * 40, render_webhook_secret='r' * 40)
    for path, header, secret in [('/api/webhooks/vercel', 'X-Vercel-Signature', 'v' * 40),
                                 ('/api/webhooks/render', 'X-Render-Signature', 'r' * 40)]:
        body = b'not json'
        r = c.post(path, content=body,
                   headers={header: sign(body, secret, prefix=False),
                            'Content-Type': 'application/json'})
        assert r.status_code == 400, path
        body = b'[1,2,3]'  # valid JSON, wrong shape
        r = c.post(path, content=body,
                   headers={header: sign(body, secret, prefix=False),
                            'Content-Type': 'application/json'})
        assert r.status_code == 400, path


def test_render_webhook_acknowledges_without_inventing_row():
    c, db = make_client(render_webhook_secret='r' * 40)
    body = json.dumps({'id': 'evt1', 'type': 'deploy_ended'}).encode()
    r = c.post('/api/webhooks/render', content=body,
               headers={'X-Render-Signature': sign(body, 'r' * 40, prefix=False),
                        'Content-Type': 'application/json'})
    assert r.status_code == 202 and r.json().get('ignored') is True
    with db.session() as s:
        assert s.query(Deployment).count() == 0


# --- Dashboard readiness formula ---------------------------------------------
def test_dashboard_readiness_score_formula():
    c, db = make_client()
    with db.session() as s:
        for i, level in enumerate(['low'] * 8 + ['high'] * 2):
            s.add(Analysis(id=f'a{i}', repository='owner/app', environment='ci',
                           phase='preflight', title='t', context={},
                           result={'risk': {'level': level}}))
        for i in range(10):
            s.add(Run(id=f'r{i}', repository='owner/app', commit_sha='x',
                      name='CI', status='success' if i < 5 else 'failure',
                      source='github'))
        s.commit()
    d = c.get('/api/dashboard', headers={'Authorization': 'Bearer ' + OPERATOR}).json()
    # 60% * (1 - 2/10) + 40% * (5/10) = 0.48 + 0.20 = 68
    assert d['readiness']['score'] == 68
    assert d['counts']['analyses'] == 10 and d['counts']['passed'] == 5


def test_analyses_repository_filter_case_insensitive():
    c, db = make_client()
    with db.session() as s:
        s.add(Analysis(id='a1', repository='owner/app', environment='ci',
                       phase='preflight', title='t', context={},
                       result={'risk': {'level': 'low'}}))
        s.commit()
    r = c.get('/api/analyses', params={'repository': 'Owner/App'},
              headers={'Authorization': 'Bearer ' + OPERATOR})
    assert r.status_code == 200 and len(r.json()) == 1


# --- Config validation ---------------------------------------------------------
def live_settings(**over):
    kw = dict(mode='live', access_token='a' * 40, hindsight_key='h', groq_key='g',
              repos=('owner/app',))
    kw.update(over)
    return Settings(**kw)


def test_app_webhook_secret_must_be_new_and_distinct():
    with pytest.raises(ValueError):
        live_settings(webhook_secret='legacy-' + 'l' * 30, github_token='t',
                      github_app_webhook_secret='legacy-' + 'l' * 30).validate()
    with pytest.raises(ValueError):
        live_settings(github_app_webhook_secret='short').validate()
    live_settings(github_app_webhook_secret='n' * 40).validate()  # distinct: ok


def test_anonymous_401s_do_not_block_api_but_token_guessing_is_capped():
    c, _ = make_client()
    # Signed-out checks return 401 without any Authorization header; they
    # must never fill the auth-failure budget.
    for _ in range(65):
        assert c.get('/api/github/repositories').status_code == 401
    assert c.get('/api/status', headers={'Authorization': 'Bearer ' + OPERATOR}).status_code == 200
    # Presenting wrong operator tokens is capped at 60/min.
    codes = [c.get('/api/status', headers={'Authorization': 'Bearer wrong'}).status_code
             for _ in range(65)]
    assert codes[:60] == [401] * 60 and codes[60:] == [429] * 5
    # The real operator token still works after the cap trips.
    assert c.get('/api/status', headers={'Authorization': 'Bearer ' + OPERATOR}).status_code == 200
