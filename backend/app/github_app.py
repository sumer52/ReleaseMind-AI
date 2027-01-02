"""GitHub App + OAuth. Tokens stay server-side; installation tokens are
short-lived and minted per use, never stored or sent to the frontend."""
import base64,hashlib,hmac,json,time
from urllib.parse import urlencode
import httpx
from .integrations import IntegrationError,safe_request

def _b64(b):return base64.urlsafe_b64encode(b).rstrip(b'=').decode()
def _sign(secret,payload):
    body=_b64(json.dumps(payload,separators=(',',':')).encode())
    return body+'.'+_b64(hmac.new(secret.encode(),body.encode(),hashlib.sha256).digest())
def _verify(secret,token,typ,max_age):
    if not secret or len(secret)<32 or not token or len(token)>4096:return None
    try:
        body,sig=token.split('.',1)
        if not hmac.compare_digest(sig,_b64(hmac.new(secret.encode(),body.encode(),hashlib.sha256).digest())):return None
        payload=json.loads(base64.urlsafe_b64decode(body+'='*(-len(body)%4)))
        now=int(time.time());iat=payload.get('iat');exp=payload.get('exp')
        if payload.get('typ')!=typ or not isinstance(iat,int) or not isinstance(exp,int):return None
        if iat>now+60 or exp<=now or exp-iat>max_age:return None
        return payload
    except Exception:return None
def sign_state(secret,payload):
    now=int(payload.get('iat') or time.time())
    return _sign(secret,{**payload,'typ':'oauth_state','iat':now,'exp':now+900})
def verify_state(secret,state,max_age=900):
    return _verify(secret,state,'oauth_state',max_age)
def session_token(secret,user_id,login):
    now=int(time.time())
    return _sign(secret,{'typ':'session','uid':str(user_id),'login':str(login),'iat':now,'exp':now+7*86400})
def read_session(secret,token):
    p=_verify(secret,token,'session',7*86400)
    if not p or not str(p.get('uid','')).isdigit() or not p.get('login'):return None
    return p
class GitHubApp:
    def __init__(self,settings,transport=None):
        self.s=settings;self.transport=transport
    @property
    def configured(self):return self.s.github_app_configured
    @property
    def callback_url(self):
        # The browser starts sign-in on the frontend origin, which proxies
        # /api to the backend (Vercel rewrite / Vite proxy). The OAuth nonce
        # and session cookies are therefore set for the frontend host, so the
        # callback must also return to the frontend host; returning to the
        # backend host directly would drop both cookies and always fail the
        # browser-bound state check. Register this URL in the GitHub App.
        return self.s.frontend_url+'/api/auth/github/callback'
    def oauth_url(self,state):
        return 'https://github.com/login/oauth/authorize?'+urlencode(
            {'client_id':self.s.github_client_id,'redirect_uri':self.callback_url,'state':state})
    def install_url(self):
        return f'https://github.com/apps/{self.s.github_app_slug}/installations/new' if self.s.github_app_slug else ''
    def _client(self,token=None):
        h={'Accept':'application/vnd.github+json','X-GitHub-Api-Version':'2022-11-28'}
        if token:h['Authorization']='Bearer '+token
        return httpx.Client(base_url='https://api.github.com',headers=h,timeout=20,transport=self.transport)
    def exchange_code(self,code):
        with httpx.Client(timeout=20,transport=self.transport) as c:
            data=safe_request(c,'POST','https://github.com/login/oauth/access_token',
                json={'client_id':self.s.github_client_id,'client_secret':self.s.github_client_secret,'code':code,'redirect_uri':self.callback_url},
                headers={'Accept':'application/json'})
        if not data.get('access_token'):raise IntegrationError('GitHub OAuth exchange failed')
        return data['access_token']
    def user(self,token):return safe_request(self._client(token),'GET','/user')
    def user_installations(self,token):
        out=[]
        for page in range(1,11):
            data=safe_request(self._client(token),'GET','/user/installations',params={'per_page':100,'page':page})
            rows=data.get('installations',[]) if isinstance(data,dict) else []
            out+=rows
            if len(rows)<100:break
        return out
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
        out=[]
        for page in range(1,21):
            data=safe_request(self._client(token),'GET','/installation/repositories',params={'per_page':100,'page':page})
            rows=data.get('repositories',[]) if isinstance(data,dict) else []
            out+=[{'full_name':r['full_name'].lower(),'private':bool(r.get('private')),'default_branch':r.get('default_branch','')} for r in rows]
            if len(rows)<100:break
        return out
    def actions_runs(self,installation_id,repo):
        token=self.installation_token(installation_id)
        data=safe_request(self._client(token),'GET',f'/repos/{repo}/actions/runs',params={'per_page':30})
        return data.get('workflow_runs',[]) if isinstance(data,dict) else []
