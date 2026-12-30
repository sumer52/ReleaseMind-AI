"""Grounded advisor responses from authorized, stored records only."""
from sqlalchemy import select,desc
from fastapi import HTTPException
from .models import Analysis,Experience,Run
from .security import redact
from .schemas import AdvisorAnswer,AdvisorEvidence,AdvisorFocus
from .advisor_logic import classify,scope_conflict,CONCEPTS

MODELS={'analysis':Analysis,'memory':Experience,'run':Run}
DEFAULT_SUGGESTIONS=['What is my latest risk?','Can I deploy safely?','Show previous experiences']

def text(value,limit=900):
    return redact(str(value or ''))[:limit]

def evidence(row,kind):
    if kind=='analysis':
        return AdvisorEvidence(kind=kind,id=row.id,title=text(row.title,240),provenance='Stored advisory assessment; '+text(row.result.get('reasoning_provider') or 'provider unknown',60))
    if kind=='memory':
        return AdvisorEvidence(kind=kind,id=row.id,title=text(row.content.get('title') or row.category,240),provenance=text(row.source,80)+' / '+text(row.outcome,60))
    return AdvisorEvidence(kind=kind,id=row.id,title=text(row.name,240),provenance=text(row.source,80)+' / '+text(row.status,40)+' / repository scope only')

def describe(row,kind,readiness=False,question=""):
    if kind=='analysis':
        risk=row.result.get('risk') or {}
        checks='; '.join(text(x,250) for x in (risk.get('checks') or [])[:5])
        if question.casefold().startswith(('why','show evidence')):
            return (f"The analyzer reported {text(risk.get('level') or 'unknown',30)} risk for {text(row.title,240)}: {text(risk.get('summary'))}\nEvidence quality recorded by the analyzer: {text(risk.get('evidence_quality') or 'unknown',40)}. "+text(risk.get('limitation') or 'Historical similarity and static checks are not proof of a confirmed incident.')+'\nReview the original report and current CI evidence before deciding to release.')
        if question.casefold().startswith(('what checks','next steps','what should i do')):
            return f"For {text(row.title,240)}, review: "+(checks or 'No specific checks were recorded; review the diff and current CI results.')+'\nAdvisory recommendation: '+text(risk.get('recommendation') or 'Validate the current commit in an isolated environment.')+'\nThese are reviewed checks, not automated actions.'
        summary=f"Recorded assessment ({row.created_at.strftime('%Y-%m-%d %H:%M')}): {text(row.title,240)}. Risk: {text(risk.get('level') or 'unknown',30)}. {text(risk.get('summary'))}"
        if checks:summary+='\nChecks to review: '+checks
        if risk.get('recommendation'):summary+='\nAdvisory recommendation: '+text(risk['recommendation'])
        if risk.get('limitation'):summary+='\nLimitation: '+text(risk['limitation'])
        return summary+'\nThis assessment is not a verified outcome or permission to deploy. '+('Confirm current commit, required CI checks, environment health and human approval before release.' if readiness else 'Open the report for the full context.')
    if kind=='memory':
        c=row.content or {}
        result=f"Stored experience: {text(c.get('title') or row.category,240)}. Source: {text(row.source,80)}. Outcome: {text(row.outcome,60)}."
        if c.get('root_cause'):result+='\nRecorded finding: '+text(c['root_cause'])
        if row.source in ('controlled_test','developer_confirmed'):
            if c.get('attempted_action'):result+='\nHistorical action (review, do not execute automatically): '+text(c['attempted_action'])
            if c.get('verification'):result+='\nRecorded verification: '+text(c['verification'])
            result+='\nHistorical evidence does not prove the same cause or fix applies now.'
        else:result+='\nSource-reported data has not been independently verified. Do not treat it as an approved fix.'
        return result
    return f"Recorded workflow: {text(row.name,240)}. Status: {text(row.status,40)}. Source: {text(row.source,80)}. Commit: {text(row.commit_sha,100) or 'not recorded'}.\nWorkflow records are repository-scoped, not environment-specific. A status alone does not establish root cause or deployment readiness."

