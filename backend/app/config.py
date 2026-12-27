from dataclasses import dataclass, field
from pathlib import Path
import os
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

    @property
    def authorized_repos(self):
        return tuple(dict.fromkeys((*self.repos,'demo/releasemind'))) if self.controlled_demo else self.repos
