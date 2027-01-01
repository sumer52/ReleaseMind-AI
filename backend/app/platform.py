"""Platform endpoints: GitHub App onboarding, deployments, intelligence.
Registered from main.make_app. Operator token = owner; OAuth session = user
with repository isolation (only own connected repos)."""
import json,hmac,uuid,time,hashlib,secrets,re
import httpx
from fastapi import Depends,HTTPException,Request,Header
from fastapi.responses import RedirectResponse,JSONResponse
from pydantic import Field
from sqlalchemy import select,desc,delete,update
from .schemas import Strict,Change
from .models import User,Installation,ConnectedRepo,Deployment,AuditLog,Run,Analysis,OAuthState,GitHubSession,record
from .github_app import GitHubApp
from .intelligence import assess_risk,readiness,rollback_recommendation,metrics,troubleshoot
from .security import verify_signature,sanitize
from .integrations import IntegrationError,safe_request

class RiskRequest(Strict):
    repository:str=Field(default='',max_length=250);changes:list[Change]=Field(default_factory=list,max_length=30)
    notes:str=Field(default='',max_length=8000);test_output:str=Field(default='',max_length=20000)
class ReadinessRequest(Strict):
    build:bool|None=None;tests:bool|None=None;dependencies:bool|None=None;security:bool|None=None
    config:bool|None=None;migration:bool|None=None;critical_issues_clear:bool|None=None;deployment_history_ok:bool|None=None
class TroubleshootRequest(Strict):
    repository:str=Field(default='',max_length=250);log_text:str=Field(min_length=1,max_length=50000)
class ApproveRequest(Strict):
    repository:str=Field(max_length=250);action:str=Field(max_length=60);confirmed:bool