def advisor_reply(db,req):
    q=text(req.question,2000)
    # Scope supplied by the user interface is mandatory and validated by the API.
    if scope_conflict(q,req.repository,req.environment):
        return AdvisorAnswer(intent='scope',answer='Select the requested repository and environment above, then ask again. I will not mix evidence across scopes.')
    intent,detail=classify(q,req.focus)
    simple={
        'greeting':'Hi! I can help explain deployment risks, prior incidents and verification checks.',
        'acknowledgment':'You’re welcome. Ask a follow-up whenever you are ready.',
        'action_boundary':'I can review evidence and recommend checks, but I cannot execute commands, change code, approve a release, or trigger a deployment.',
        'help':'Ask about your latest assessment, recorded workflow outcomes, past experiences or a deployment concept. I only use the selected workspace scope.',
        'clarify':'I need a more specific question. Are you asking about a risk assessment, a workflow failure, previous experience, or a deployment concept?',
    }
    # A typed focus ID is resolved from the database on every turn, never from
    # a client-provided assistant message. Disallowed/missing IDs look identical.
    with db.session() as s:
        focused=None
        if req.focus:
            kind=req.focus.kind
            model=MODELS[kind]
            stmt=select(model).where(model.id==req.focus.id,model.repository==req.repository)
            if kind!='run':stmt=stmt.where(model.environment==req.environment)
            focused=s.scalar(stmt)
            if focused is None:raise HTTPException(404,'Advisor context not found in selected scope')
        if intent in simple or intent=='concept':
            return AdvisorAnswer(intent=intent,answer=CONCEPTS[detail] if intent=='concept' else simple[intent],focus=req.focus,suggestions=DEFAULT_SUGGESTIONS)
        if intent=='followup':
            kind=req.focus.kind
            row=focused
        else:
            kind={'analysis':'analysis','readiness':'analysis','memory':'memory','workflow':'run'}[intent]
            model=MODELS[kind]
            stmt=select(model).where(model.repository==req.repository)
            if kind!='run':stmt=stmt.where(model.environment==req.environment)
            if kind=='run' and any(w in q.casefold() for w in ('fail','broke','break')):
                stmt=stmt.where(model.status=='failure')
            stmt=stmt.order_by(desc(model.created_at),desc(model.id))
            # Ask for a specific category rather than attaching an unrelated
            # latest record. All candidates remain confined to the same scope.
            topics=[x for x in ('migration','dependency','dependencies','runtime','health','configuration','authentication','database','port','timeout','security','network') if x in q.casefold()]
            if topics and kind in ('analysis','memory'):
                candidates=s.scalars(stmt.limit(100)).all()
                def relevant(item):
                    description=(item.title+' '+str(item.result.get('risk',{}).get('category',''))) if kind=='analysis' else (item.category+' '+str(item.content.get('title',''))+' '+str(item.content.get('root_cause','')))
                    return any(topic in description.casefold() for topic in topics)
                row=next((item for item in candidates if relevant(item)),None)
            else:row=s.scalar(stmt.limit(1))
        if row is None:
            missing={'analysis':'risk assessments','memory':'experience records','run':'matching workflow outcomes'}[kind]
            return AdvisorAnswer(intent=intent,answer=f'No {missing} are recorded in this scope. I cannot infer a result or declare a release safe.',action={'analysis':'analyze','memory':'memory','run':'workflows'}[kind],suggestions=DEFAULT_SUGGESTIONS)
        ref=evidence(row,kind)
        answer=describe(row,kind,intent=='readiness',q)
        if intent=='memory':
            answer='Most recent matching stored experience:\n'+answer
        return AdvisorAnswer(intent=intent,answer=answer,evidence=[ref],focus=AdvisorFocus(kind=kind,id=row.id),action={'analysis':'report','memory':'memory','run':'workflows'}[kind],suggestions=['Why is this relevant?','What checks should I review?','What is my latest risk?'])
