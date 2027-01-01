"""GitHub App + OAuth. Tokens stay server-side; installation tokens are
short-lived and minted per use, never stored or sent to the frontend."""
import base64,hashlib,hmac,json,time
import httpx
from .integrations import IntegrationError,safe_request

def _b64(b):return base64.urlsafe_b64encode(b).rstrip(b'=').decode()
def sign_state(secret,payload):
    body=_b64(json.dumps(payload).encode());sig=_b64(hmac.new(secret.encode(),body.encode(),hashlib.sha256).digest())
    return body+'.'+sig
def verify_state(secret,state,max_age=900):
    try:
        body,sig=state.split('.',1)
        if not hmac.compare_digest(sig,_b64(hmac.new(secret.encode(),body.encode(),hashlib.sha256).digest())):return None
        payload=json.loads(base64.urlsafe_b64decode(body+'='*(-len(body)%4)))
        if time.time()-payload.get('iat',0)>max_age:return None
        return payload
    except Exception:return None
def session_token(secret,user_id,login):
    return sign_state(secret,{'uid':user_id,'login':login,'iat':int(time.time())})
def read_session(secret,token):
    return verify_state(secret,token,max_age=7*86400) if secret and token else None

class GitHubApp:
    def __init__(self,settings,transport=None):
        self.s=settings;self.transport=transport
    @property
    def configured(self):return bool(self.s.github_app_id and self.s.github_client_id and self.s.github_client_secret and self.s.github_private_key)
    def oauth_url(self,state):
        return ('https://github.com/login/oauth/authorize?client_id='+self.s.github_client_id+
                '&redirect_uri='+self.s.backend_url+'/api/auth/github/callback&state='+state)
    def install_url(self):
        return f'https://github.com/apps/{self.s.github_app_slug}/installations/new' if self.s.github_app_slug else ''
    def _client(self,token=None):
        h={'Accept':'application/vnd.github+json','X-GitHub-Api-Version':'2022-11-28'}
        if token:h['Authorization']='Bearer '+token
        return httpx.Client(base_url='https://api.github.com',headers=h,timeout=20,transport=self.transport)
    def exchange_code(self,code):
        with httpx.Client(timeout=20,transport=self.transport) as c:
            data=safe_request(c,'POST','https://github.com/login/oauth/access_token',
                json={'client_id':self.s.github_client_id,'client_secret':self.s.github_client_secret,'code':code},
                headers={'Accept':'application/json'})
        if not data.get('access_token'):raise IntegrationError('GitHub OAuth exchange failed')
        return data['access_token']
    def user(self,token):return safe_request(self._client(token),'GET','/user')
    def user_installations(self,token):
        data=safe_request(self._client(token),'GET','/user/installations')
        return data.get('installations',[]) if isinstance(data,dict) else []
    def app_jwt(self):
        try:
            from cryptography.hazmat.primitives import hashes,serialization
            from cryptography.hazmat.primitives.asymmetric import padding
        except ImportError:raise IntegrationError('cryptography package required for GitHub App JWT')
        now=int(time.time())
        header=_b64(json.dumps({'alg':'RS256','typ':'JWT'}).encode())
        payload=_b64(json.dumps({'iat':now-60,'exp':now+540,'iss':self.s.github_app_id}).encode())
        key=serialization.load_pem_private_key(self.s.github_private_key.encode(),password=None)
        sig=key.sign(f'{header}.{payload}'.encode(),padding.PKCS1v15(),hashes.SHA256())
        return f'{header}.{payload}.{_b64(sig)}'
    def installation_token(self,installation_id):
        data=safe_request(self._client(self.app_jwt()),'POST',f'/app/installations/{int(installation_id)}/access_tokens')
        if not data.get('token'):raise IntegrationError('Installation token mint failed')
        return data['token']  # ~1h lived; caller must not persist or expose
    def installation_repos(self,installation_id):
        token=self.installation_token(installation_id)
        data=safe_request(self._client(token),'GET','/installation/repositories',params={'per_page':100})
        return [{'full_name':r['full_name'].lower(),'private':bool(r.get('private')),'default_branch':r.get('default_branch','')} for r in data.get('repositories',[])]
    def actions_runs(self,installation_id,repo):
        token=self.installation_token(installation_id)
        data=safe_request(self._client(token),'GET',f'/repos/{repo}/actions/runs',params={'per_page':30})
        return data.get('workflow_runs',[]) if isinstance(data,dict) else []
