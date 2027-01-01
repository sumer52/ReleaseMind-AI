"""Session + repository-access security regressions.

GitHub is faked at the GitHubApp boundary; no network, no real credentials.
Operator token and GitHub session must stay separate, installations must
never be stolen, and public installation stays blocked until allowlisted.
"""
import hashlib, hmac, json, time
import pytest
from fastapi.testclient import TestClient
from backend.app import platform as platform_mod
from backend.app.config import Settings
from backend.app.main import make_app
from backend.app.github_app import sign_state, verify_state, session_token, read_session
from backend.app.models import Database, User, Installation, UserInstallation, AuthSession, ConnectedRepo, Deployment

SECRET = 's' * 40
OPERATOR = 'o' * 40
CSRF = {'X-ShipGuard-Request': '1'}


class FakeGitHubApp:
    """One shared org installation (id 99) visible to both fake users."""
    users = {'code-owner': {'id': 1, 'login': 'owner'}, 'code-other': {'id': 2, 'login': 'other'}}
    repos = [{'full_name': 'owner/app', 'private': True}]

    def __init__(self, settings): self.s = settings
    @property
    def configured(self): return self.s.github_app_configured
    def oauth_url(self, state): return 'https://github.example/login?state=' + state
    def install_url(self): return 'https://github.example/apps/shipguard/installations/new'
    def exchange_code(self, code): return code
    def user(self, token): return self.users[token]
    def user_installations(self, token): return [{'id': 99, 'account': {'login': 'owner'}}]
    def installation_repos(self, iid): return list(type(self).repos)


def make_client(monkeypatch, allowed=('owner',), **over):
    monkeypatch.setattr(platform_mod, 'GitHubApp', FakeGitHubApp)
    FakeGitHubApp.repos = [{'full_name': 'owner/app', 'private': True}]
    kw = dict(mode='demo', database_url='sqlite:///:memory:', access_token=OPERATOR,
              session_secret=SECRET, github_app_id='123', github_app_slug='shipguard',
              github_client_id='cid', github_client_secret='c' * 40,
              github_private_key='-----BEGIN PRIVATE KEY-----\nx\n-----END PRIVATE KEY-----',
              github_app_webhook_secret='w' * 40, webhook_secret='legacy-' + 'l' * 30,
              github_allowed_logins=allowed, repos=('owner/app',))
    kw.update(over)
    db = Database(kw['database_url'])
    app = make_app(Settings(**kw), db=db)
    return TestClient(app, raise_server_exceptions=False, base_url='https://testserver'), db


def sign_in(client, code='code-owner'):
    r = client.get('/api/auth/github/start', follow_redirects=False)
    assert r.status_code in (302, 307)
    state = r.headers['location'].split('state=')[1]
    r = client.get('/api/auth/github/callback', params={'code': code, 'state': state},
                   follow_redirects=False)
    assert r.status_code in (302, 307), r.text
    return r


# --- token typing / expiry -------------------------------------------------
def test_state_and_session_not_interchangeable():
    st = sign_state(SECRET, {'iat': int(time.time()), 'nonce': 'n'})
    tok = session_token(SECRET, '1', 'owner')
    assert verify_state(SECRET, st) and read_session(SECRET, tok)
    assert read_session(SECRET, st) is None
    assert verify_state(SECRET, tok) is None

def test_future_and_expired_tokens_rejected():
    future = sign_state(SECRET, {'iat': int(time.time()) + 3600, 'nonce': 'n'})
    assert verify_state(SECRET, future) is None
    old = sign_state(SECRET, {'iat': int(time.time()) - 3600, 'nonce': 'n'})
    assert verify_state(SECRET, old) is None

def test_weak_or_reused_session_secret_not_configured(monkeypatch):
    c, _ = make_client(monkeypatch, session_secret='short')
    assert c.get('/api/auth/github/start').status_code == 503
    c, _ = make_client(monkeypatch, session_secret=OPERATOR)
    assert c.get('/api/auth/github/start').status_code == 503

# --- sign-in flow ----------------------------------------------------------
def test_callback_requires_browser_bound_state(monkeypatch):
    c, _ = make_client(monkeypatch)
    r = c.get('/api/auth/github/start', follow_redirects=False)
    state = r.headers['location'].split('state=')[1]
    other = TestClient(c.app, raise_server_exceptions=False, base_url='https://testserver')  # no nonce cookie
    r = other.get('/api/auth/github/callback', params={'code': 'code-owner', 'state': state},
                  follow_redirects=False)
    assert r.status_code == 400

