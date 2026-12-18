# Architecture

```mermaid
flowchart LR
  U[Developer / React] -->|Bearer operator token| API[FastAPI]
  G[GitHub push or pull request] -->|HMAC signed webhook| Q[Event queue records]
  Q -->|Background processing / retry| API
  API -->|Read-only compare / PR files| G
  API --> R[Risk engine]
  R --> D[(SQLite or PostgreSQL)]
  R -->|Recall from repo and env bank| H[Hindsight Cloud]
  H -->|Retrieved evidence| R
  R -->|JSON request / validated result| L[Groq]
  R -->|Advisory assessment with evidence| U
  G -->|Workflow / deployment outcome| API
  U -->|Verified feedback| API
  API -->|Retain verified experience / same document ID correction| H
  API --> D
```

## Data contracts
- `analyses`: sanitized preflight or diagnosis context, repository, environment, commit, structured risks, evidence, real latency.
- `experiences`: source-reported, developer-attested or controlled-test experiences, separate outcome, sync status and revision history.
- `workflow_runs`: observed GitHub status or isolated checker exit code, linked by repo + SHA when available.
- `webhook_events`: durable delivery ID, minimal event details, state/error. Dedupe by primary key, retry failed/queued; interrupted processing flagged on restart. An external durable job broker is needed for production-scale exactly-once effects.

## Hindsight design
Bank prefix + SHA-256 of exact repository/environment isolates experience. `GET .../config` checks bank existence and `PUT .../banks/{id}` creates missing banks. `POST .../memories/recall` retrieves prior evidence. `POST .../memories` uses synchronous retain and stable document ID. User-corrected memories replace document content, preserving older values only in local database revision history. `POST .../reflect` synthesizes patterns. Provider errors do not silently fall back to local memory in live mode. No claims of verified root cause based solely on an LLM output.

## Demo vs live
Offline deterministic controls use lexical matching and fixed bundled subprocess, never pretend to be a model. Live uses documented HTTP adapters. Provider credentials and authorization have to be supplied and validated by the operator. Model risk output is schema-validated; claimed evidence IDs not returned from the provider are removed. All input is untrusted; no generated command execution.

## API
`GET /health`, `/api/status`, `/api/dashboard`, `/api/analyses`, `/api/memories`, `/api/runs`, `/api/events`, `/api/benchmark`; `POST /api/analyze`, `/api/analyses/{id}/feedback`, `/api/memories/{id}/retry`, `/api/memories/{id}/correct`, `/api/dataset/import`, `/api/demo/{case}/{action}`, `/api/reflect`, `/api/events/{id}/retry`, `/api/github/webhook`. Live protected routes require operator Bearer token except health and signed webhook.

## Integration documentation
- Hindsight: https://hindsight.vectorize.io/
- Groq API: https://console.groq.com/docs/overview
- GitHub Webhooks: https://docs.github.com/en/webhooks
- GitHub REST API: https://docs.github.com/en/rest
- Supabase database connections: https://supabase.com/docs/guides/database/connecting-to-postgres

`GET /api/repositories` returns allowlisted repository activity, not proof of GitHub authentication. The optional CI-only receiver requires its own HMAC secret.

`POST /api/analyze/compare` evaluates an identical validated request twice with use_memory false/true. Optional observed_run_id on feedback verifies recorded repo and outcome consistency; a human attests causality. No automatic remediation.
