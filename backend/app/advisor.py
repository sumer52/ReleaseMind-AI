"""Read-only Release Advisor. All evidence is selected server-side."""
import re
from typing import Literal
from pydantic import Field
from sqlalchemy import select, desc
from .schemas import Strict, AnalyzeRequest
from .models import Analysis, Experience, Run
from .security import sanitize

Intent = Literal['greeting', 'definition', 'risk', 'incident', 'workflow', 'readiness', 'clarify']
Environment = Literal['development', 'staging', 'production', 'ci']

class AdvisorRequest(Strict):
    repository: str = Field(min_length=3, max_length=250)
    environment: Environment
    question: str = Field(min_length=1, max_length=2000)
    previous_question: str = Field(default='', max_length=2000)

class Citation(Strict):
    kind: Literal['analysis', 'experience', 'workflow']
    id: str
    title: str
    status: str
    provenance: str
    detail: str
    created_at: str
    environment: str | None = None
    commit_sha: str = ''

class AdvisorResponse(Strict):
    intent: Intent
    repository: str
    environment: Environment
    text: str
    evidence: list[Citation] = Field(default_factory=list)
    checks: list[str] = Field(default_factory=list)
    suggestions: list[str] = Field(default_factory=list)
    readiness: Literal['review_required', 'insufficient_evidence'] | None = None

DEFINITIONS = {
    'ci/cd': 'CI/CD is continuous integration and continuous delivery or deployment. Automated checks validate changes; delivery prepares a release, while deployment publishes it. A passing pipeline alone does not prove production readiness.',
    'rollback': 'A rollback restores a previously known working release. Validate database compatibility, dependencies and recovery steps before using it.',
    'webhook': 'A webhook is an HTTP notification sent when an event occurs. ShipGuard verifies signatures and records authorized GitHub events.',
    'hindsight': 'Hindsight is the configured memory provider. ShipGuard can retain and retrieve scoped operational experiences; configuration alone does not prove successful retention.',
    'groq': 'Groq provides model inference for the configured reasoning adapter. Its recommendations are advisory, not verified deployment outcomes.',
    'risk': 'Deployment risk is the likelihood and impact of a change causing an operational problem. ShipGuard records advisory risk assessments with evidence and limitations.',
}

def classify(question):
    q = question.lower().strip()
    if re.fullmatch(r'(hi|hello|hey|good (morning|evening|afternoon)|thanks|thank you)[!. ]*', q):
        return 'greeting'
    if re.search(r'\b(what is|what are|define|meaning of|explain the term)\b', q):
        if any(term in q for term in DEFINITIONS):
            return 'definition'
        return 'clarify'
    if re.search(r'\b(ready|readiness|safe to (deploy|release|ship)|can (i|we) (deploy|release|ship)|go.?no.?go)\b', q):
        return 'readiness'
    if re.search(r'\b(incident|incidents|memory|memories|historical|experience|root cause|past failures?)\b', q):
        return 'incident'
    if re.search(r'\b(workflows?|pipeline|ci/cd|ci|build|jobs?)\b', q):
        return 'workflow'
    if re.search(r'\b(risks?|assessment|assessments|analysis|analyses|severity)\b', q):
        return 'risk'
    return 'clarify'

def advise(db, req: AdvisorRequest):
    # Reject invalid repository syntax using the existing scope validator.
    repo = AnalyzeRequest.repo_valid(req.repository)
    env = req.environment
    q = req.question
    intent = classify(q)
    if intent == 'clarify' and re.search(r'^(and |what about |tell me more|more details|why\b|how about |show more)', q.lower()):
        prior = classify(req.previous_question)
        if prior in ('risk', 'incident', 'workflow', 'readiness'):
            intent = prior
    response = dict(intent=intent, repository=repo, environment=env, text='', evidence=[], checks=[], suggestions=[])
    if intent == 'greeting':
        response['text'] = 'Hello! Ask about recorded risks, previous incidents, workflow outcomes or release readiness.'
    elif intent == 'definition':
        response['text'] = next(DEFINITIONS[t] for t in DEFINITIONS if t in q.lower())
    elif intent == 'clarify':
        response['text'] = 'Which recorded risk, previous incident, CI/CD workflow or deployment readiness question should I investigate? I do not infer unrecorded facts.'
        response['suggestions'] = ['Show recent risks', 'Show previous incidents', 'Show workflow failures', 'Can we deploy?']
    else:
        with db.session() as s:
            if intent in ('risk', 'readiness'):
                rows = s.scalars(select(Analysis).where(Analysis.repository == repo, Analysis.environment == env).order_by(desc(Analysis.created_at)).limit(3)).all()
                for row in rows:
                    risk = row.result['risk']
                    response['evidence'].append(Citation(kind='analysis', id=row.id, title=row.title, status=risk['level'], provenance='Advisory assessment · '+risk['evidence_quality'], detail=risk['summary']+'\n'+risk['limitation'], created_at=row.created_at.isoformat(), environment=env, commit_sha=row.commit_sha))
                if rows:
                    response['checks'] = rows[0].result['risk']['checks']
            elif intent == 'incident':
                rows = s.scalars(select(Experience).where(Experience.repository == repo, Experience.environment == env, Experience.source.in_(['developer_confirmed', 'controlled_test'])).order_by(desc(Experience.created_at)).limit(3)).all()
                for row in rows:
                    content = row.content
                    response['evidence'].append(Citation(kind='experience', id=row.id, title=content.get('title', row.category), status=row.outcome, provenance=row.source+' · '+str(content.get('verification_type', 'recorded verification')), detail='Reported cause: '+str(content.get('root_cause',''))+'\nAction: '+str(content.get('attempted_action',''))+'\nVerification: '+str(content.get('verification','')), created_at=row.created_at.isoformat(), environment=env))
            elif intent == 'workflow':
                # The Run schema does not store environment. Never pretend these are env-specific.
                stmt = select(Run).where(Run.repository == repo)
                if re.search(r'\b(fail|failed|failure|failures)\b', q.lower()):
                    stmt = stmt.where(Run.status == 'failure')
                for row in s.scalars(stmt.order_by(desc(Run.created_at)).limit(3)).all():
                    response['evidence'].append(Citation(kind='workflow', id=row.id, title=row.name, status=row.status, provenance=row.source, detail='Recorded workflow outcome; root cause and environment are not established by this record.', created_at=row.created_at.isoformat(), commit_sha=row.commit_sha))
        if intent == 'readiness':
            response['readiness'] = 'review_required' if response['evidence'] else 'insufficient_evidence'
            response['text'] = 'Human review is required. These are historical advisory assessments, not a current release approval. Verify the exact commit, required CI checks and target environment, and obtain human approval.' if response['evidence'] else 'No recorded assessment for this repository and environment. I cannot determine release readiness.'
        elif response['evidence']:
            response['text'] = {'risk':'Here are the most recent recorded advisory assessments for this repository and environment.', 'incident':'Here are recent developer-confirmed or controlled-test experiences in this scope. Controlled tests are not production incidents.', 'workflow':'Here are recorded repository-level workflow outcomes. The available records do not establish a deployment environment.'}[intent]
        else:
            response['text'] = 'No matching recorded evidence is available for this question. I cannot establish a result without evidence.'
        response['suggestions'] = ['Show recent risks', 'Show previous incidents', 'Show workflow failures', 'Can we deploy?']
    return AdvisorResponse.model_validate(sanitize(response | {'evidence': [e.model_dump() for e in response['evidence']]}))
