import re,hmac,hashlib,json
from typing import Any
# Heuristic defense-in-depth; never promise perfect secret detection.
PATTERNS=[
    (re.compile(r'(?i)\b(gh[pousr]_|github_pat_|hsk_|gsk_|sk-)[A-Za-z0-9_\-]{12,}'), '[REDACTED_TOKEN]'),
    (re.compile(r'(?i)(\b(?:[\w-]*(?:api[_-]?key|token|secret|password|passwd|database[_-]?url|authorization)[\w-]*)\s*[:=]\s*)(?:"[^"\n]+"|\'[^\'\n]+\'|[^\s,;]+)'), r'\1[REDACTED]'),
    (re.compile(r'(?i)(?:postgres(?:ql)?|mysql|mongodb(?:\+srv)?|redis)://[^\s\"\']+'), '[REDACTED_CONNECTION_URL]'),
    (re.compile(r'(?i)bearer\s+[A-Za-z0-9._~+/=-]{8,}'), 'Bearer [REDACTED]'),
    (re.compile(r'-----BEGIN [^-\n]+ PRIVATE KEY-----[\s\S]*?-----END [^-\n]+ PRIVATE KEY-----'), '[REDACTED_PRIVATE_KEY]'),
    (re.compile(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b'), '[REDACTED_EMAIL]'),
]
def redact(s:str)->str:
    for p,r in PATTERNS:s=p.sub(r,s)
    return s

def sanitize(v:Any)->Any:
    if isinstance(v,str):return redact(v)
    if isinstance(v,dict):return {k:sanitize(x) for k,x in v.items()}
    if isinstance(v,list):return [sanitize(x) for x in v]
    return v

def verify_signature(secret:str,body:bytes,header:str)->bool:
    # GitHub sends 'sha256=<hex>'; Vercel/Render send the bare hex digest.
    # Accept both spellings of the same HMAC; anything else is rejected.
    if not secret or not header:return False
    supplied=header.removeprefix('sha256=')
    if not re.fullmatch(r'[0-9a-fA-F]{64}',supplied):return False
    correct=hmac.new(secret.encode(),body,hashlib.sha256).hexdigest()
    return hmac.compare_digest(correct,supplied.lower())

def sensitive_path(path:str)->bool:
    p=path.lower().split('/')[-1]
    return p=='.env' or p.startswith('.env.') or p.endswith(('.pem','.key','.p12','.pfx')) or p in {'secrets.json','credentials.json','id_rsa','id_ed25519'}