def register(app,settings,db,authorize):
    gh=GitHubApp(settings)
    def audit(actor,action,detail=None):
        with db.session() as s:s.add(AuditLog(id=str(uuid.uuid4()),actor=actor,action=action,detail=sanitize(detail or {})));s.commit()
    # A private, explicitly enabled owner-only preview: no public tenant access,
    # operator data or repository code analysis through this session.
    state_cookie='__Host-sg_oauth_state'
    session_cookie='__Host-sg_session'
    state_ttl=600
    session_ttl=3600
    def digest(value):return hmac.new(settings.session_secret.encode(),value.encode(),hashlib.sha256).hexdigest()
    def cookie(res,name,value,max_age):
        res.set_cookie(name,value,httponly=True,secure=True,samesite='lax',path='/',max_age=max_age)
    def clear_cookie(res,name):
        res.delete_cookie(name,httponly=True,secure=True,samesite='lax',path='/')
    def current_user(req:Request):
        if not gh.configured:return None
        raw=req.cookies.get(session_cookie,'')
        if not raw or len(raw)>128:return None
        with db.session() as s:
            row=s.get(GitHubSession,digest(raw))
            if not row or row.expires_at<=int(time.time()) or row.user_id!=settings.github_app_owner_id:return None
            user=s.get(User,row.user_id)
            return {'uid':user.id,'login':user.github_login} if user else None
    def require_user(req:Request):
        u=current_user(req)
        if not u:raise HTTPException(401,'Sign in with GitHub first.')
        return u
    def require_origin(req:Request):
        if req.headers.get('origin')!=settings.frontend_url:
            raise HTTPException(403,'Invalid request origin')
    def user_repos(uid):
        with db.session() as s:
            return [record(r) for r in s.scalars(select(ConnectedRepo).where(
                ConnectedRepo.user_id==uid,ConnectedRepo.monitored==1).order_by(ConnectedRepo.full_name)).all()]
    def repo_visible(req,repo):
        u=current_user(req)
        return bool(u and any(r['full_name']==repo.lower() for r in user_repos(u['uid'])))
    auth=[Depends(authorize)]

    @app.get('/api/auth/github/start')
    def auth_start(req:Request):
        if not gh.configured:
            raise HTTPException(503,'GitHub App owner preview is not configured.')
        raw=secrets.token_urlsafe(32);now=int(time.time())
        with db.session() as s:
            s.execute(delete(OAuthState).where(OAuthState.expires_at<=now))
            old=req.cookies.get(state_cookie,'')
            if old and len(old)<=128:s.execute(delete(OAuthState).where(OAuthState.digest==digest(old)))
            s.add(OAuthState(digest=digest(raw),expires_at=now+state_ttl));s.commit()
        res=RedirectResponse(gh.oauth_url(raw))
        cookie(res,state_cookie,raw,state_ttl)
        return res

    @app.get('/api/auth/github/callback')
    def auth_callback(req:Request,code:str='',state:str=''):
        if not gh.configured:raise HTTPException(503,'GitHub App owner preview is not configured')
        browser_state=req.cookies.get(state_cookie,'')
        if not code or not state or len(state)>128 or not hmac.compare_digest(state,browser_state):
            raise HTTPException(400,'Invalid or expired OAuth state')
        # Atomically consume the state before exchanging the authorization code.
        now=int(time.time())
        with db.session() as s:
            consumed=s.execute(delete(OAuthState).where(OAuthState.digest==digest(state),OAuthState.expires_at>now)).rowcount
            s.commit()
        if consumed!=1:raise HTTPException(400,'Invalid or expired OAuth state')
        try:
            token=gh.exchange_code(code);me=gh.user(token)
            uid=str(me['id']);login=str(me['login'])
            if uid!=settings.github_app_owner_id:
                raise HTTPException(403,'This preview is restricted to the app owner')
            # The user-token endpoint gives only repositories accessible to BOTH
            # the installed app and the signed-in user. Do not mint an app token
            # to enumerate a shared organization's repositories.
            grants={}
            for inst in gh.user_installations(token):
                account=inst.get('account') or {}
                if str(account.get('id'))!=uid or account.get('type')!='User':continue
                iid=str(inst['id'])
                repos=[]
                for r in gh.user_installation_repositories(token,iid):
                    full=str(r['full_name']).lower()
                    if not re.fullmatch(r'[a-z0-9_.-]+/[a-z0-9_.-]+',full) or full.split('/')[0]!=login.lower():
                        raise IntegrationError('Unexpected repository authorization')
                    repos.append((full,int(bool(r['private']))))
                grants[iid]=(str(account.get('login','')),repos)
        except (IntegrationError,KeyError,TypeError,ValueError):
            raise HTTPException(502,'GitHub authorization could not be verified; sign in again') from None
        raw_session=secrets.token_urlsafe(32)
        with db.session() as s:
            # Refuse to take ownership of an installation already mapped to another
            # user. The private beta does not support organizational installations.
            for iid in grants:
                row=s.get(Installation,iid)
                if row and row.user_id!=uid:
                    raise HTTPException(403,'Installation is not owned by this account')
            user=s.get(User,uid)
            if user:user.github_login=login
            else:s.add(User(id=uid,github_login=login))
            prior_repos={r.id:r for r in s.scalars(select(ConnectedRepo).where(ConnectedRepo.user_id==uid)).all()}
            verified_ids=set()
            for iid,(account_login,repos) in grants.items():
                row=s.get(Installation,iid)
                if not row:s.add(Installation(id=iid,user_id=uid,account_login=account_login))
                else:row.account_login=account_login
                for full,private in repos:
                    rid=f'{uid}:{full}';verified_ids.add(rid)
                    old=prior_repos.get(rid)
                    if old:old.installation_id=iid;old.private=private
                    else:s.add(ConnectedRepo(id=rid,user_id=uid,installation_id=iid,full_name=full,private=private))
            for rid,old in prior_repos.items():
                if rid not in verified_ids:s.delete(old)
            for old in s.scalars(select(Installation).where(Installation.user_id==uid)).all():
                if old.id not in grants:s.delete(old)
            s.execute(delete(GitHubSession).where(GitHubSession.user_id==uid))
            s.execute(delete(GitHubSession).where(GitHubSession.expires_at<=now))
            s.add(GitHubSession(digest=digest(raw_session),user_id=uid,expires_at=now+session_ttl))
            s.commit()
        audit(login,'auth.github_login')
        res=RedirectResponse(settings.frontend_url+'/#connect-github')
        clear_cookie(res,state_cookie);cookie(res,session_cookie,raw_session,session_ttl)
        return res

    @app.get('/api/auth/me')
    def me(req:Request):
        u=current_user(req)
        return {'signed_in':bool(u),'login':u['login'] if u else None,
                'github_app_configured':gh.configured,'install_url':gh.install_url() if u else None,
                'scope':'owner_preview','analysis_enabled':False}
    @app.post('/api/auth/logout')
    def logout(req:Request):
        require_origin(req)
        raw=req.cookies.get(session_cookie,'')
        if raw and len(raw)<=128:
            with db.session() as s:s.execute(delete(GitHubSession).where(GitHubSession.digest==digest(raw)));s.commit()
        res=JSONResponse({'ok':True});clear_cookie(res,session_cookie);return res
    @app.get('/api/github/install-url')
    def install_url(req:Request):
        require_user(req)
        return {'install_url':gh.install_url()}
    @app.post('/api/github/sync')
    def sync(req:Request):
        require_origin(req);require_user(req)
        # Never use the installation token to bypass the user's current grant.
        return {'reauthorize':True,'url':'/api/auth/github/start'}
    @app.get('/api/github/repositories')
    def my_repos(req:Request,q:str=''):
        u=require_user(req);rows=user_repos(u['uid'])
        return [r for r in rows if q.lower() in r['full_name']] if q else rows
    @app.post('/api/github/repositories/{owner}/{name}/disconnect')
    def disconnect(req:Request,owner:str,name:str):
        require_origin(req);u=require_user(req);rid=f"{u['uid']}:{owner.lower()}/{name.lower()}"
        with db.session() as s:
            row=s.get(ConnectedRepo,rid)
            if not row or row.user_id!=u['uid'] or not row.monitored:raise HTTPException(404,'Repository not connected for this user')
            # Preserve an explicit disconnect across re-authorization.
            row.monitored=0;s.commit()
        audit(u['login'],'github.disconnect',{'repository':f'{owner}/{name}'})
        return {'ok':True}

    @app.post('/api/github/app/webhook',status_code=202)
    async def app_webhook(req:Request,x_hub_signature_256:str=Header(default=''),x_github_event:str=Header(default='')):
        if not gh.configured:raise HTTPException(503,'GitHub App owner preview is not configured')
        body=await req.body()
        if len(body)>600000:raise HTTPException(413,'Webhook payload too large')
        if not verify_signature(settings.github_app_webhook_secret,body,x_hub_signature_256):
            raise HTTPException(403,'Invalid webhook signature')
        if x_github_event=='ping':return {'accepted':True,'ping':True}
        if x_github_event not in ('installation','installation_repositories'):
            # Existing PAT analysis remains operator-only. Do not send App
            # project content into unscoped memory, logs or analysis.
            return {'accepted':True,'ignored':True,'reason':'Owner preview: analysis not enabled'}
        try:
            p=json.loads(body)
            inst=p['installation'];account=inst['account'];iid=str(inst['id']);action=p['action']
            if not iid.isdigit() or not isinstance(account,dict) or not isinstance(action,str):raise ValueError
            removed_rows=p.get('repositories_removed',[])
            if not isinstance(removed_rows,list):raise ValueError
        except (ValueError,TypeError,KeyError):
            raise HTTPException(400,'Invalid installation event') from None
        if str(account.get('id'))!=settings.github_app_owner_id or account.get('type')!='User':
            return {'accepted':True,'ignored':True}
        removed={str(r.get('full_name','')).lower() for r in removed_rows if isinstance(r,dict)}
        with db.session() as s:
            row=s.get(Installation,iid)
            if row and row.user_id==settings.github_app_owner_id:
                scope=(ConnectedRepo.user_id==row.user_id,ConnectedRepo.installation_id==iid)
                if action in ('deleted','suspend'):
                    s.execute(delete(ConnectedRepo).where(*scope));s.delete(row)
                    s.execute(delete(GitHubSession).where(GitHubSession.user_id==settings.github_app_owner_id))
                elif action=='removed' and removed:
                    s.execute(delete(ConnectedRepo).where(*scope,ConnectedRepo.full_name.in_(removed)))
                # New installations / additions never grant access; require OAuth.
                s.commit()
        return {'accepted':True}

    @app.post('/api/risk/assess',dependencies=auth)
    def risk(req:RiskRequest):
        return assess_risk([c.model_dump() for c in req.changes],req.notes,req.test_output)
    @app.post('/api/readiness',dependencies=auth)
    def ready(req:ReadinessRequest):return readiness(req.model_dump())
    @app.post('/api/troubleshoot',dependencies=auth)
    def trouble(req:TroubleshootRequest):return troubleshoot(req.log_text,req.repository)
    @app.get('/api/deployments',dependencies=auth)
    def deployments(repository:str=''):
        with db.session() as s:
            stmt=select(Deployment).order_by(desc(Deployment.created_at)).limit(100)
            if repository:stmt=stmt.where(Deployment.repository==repository.lower())
            return [record(d) for d in s.scalars(stmt).all()]
    @app.post('/api/deployments/sync',dependencies=auth)
    def deployments_sync(repository:str=''):
        """Pull recorded deployments from authorized provider APIs only."""
        added={'github_actions':0,'vercel':0,'render':0};errors={}
        def save(**kw):
            with db.session() as s:
                if s.get(Deployment,kw['id']):return 0
                s.add(Deployment(**kw));s.commit();return 1
        if settings.vercel_token:
            try:
                with httpx.Client(base_url='https://api.vercel.com',headers={'Authorization':'Bearer '+settings.vercel_token},timeout=20) as c:
                    params={'limit':30}
                    if settings.vercel_team_id:params['teamId']=settings.vercel_team_id
                    data=safe_request(c,'GET','/v6/deployments',params=params)
                for d in data.get('deployments',[]):
                    meta=d.get('meta') or {}
                    added['vercel']+=save(id='vercel:'+str(d.get('uid')),repository=(meta.get('githubRepo') or repository or 'unknown').lower(),
                        provider='vercel',environment=str(d.get('target') or 'preview'),commit_sha=str(meta.get('githubCommitSha') or ''),
                        branch=str(meta.get('githubCommitRef') or ''),status=str(d.get('state') or d.get('readyState') or 'unknown').lower(),
                        url='https://'+str(d.get('url') or ''),details={'name':d.get('name')})
            except IntegrationError as e:errors['vercel']=str(e)
        if settings.render_token:
            try:
                with httpx.Client(base_url='https://api.render.com/v1',headers={'Authorization':'Bearer '+settings.render_token,'Accept':'application/json'},timeout=20) as c:
                    services=safe_request(c,'GET','/services',params={'limit':20})
                for item in services if isinstance(services,list) else []:
                    svc=item.get('service') or item
                    added['render']+=save(id='render:'+str(svc.get('id')),repository=repository or 'unknown',provider='render',
                        environment='',commit_sha='',branch=str((svc.get('repo') or '')),status=str(svc.get('suspended') or 'live'),
                        url=str((svc.get('serviceDetails') or {}).get('url') or ''),details={'name':svc.get('name'),'note':'Service record; deploy history needs per-service deploys call'})
            except IntegrationError as e:errors['render']=str(e)
        if not settings.vercel_token and not settings.render_token:
            errors['providers']='VERCEL_TOKEN / RENDER_API_KEY not configured; GitHub Actions runs arrive via webhooks.'
        audit('operator','deployments.sync',added)
        return {'added':added,'errors':errors}
    @app.get('/api/metrics',dependencies=auth)
    def get_metrics(repository:str=''):
        deps=deployments(repository)
        with db.session() as s:
            runs=s.scalars(select(Run)).all()
            analyses=s.scalars(select(Analysis)).all()
        m=metrics([{**d,'duration_seconds':(d.get('details') or {}).get('duration_seconds')} for d in deps],[record(r) for r in runs])
        m['risk_distribution']={k:sum(a.result.get('risk',{}).get('level')==k for a in analyses) for k in ['critical','high','medium','low','unknown']}
        m['readiness']=readiness({'build':None,'tests':None,'critical_issues_clear':m['risk_distribution']['critical']==0 if analyses else None,
                                   'deployment_history_ok':(m['success_rate']>=80) if m['success_rate'] is not None else None})
        m['rollback']=rollback_recommendation(deps)
        return m
    @app.get('/api/rollback/recommend',dependencies=auth)
    def rollback(repository:str=''):return rollback_recommendation(deployments(repository))
    @app.post('/api/rollback/approve',dependencies=auth)
    def rollback_approve(req:ApproveRequest):
        if not req.confirmed:raise HTTPException(422,'Explicit confirmation required')
        audit('operator','rollback.approved',{'repository':req.repository,'action':req.action})
        return {'approved':True,'executed':False,'note':'Approval recorded only. ShipGuard never executes production rollback automatically; perform it in the provider dashboard.'}
    @app.get('/api/audit',dependencies=auth)
    def audit_list():
        with db.session() as s:return [record(a) for a in s.scalars(select(AuditLog).order_by(desc(AuditLog.created_at)).limit(100)).all()]
    @app.post('/api/webhooks/vercel',status_code=202)
    async def vercel_hook(req:Request,x_vercel_signature:str=Header(default='')):
        body=await req.body()
        if not settings.vercel_webhook_secret or not verify_signature(settings.vercel_webhook_secret,body,x_vercel_signature):
            raise HTTPException(403,'Invalid webhook signature')
        p=json.loads(body);d=p.get('payload') or {}
        with db.session() as s:
            did='vercel:'+str(d.get('deployment',{}).get('id') or uuid.uuid4())
            if not s.get(Deployment,did):
                s.add(Deployment(id=did,repository=str((d.get('project') or {}).get('name','unknown')).lower(),provider='vercel',
                    environment=str(d.get('target') or ''),status=str(p.get('type','unknown')),details=sanitize({'type':p.get('type')})));s.commit()
        return {'accepted':True}
    @app.post('/api/webhooks/render',status_code=202)
    async def render_hook(req:Request,x_render_signature:str=Header(default='')):
        body=await req.body()
        if not settings.render_webhook_secret or not verify_signature(settings.render_webhook_secret,body,x_render_signature):
            raise HTTPException(403,'Invalid webhook signature')
        p=json.loads(body)
        with db.session() as s:
            did='render:'+str(p.get('id') or uuid.uuid4())
            if not s.get(Deployment,did):
                s.add(Deployment(id=did,repository='unknown',provider='render',status=str(p.get('type','unknown')),details=sanitize({'type':p.get('type')})));s.commit()
        return {'accepted':True}
    return {'audit':audit,'repo_visible':repo_visible,'current_user':current_user}