def test_sign_in_sets_httponly_session_and_me(monkeypatch):
    c, _ = make_client(monkeypatch)
    r = sign_in(c)
    assert 'httponly' in r.headers['set-cookie'].lower()
    me = c.get('/api/auth/me').json()
    assert me['signed_in'] and me['login'] == 'owner' and me['installation_allowed']

def test_logout_revokes_server_session(monkeypatch):
    c, _ = make_client(monkeypatch)
    sign_in(c)
    tok = c.cookies.get('sg_session')
    assert c.post('/api/auth/logout').status_code == 403  # CSRF header required
    assert c.post('/api/auth/logout', headers=CSRF).status_code == 200
    c.cookies.set('sg_session', tok)  # replaying the old cookie must fail
    assert c.get('/api/auth/me').json()['signed_in'] is False

def test_forged_session_cookie_rejected(monkeypatch):
    c, _ = make_client(monkeypatch)
    c.cookies.set('sg_session', session_token(SECRET, '1', 'owner'))  # signed but no server row
    assert c.get('/api/auth/me').json()['signed_in'] is False

# --- public installation blocked -------------------------------------------
def test_install_url_not_exposed_anonymously(monkeypatch):
    c, _ = make_client(monkeypatch)
    me = c.get('/api/auth/me').json()
    assert me['install_url'] is None and me['installation_allowed'] is False
    assert c.get('/api/github/install-url').status_code == 401

def test_non_allowlisted_user_cannot_install_or_sync(monkeypatch):
    c, _ = make_client(monkeypatch, allowed=('owner', 'other'))
    sign_in(c, 'code-other')
    assert c.get('/api/auth/me').json()['installation_allowed'] is True
    c2, _ = make_client(monkeypatch, allowed=('owner',))
    sign_in(c2, 'code-other')
    assert c2.get('/api/auth/me').json()['install_url'] is None
    assert c2.get('/api/github/install-url').status_code == 403
    assert c2.post('/api/github/sync', headers=CSRF).status_code == 403

def test_empty_allowlist_blocks_everyone(monkeypatch):
    c, _ = make_client(monkeypatch, allowed=())
    sign_in(c)
    assert c.get('/api/github/install-url').status_code == 403

# --- installation / repository isolation ------------------------------------
def test_installation_not_stolen_by_second_user(monkeypatch):
    c, db = make_client(monkeypatch, allowed=('owner', 'other'))
    sign_in(c, 'code-owner')
    assert c.post('/api/github/sync', headers=CSRF).status_code == 200
    c2 = TestClient(c.app, raise_server_exceptions=False, base_url='https://testserver')
    sign_in(c2, 'code-other')
    assert c2.post('/api/github/sync', headers=CSRF).status_code == 200
    with db.session() as s:
        assert s.get(Installation, '99').user_id == '1'  # not reassigned
        links = {(r.user_id, r.installation_id) for r in s.query(UserInstallation).all()}
        assert links == {('1', '99'), ('2', '99')}
    # owner still sees own repo after other's login + sync
    assert [r['full_name'] for r in c.get('/api/github/repositories').json()] == ['owner/app']

def test_sync_removes_revoked_repos_only_for_self(monkeypatch):
    c, db = make_client(monkeypatch, allowed=('owner', 'other'))
    sign_in(c); c.post('/api/github/sync', headers=CSRF)
    c2 = TestClient(c.app, raise_server_exceptions=False, base_url='https://testserver')
    sign_in(c2, 'code-other'); c2.post('/api/github/sync', headers=CSRF)
    FakeGitHubApp.repos = []  # GitHub access revoked
    out = c.post('/api/github/sync', headers=CSRF).json()
    assert out['removed'] == 1 and out['repositories'] == []
    assert len(c2.get('/api/github/repositories').json()) == 1  # untouched

def test_disconnect_other_users_repo_404_and_csrf(monkeypatch):
    c, db = make_client(monkeypatch)
    sign_in(c); c.post('/api/github/sync', headers=CSRF)
    assert c.post('/api/github/repositories/owner/app/disconnect').status_code == 403
    c2 = TestClient(c.app, raise_server_exceptions=False, base_url='https://testserver')
    sign_in(c2, 'code-other')
    assert c2.post('/api/github/repositories/owner/app/disconnect', headers=CSRF).status_code == 404
    assert c.post('/api/github/repositories/owner/app/disconnect', headers=CSRF).status_code == 200

