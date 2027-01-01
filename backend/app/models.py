from datetime import datetime, timezone
from sqlalchemy import String, Text, JSON, DateTime, Integer, UniqueConstraint, create_engine, select, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker
from sqlalchemy.pool import StaticPool

def now():return datetime.now(timezone.utc)
class Base(DeclarativeBase):pass
class Analysis(Base):
    __tablename__='analyses'
    id:Mapped[str]=mapped_column(String(40),primary_key=True)
    repository:Mapped[str]=mapped_column(String(250),index=True)
    environment:Mapped[str]=mapped_column(String(40),index=True)
    commit_sha:Mapped[str]=mapped_column(String(100),default='',index=True)
    phase:Mapped[str]=mapped_column(String(24))
    title:Mapped[str]=mapped_column(String(250))
    context:Mapped[dict]=mapped_column(JSON)
    result:Mapped[dict]=mapped_column(JSON)
    created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=now)
class Experience(Base):
    __tablename__='experiences'
    id:Mapped[str]=mapped_column(String(80),primary_key=True)
    repository:Mapped[str]=mapped_column(String(250),index=True)
    environment:Mapped[str]=mapped_column(String(40),index=True)
    analysis_id:Mapped[str]=mapped_column(String(40),default='')
    source:Mapped[str]=mapped_column(String(70))
    category:Mapped[str]=mapped_column(String(80))
    content:Mapped[dict]=mapped_column(JSON)
    outcome:Mapped[str]=mapped_column(String(40))
    sync_status:Mapped[str]=mapped_column(String(30),default='local')
    sync_error:Mapped[str]=mapped_column(String(200),default='')
    created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=now)
class Run(Base):
    __tablename__='workflow_runs'
    id:Mapped[str]=mapped_column(String(400),primary_key=True)
    repository:Mapped[str]=mapped_column(String(250),index=True)
    commit_sha:Mapped[str]=mapped_column(String(100),index=True)
    name:Mapped[str]=mapped_column(String(250))
    status:Mapped[str]=mapped_column(String(30))
    source:Mapped[str]=mapped_column(String(40))
    url:Mapped[str]=mapped_column(Text,default='')
    details:Mapped[dict]=mapped_column(JSON,default=dict)
    created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=now)
class Event(Base):
    __tablename__='webhook_events'
    id:Mapped[str]=mapped_column(String(120),primary_key=True)
    repository:Mapped[str]=mapped_column(String(250),index=True)
    kind:Mapped[str]=mapped_column(String(50))
    state:Mapped[str]=mapped_column(String(20),default='queued')
    details:Mapped[dict]=mapped_column(JSON)
    error:Mapped[str]=mapped_column(String(300),default='')
    created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=now)

class Database:
    def __init__(self,url):
        if url.startswith('postgres://'):url='postgresql+psycopg://'+url.removeprefix('postgres://')
        elif url.startswith('postgresql://'):url='postgresql+psycopg://'+url.removeprefix('postgresql://')
        opts={'pool_pre_ping':True}
        if url.startswith('sqlite'):
            opts['connect_args']={'check_same_thread':False}
            if ':memory:' in url:opts['poolclass']=StaticPool
        self.engine=create_engine(url,**opts)
        self.session=sessionmaker(self.engine,expire_on_commit=False)
        Base.metadata.create_all(self.engine)

def record(row):
    d={c.name:getattr(row,c.name) for c in row.__table__.columns}
    for k,v in d.items():
        if isinstance(v,datetime):d[k]=v.isoformat()
    return d

class User(Base):
    __tablename__='users'
    id:Mapped[str]=mapped_column(String(60),primary_key=True)
    github_login:Mapped[str]=mapped_column(String(120),index=True)
    created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=now)
class Installation(Base):
    __tablename__='github_installations'
    id:Mapped[str]=mapped_column(String(60),primary_key=True)
    user_id:Mapped[str]=mapped_column(String(60),index=True)
    account_login:Mapped[str]=mapped_column(String(120),default='')
    created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=now)
class ConnectedRepo(Base):
    __tablename__='connected_repositories'
    id:Mapped[str]=mapped_column(String(400),primary_key=True)
    user_id:Mapped[str]=mapped_column(String(60),index=True)
    installation_id:Mapped[str]=mapped_column(String(60),index=True)
    full_name:Mapped[str]=mapped_column(String(250),index=True)
    private:Mapped[int]=mapped_column(Integer,default=0)
    monitored:Mapped[int]=mapped_column(Integer,default=1)
    created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=now)
class UserInstallation(Base):
    __tablename__='user_installations'
    user_id:Mapped[str]=mapped_column(String(60),primary_key=True,index=True)
    installation_id:Mapped[str]=mapped_column(String(60),primary_key=True,index=True)
    created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=now)
class AuthSession(Base):
    __tablename__='auth_sessions'
    id:Mapped[str]=mapped_column(String(64),primary_key=True)  # sha256 of session token, never the token
    user_id:Mapped[str]=mapped_column(String(60),index=True)
    expires_at:Mapped[datetime]=mapped_column(DateTime(timezone=True))
    revoked:Mapped[int]=mapped_column(Integer,default=0)
    created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=now)
class Deployment(Base):
    __tablename__='deployments'
    id:Mapped[str]=mapped_column(String(400),primary_key=True)
    repository:Mapped[str]=mapped_column(String(250),index=True)
    provider:Mapped[str]=mapped_column(String(40),index=True)
    environment:Mapped[str]=mapped_column(String(60),default='')
    commit_sha:Mapped[str]=mapped_column(String(100),default='',index=True)
    branch:Mapped[str]=mapped_column(String(200),default='')
    status:Mapped[str]=mapped_column(String(40),index=True)
    url:Mapped[str]=mapped_column(Text,default='')
    details:Mapped[dict]=mapped_column(JSON,default=dict)
    created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=now)
class AuditLog(Base):
    __tablename__='audit_logs'
    id:Mapped[str]=mapped_column(String(60),primary_key=True)
    actor:Mapped[str]=mapped_column(String(120),index=True)
    action:Mapped[str]=mapped_column(String(120),index=True)
    detail:Mapped[dict]=mapped_column(JSON,default=dict)
    created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=now)
