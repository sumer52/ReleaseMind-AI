from pydantic import BaseModel, Field, field_validator, ConfigDict
from typing import Literal
import re
class Strict(BaseModel):
    model_config=ConfigDict(extra='forbid',str_strip_whitespace=True)
class Change(Strict):
    path:str=Field(min_length=1,max_length=300)
    patch:str=Field(default='',max_length=12000)
class AnalyzeRequest(Strict):
    repository:str=Field(default='demo/releasemind',max_length=250)
    environment:Literal['development','staging','production','ci']='staging'
    title:str=Field(min_length=3,max_length=240)
    commit_sha:str=Field(default='',max_length=100)
    phase:Literal['preflight','diagnosis']='preflight'
    changes:list[Change]=Field(default_factory=list,max_length=30)
    notes:str=Field(default='',max_length=8000)
    use_memory:bool=True
    @field_validator('repository')
    @classmethod
    def repo_valid(cls,v):
        if not re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+',v) or any(p in {'.','..'} for p in v.split('/')):raise ValueError('Use owner/repository')
        return v.lower()
class Risk(Strict):
    level:Literal['low','medium','high','critical','unknown']
    category:str=Field(min_length=1,max_length=80)
    summary:str=Field(min_length=1,max_length=1200)
    affected_files:list[str]=Field(default_factory=list,max_length=20)
    checks:list[str]=Field(default_factory=list,max_length=10)
    recommendation:str=Field(min_length=1,max_length=2000)
    evidence_ids:list[str]=Field(default_factory=list,max_length=20)
    evidence_quality:Literal['none','limited','historical','verified']
    limitation:str=Field(default='',max_length=1200)
class Feedback(Strict):
    outcome:Literal['resolved','failed_attempt','no_issue']
    root_cause:str=Field(min_length=3,max_length=2000)
    attempted_action:str=Field(min_length=3,max_length=2000)
    verification:str=Field(min_length=10,max_length=2000)
    confirmed:Literal[True]
    observed_run_id:str=Field(default='',max_length=400)
class ImportRequest(Strict):
    repository:str='demo/releasemind'
    environment:Literal['development','staging','production','ci']='staging'
    limit:int=Field(default=30,ge=1,le=500)
    confirm:Literal[True]
class ReflectRequest(Strict):
    repository:str='demo/releasemind'
    environment:Literal['development','staging','production','ci']='staging'
    question:str=Field(default='What recurring deployment risks have been observed, and what checks are warranted?',min_length=3,max_length=1000)

class MemoryCorrection(Strict):
    root_cause:str=Field(min_length=3,max_length=2000)
    attempted_action:str=Field(min_length=3,max_length=2000)
    verification:str=Field(min_length=10,max_length=2000)
    reason:str=Field(min_length=10,max_length=1000)
    outcome:Literal['resolved','failed_attempt','no_issue']
    confirmed:Literal[True]

class AdvisorFocus(Strict):
    kind:Literal['analysis','memory','run']
    id:str=Field(min_length=1,max_length=400)

class AdvisorRequest(Strict):
    repository:str=Field(min_length=3,max_length=250)
    environment:Literal['development','staging','production','ci']='staging'
    question:str=Field(min_length=1,max_length=2000)
    focus:AdvisorFocus|None=None
    @field_validator('repository')
    @classmethod
    def advisor_repo_valid(cls,v):
        return AnalyzeRequest.repo_valid(v)

class AdvisorEvidence(Strict):
    kind:Literal['analysis','memory','run']
    id:str
    title:str
    provenance:str

class AdvisorAnswer(Strict):
    intent:Literal['greeting','acknowledgment','action_boundary','concept','readiness','workflow','memory','followup','analysis','help','clarify','scope']
    answer:str
    evidence:list[AdvisorEvidence]=Field(default_factory=list)
    focus:AdvisorFocus|None=None
    action:Literal['analyze','workflows','memory','report']|None=None
    suggestions:list[str]=Field(default_factory=list,max_length=3)
