# Release Advisor

The advisor is a read-only conversational entry point to the existing release intelligence workflow. It does not replace Risk Analyzer, Hindsight retention, or human release approval.

## Flow

1. Choose an authorized repository and environment.
2. Ask a question about a risk assessment, prior experience, observed workflow, release readiness, or supported deployment concept.
3. The authenticated `POST /api/advisor/chat` validates the scope, routes the intent, and reads only relevant stored records. It returns a typed answer, evidence references, one validated follow-up focus, and an optional navigation action.
4. Follow-up questions resolve the focus from storage again, not from untrusted client-side assistant text. Changing scope or starting a new conversation clears the focus in the UI.
5. If evidence is missing or the request is out of scope, the advisor asks for clarification instead of inventing an answer.

## Evidence rules

- An analysis is advisory and can be stale; it cannot approve deployment.
- A workflow status is observed evidence, but workflow records do not store an environment and are clearly labeled repository-scoped.
- Source-reported candidate experiences are unverified, even when a dataset contains a proposed action. Controlled-test and developer-confirmed records preserve their provenance.
- The advisor is deterministic and supports a bounded set of English release-intelligence intents; it is not an unrestricted general-purpose LLM. It does not call Groq or Hindsight directly: existing analyses retain their original provider labels. It has no commands, write tools, or deployment controls.
- The current conversation is held in the browser component; it is not cloud-persisted. No additional data retention is introduced.
- Topic-specific memory and analysis requests search at most the newest 100 scoped records. An unmatched request returns a missing-evidence message, not an unrelated match.

## Example request

```json
{
  "repository": "owner/repository",
  "environment": "staging",
  "question": "What is my latest risk?",
  "focus": null
}
```

An answer includes `intent`, `answer`, `evidence`, `focus`, `action` and `suggestions`. Access uses the existing workspace bearer-token policy and authorized-repository allowlist.

## Verification

Run `python -m pytest backend/tests -q` and `npm run build` from `frontend`. The advisor tests cover intent routing, follow-up references, scope rejection, workflow filtering, no automatic mutation, absent evidence, and redaction. Hosted credential operation is a separate verification step.
