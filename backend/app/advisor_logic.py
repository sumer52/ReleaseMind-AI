"""Read-only release conversation routing; no model-selected tools or writes."""
import re

CONCEPTS = {
    "ci":"Continuous integration runs automated build and test checks whenever changes are integrated. Passing CI is useful evidence, not automatic approval to deploy.",
    "ci/cd": "Continuous integration runs automated checks on changes. Continuous delivery prepares verified changes for release; deployment is a separate controlled step.",
    "rollback": "A rollback restores a previously known-good version. Confirm compatibility with current data and migrations, use the approved recovery procedure, and verify service health afterward.",
    "health check": "A health check tests whether a service is available. A readiness check determines whether it can safely accept traffic.",
    "migration": "A database migration changes schema or data. Test against a disposable copy, check backward compatibility, and plan recovery before production.",
    "webhook": "A webhook sends an event notification to another service. ShipGuard verifies signed GitHub events before recording them.",
    "hindsight": "Hindsight is ShipGuard's configured experience-memory provider in live mode. A stored or recalled record is not proof that the same failure will happen again.",
    "risk": "A risk assessment is an advisory estimate based on available evidence, not an observed deployment outcome or a release approval.",
    "groq": "Groq is the configured reasoning provider in live mode. ShipGuard validates its risk-analysis output against a structured schema.",
    "deployment": "Deployment releases an application version to an environment. Passing CI is one gate, not a guarantee of production safety.",
    "preflight": "Preflight reviews a proposed change before release; it identifies potential risks and checks, rather than confirming a failure.",
}

def classify(question, focus=None):
    q = " ".join(question.casefold().split())
    if re.fullmatch(r"(hi|hey|hello|good (morning|afternoon|evening))[!. ]*", q):
        return "greeting", None
    if re.fullmatch(r"(thanks|thank you|okay|ok|got it)[!. ]*", q):
        return "acknowledgment", None
    if re.search(r"^(?:can|could|would|will) you (?:deploy|merge|rollback|execute|trigger|delete|push|run)\b",q):
        return "action_boundary", None
    if not re.search(r"^(?:can|should|is it|am i|are we|how|what|why)\b", q) and (re.search(r"\b(?:execute|run|trigger|perform|apply|start|approve|merge|delete|deploy|rollback|push)\b.{0,50}\b(?:now|for me|production|command|automatically)\b", q) or re.match(r"^(?:deploy|merge|rollback|execute|trigger|delete|push)\b", q)):
        return "action_boundary", None
    if re.match(r"^(what (?:is|are|does)|define|explain (?:the meaning of)?)\b", q):
        for name in sorted(CONCEPTS, key=len, reverse=True):
            # A scoped question is not a general definition.
            if re.search(r"(?<!\w)" + re.escape(name) + r"(?!\w)", q) and not re.search(r"\b(my|our|latest|current|this|that|last|recorded|here)\b", q):
                return "concept", name
    if re.search(r"\b(?:can|should|safe|ready|approve)\b.*\b(?:deploy|release|ship|merge|production|rollout)\b|\b(?:go|no.go)\b|\b(?:release|deployment) readiness\b", q):
        return "readiness", None
    if focus and re.search(r"^(?:why|how|what checks|what should i do|next steps|show evidence|explain|more detail|and)\b",q) and not re.search(r"\b(?:latest|another|previous|other)\b",q) and not re.search(r"\b(?:workflow|memory|analysis)\b",q):
        return "followup", None
    if re.search(r"\b(?:what (?:failed|broke)|why (?:did|has|was).*(?:fail|break)|(?:failed|failure|failing) (?:run|workflow|deployment|build|ci)|workflow|ci (?:status|result)|last (?:run|failure|build|deployment))\b", q):
        return "workflow", None
    if re.search(r"\b(?:previous|past|historical|recurring|repeat|memory|memories|experience|known fix|learned|last incident)\b", q):
        return "memory", None
    if re.search(r"\b(?:why|how|what checks|next steps|what should i do|fix|verify|show evidence|explain|more detail|what about)\b|^and\b", q) and focus:
        return "followup", None
    if re.search(r"\b(?:risk|risks|analysis|assessment|report|preflight|recommendation|checks)\b", q):
        return "analysis", None
    if re.search(r"\b(?:help|what can you do|capabilities)\b", q):
        return "help", None
    return "clarify", None

def scope_conflict(question, repository, environment):
    # Never silently reinterpret a requested different scope.
    q = question.casefold()
    # Only owner/repository references, not URLs or file extensions.
    refs = re.findall(r"\b([a-z0-9_-]+/[a-z0-9_.-]+)\b", q)
    if any(ref != repository and ref not in {"ci/cd", "go/no-go"} for ref in refs):
        return True
    for env in ("development", "staging", "production", "ci"):
        if env != environment and re.search(r"\b(?:in|for|on|to|switch to)\s+" + env + r"\b", q):
            return True
    return False