def test_operator_token_does_not_grant_github_repos(monkeypatch):
    c, _ = make_client(monkeypatch)
    h = {'Authorization': 'Bearer ' + OPERATOR}
    assert c.get('/api/github/repositories', headers=h).status_code == 401
    assert c.post('/api/github/sync', headers={**h, **CSRF}).status_code == 401

def test_github_session_does_not_grant_operator_dashboard(monkeypatch):
    c, _ = make_client(monkeypatch)
    sign_in(c)
    assert c.get('/api/dashboard').status_code == 401
    assert c.get('/api/audit').status_code == 401
    assert c.post('/api/rollback/approve', json={'repository': 'owner/app', 'action': 'rollback', 'confirmed': True}).status_code == 401
    assert c.get('/api/dashboard', headers={'Authorization': 'Bearer ' + OPERATOR}).status_code == 200

# --- scoped data -------------------------------------------------------------
def seed_deployments(db):
    with db.session() as s:
        s.add(Deployment(id='d1', repository='owner/app', provider='vercel', status='success'))
        s.add(Deployment(id='d2', repository='victim/secret', provider='vercel', status='failure'))
        s.commit()

def test_deployments_scoped_for_user_and_operator(monkeypatch):
    c, db = make_client(monkeypatch); seed_deployments(db)
    assert c.get('/api/deployments').status_code == 401
    sign_in(c); c.post('/api/github/sync', headers=CSRF)
    assert [d['repository'] for d in c.get('/api/deployments').json()] == ['owner/app']
    assert c.get('/api/deployments', params={'repository': 'victim/secret'}).status_code == 403
    h = {'Authorization': 'Bearer ' + OPERATOR}
    assert [d['repository'] for d in c.get('/api/deployments', headers=h).json()] == ['owner/app']
    assert c.get('/api/deployments', params={'repository': 'victim/secret'}, headers=h).status_code == 403

def test_metrics_and_risk_scoped(monkeypatch):
    c, db = make_client(monkeypatch); seed_deployments(db)
    sign_in(c); c.post('/api/github/sync', headers=CSRF)
    m = c.get('/api/metrics').json()
    assert m['success_rate'] == 100.0  # victim failure not counted
    assert c.get('/api/metrics', params={'repository': 'victim/secret'}).status_code == 403
    assert c.post('/api/risk/assess', json={'repository': 'victim/secret', 'changes': []}).status_code == 403
    assert c.post('/api/risk/assess', json={'repository': 'owner/app', 'changes': []}).status_code == 200
    anon = TestClient(c.app, raise_server_exceptions=False, base_url='https://testserver')
    assert anon.post('/api/risk/assess', json={'changes': []}).status_code == 401

# --- App webhook separation ---------------------------------------------------
def signed(body, secret):
    return 'sha256=' + hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()

def test_app_webhook_uses_only_app_secret(monkeypatch):
    c, db = make_client(monkeypatch)
    sign_in(c); c.post('/api/github/sync', headers=CSRF)
    body = json.dumps({'action': 'deleted', 'installation': {'id': 99}}).encode()
    h = {'X-GitHub-Event': 'installation', 'X-GitHub-Delivery': 'del-1', 'Content-Type': 'application/json'}
    # legacy secret must NOT work on the App webhook (and is never overwritten)
    r = c.post('/api/github/app-webhook', content=body, headers={**h, 'X-Hub-Signature-256': signed(body, 'legacy-' + 'l' * 30)})
    assert r.status_code == 403
    r = c.post('/api/github/app-webhook', content=body, headers={**h, 'X-Hub-Signature-256': signed(body, 'w' * 40)})
    assert r.status_code == 202
    assert c.get('/api/github/repositories').json() == []  # access removed
    r = c.post('/api/github/app-webhook', content=body, headers={**h, 'X-Hub-Signature-256': signed(body, 'w' * 40)})
    assert r.json().get('duplicate') is True

def test_app_webhook_repositories_removed(monkeypatch):
    c, db = make_client(monkeypatch)
    sign_in(c); c.post('/api/github/sync', headers=CSRF)
    body = json.dumps({'action': 'removed', 'installation': {'id': 99},
                       'repositories_removed': [{'full_name': 'owner/app'}]}).encode()
    h = {'X-GitHub-Event': 'installation_repositories', 'X-GitHub-Delivery': 'del-2',
         'Content-Type': 'application/json', 'X-Hub-Signature-256': signed(body, 'w' * 40)}
    assert c.post('/api/github/app-webhook', content=body, headers=h).status_code == 202
    assert c.get('/api/github/repositories').json() == []
