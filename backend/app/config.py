from dataclasses import dataclass, field
from pathlib import Path
import os
from urllib.parse import urlsplit
from dotenv import load_dotenv

ROOT=Path(__file__).resolve().parents[2]
load_dotenv(ROOT/'.env')

def read(name,default=''):
    return os.getenv(name,default).strip()

def cors_origins():
    origins = tuple(x.strip() for x in read('CORS_ORIGINS', 'http://localhost:5173,http://127.0.0.1:5173').split(',') if x.strip())
    # ShipGuard's verified Vercel alias shares the existing production project.
    # Keep the original explicit origin working; do not broaden unrelated allowlists.
    if 'https://releasemind-ai.vercel.app' in origins:
        origins = tuple(dict.fromkeys((*origins, 'https://shipguard-ai-sumer.vercel.app')))
    return origins

@dataclass(frozen=True)
class Settings:
    mode: str = field(default_factory=lambda:read('APP_MODE','demo').lower())
    access_token: str = field(default_factory=lambda:read('APP_ACCESS_TOKEN'))
    database_url: str = field(default_factory=lambda:read('DATABASE_URL',f'sqlite:///{ROOT / "releasemind.db"}'))
    cors: tuple[str,...] = field(default_factory=cors_origins)
    hindsight_url: str = field(default_factory=lambda:read('HINDSIGHT_BASE_URL','https://api.hindsight.ai').rstrip('/'))
    hindsight_key: str = field(default_factory=lambda:read('HINDSIGHT_API_KEY'))
    bank_prefix: str = field(default_factory=lambda:read('HINDSIGHT_BANK_ID','releasemind'))
    groq_key: str = field(default_factory=lambda:read('GROQ_API_KEY'))
    groq_model: str = field(default_factory=lambda:read('GROQ_MODEL','llama-3.3-70b-versatile'))
    github_token: str = field(default_factory=lambda:read('GITHUB_TOKEN'))
    webhook_secret: str = field(default_factory=lambda:read('GITHUB_WEBHOOK_SECRET'))
    outcome_webhook_secret: str = field(default_factory=lambda:read('OUTCOME_WEBHOOK_SECRET'))
    controlled_demo: bool = field(default_factory=lambda:read('ENABLE_CONTROLLED_DEMO','true').lower()=='true')
    # OAuth is an explicit, owner-only beta until tenant-scoped analysis is implemented.
    github_app_enabled: bool = field(default_factory=lambda:read('GITHUB_APP_ENABLED','false').lower()=='true')
    github_app_owner_id: str = field(default_factory=lambda:read('GITHUB_APP_OWNER_ID'))
    github_app_webhook_secret: str = field(default_factory=lambda:read('GITHUB_APP_WEBHOOK_SECRET'))
    github_app_id: str = field(default_factory=lambda:read('GITHUB_APP_ID'))
    github_app_slug: str = field(default_factory=lambda:read('GITHUB_APP_SLUG'))
    github_client_id: str = field(default_factory=lambda:read('GITHUB_CLIENT_ID'))
    github_client_secret: str = field(default_factory=lambda:read('GITHUB_CLIENT_SECRET'))
    github_private_key: str = field(default_factory=lambda:read('GITHUB_APP_PRIVATE_KEY').replace('\\n','\n'))
    session_secret: str = field(default_factory=lambda:read('SESSION_SECRET'))
    frontend_url: str = field(default_factory=lambda:read('FRONTEND_URL','https://shipguard-ai-sumer.vercel.app').rstrip('/'))
    backend_url: str = field(default_factory=lambda:read('BACKEND_URL','https://releasemind-ai-api.onrender.com').rstrip('/'))
    vercel_token: str = field(default_factory=lambda:read('VERCEL_TOKEN'))
    vercel_team_id: str = field(default_factory=lambda:read('VERCEL_TEAM_ID'))
    vercel_webhook_secret: str = field(default_factory=lambda:read('VERCEL_WEBHOOK_SECRET'))
    render_token: str = field(default_factory=lambda:read('RENDER_API_KEY'))
    render_webhook_secret: str = field(default_factory=lambda:read('RENDER_WEBHOOK_SECRET'))
    repos: tuple[str,...] = field(default_factory=lambda:tuple(x.strip().lower() for x in read('GITHUB_ALLOWED_REPOS').split(',') if x.strip()))

    def validate(self):
        if self.mode not in {'demo','live'}: raise ValueError('APP_MODE must be demo or live')
        if self.mode=='live':
            missing=[name for name,value in [('HINDSIGHT_API_KEY',self.hindsight_key),('GROQ_API_KEY',self.groq_key)] if not value]
            if missing: raise ValueError('Live mode missing: '+', '.join(missing))
            if len(self.access_token)<32: raise ValueError('Live mode requires APP_ACCESS_TOKEN >= 32 characters')
            if not self.hindsight_url.startswith('https://'): raise ValueError('Live Hindsight endpoint must use HTTPS')
            if not self.controlled_demo and not self.repos:raise ValueError('Authorize a repository or enable the controlled lab')
            if any((self.github_token,self.webhook_secret,self.outcome_webhook_secret)):
                if not self.github_token or not self.repos or len(self.webhook_secret)<24:raise ValueError('GitHub automation requires its token, allowlist and a webhook secret >= 24 characters')
            if self.outcome_webhook_secret and (len(self.outcome_webhook_secret)<24 or self.outcome_webhook_secret==self.webhook_secret):raise ValueError('Optional outcome webhook secret must be distinct and >= 24 characters')
            if '*' in self.cors: raise ValueError('Set explicit CORS origins')

        if self.github_app_enabled:
            if len(self.access_token)<32:
                raise ValueError('GitHub App preview requires a separate operator token')
            if not self.github_app_owner_id.isdigit():
                raise ValueError('GitHub App beta requires the numeric owner GitHub user ID')
            if len(self.session_secret)<32 or len(self.github_app_webhook_secret)<32:
                raise ValueError('GitHub App beta requires independent session and app webhook secrets >= 32 characters')
            if self.github_app_webhook_secret in (self.session_secret,self.webhook_secret,self.outcome_webhook_secret):
                raise ValueError('App webhook secret must be separate from existing webhook and session secrets')
            if self.session_secret in (self.webhook_secret,self.outcome_webhook_secret,self.access_token):
                raise ValueError('Session secret must be independent')
            if not all((self.github_app_id,self.github_app_slug,self.github_client_id,self.github_client_secret,self.github_private_key)):
                raise ValueError('GitHub App beta requires all app credentials')
            origin=urlsplit(self.frontend_url)
            if origin.scheme!='https' or not origin.hostname or origin.path or origin.query or origin.fragment or origin.username or origin.password:
                raise ValueError('GitHub App beta requires an exact HTTPS frontend origin')

    @property
    def github_callback_url(self):
        return self.frontend_url+'/api/auth/github/callback'

    @property
    def authorized_repos(self):
        return tuple(dict.fromkeys((*self.repos,'demo/releasemind'))) if self.controlled_demo else self.repos
