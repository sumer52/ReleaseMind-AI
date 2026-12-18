# ReleaseMind AI

**Learn from past deployment failures. Prevent repeated mistakes.**

ReleaseMind is a single-workspace, advisory-first DevOps agent built for HackWithHyderabad 4.0. It connects code changes, repository-scoped experience, risk recommendations and verified workflow outcomes. The UI and controlled lab work without API keys. Live mode uses real Hindsight Cloud and Groq integrations; GitHub automation is optional and requires an authorized repository and its own credentials. Provider functionality has not yet been verified end-to-end with your accounts.

## Run immediately (Windows)

Install Python 3.12 and Node.js 22+ first. Extract the ZIP, open the project root in PowerShell and run:

```powershell
powershell -ExecutionPolicy Bypass -File .\start.ps1
```

Open http://127.0.0.1:8000. The script creates `.env` from the blank `.env.example`, installs dependencies, builds React and starts FastAPI. Open **Learning Lab**, choose Listener contract conflict, and run the three steps. The backend runs a bundled safe checker and returns real exit codes; local memory is SQLite, **not Hindsight**. Do not claim this mode proves Hindsight integration.

Linux/macOS: `bash start.sh`. Alternatively start separate development servers:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements-dev.txt
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --reload --port 8000
# In another terminal:
cd frontend
npm ci
npm run dev
```

Then open http://localhost:5173. API docs in local demo: http://localhost:8000/docs.

## Turn on live mode AFTER adding keys

1. Copy `.env.example` to `.env` if it does not already exist; set actual credentials ONLY in `.env` (never paste them into frontend code, chat or source control).
2. Hindsight Cloud: get API key and base URL on Connect page. `HINDSIGHT_BANK_ID` is a prefix; app creates isolated banks named prefix + deterministic repo/environment hash. Key must permit reading/creating banks and retaining memories. Use a dedicated hackathon organization/prefix, not existing company memories.
3. Groq: create an API key, set `GROQ_API_KEY`, choose an available `GROQ_MODEL`. Default `llama-3.3-70b-versatile` uses JSON Object mode plus application schema validation.
4. Optional GitHub automation: create a fine-grained token with access only to your test repository: Contents read, Pull requests read, Actions read and Metadata read. Set `GITHUB_ALLOWED_REPOS=your-owner/your-repo`, `GITHUB_TOKEN`. Generate distinct random tokens:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(40))"
```

Set one as `APP_ACCESS_TOKEN` (required for live mode), and another as `GITHUB_WEBHOOK_SECRET` only if enabling GitHub automation. Live mode refuses to start without required credentials and lengths. `APP_ACCESS_TOKEN` is an operator login token, NOT your GitHub or AI provider token.
5. Optional DB: retain local SQLite for a local demo, or use a dedicated Supabase PostgreSQL connection string with SSL (`DATABASE_URL=postgresql://...?...sslmode=require`). Prefer a supported session pooler URI if your host cannot reach IPv6. Tables are created at startup; initial SQL provided under `backend/migrations/`. Do not reuse a database containing unrelated sensitive records.
6. Set `APP_MODE=live` and `ENABLE_CONTROLLED_DEMO=true` for the bounded lab; restart. For production disable the lab and use exact CORS origins. Enter dashboard access token in the prompt.
7. Run the following from project root using your virtualenv Python:

```powershell
.\.venv\Scripts\python.exe scripts\live_smoke.py
```

This makes real billable provider calls with a fresh Hindsight smoke-test bank. It fails if API access, actual retain, recall or valid Groq schema is missing. Smoke bank is not automatically deleted; you can inspect/delete it in Hindsight. Optional real benchmark, also billable:

```powershell
.\.venv\Scripts\python.exe scripts\live_benchmark.py --cases 2 --confirm-provider-usage
```

The live benchmark compares the same configured Groq model with and without recalled Hindsight data. Its small controlled cases are not representative production evidence. The local benchmark screen uses the separately generated offline report.

## Real GitHub integration

Copy `demo/test_repository/` into a fresh repository you own; keep `.github/workflows/contract.yml`. Set the exact repo in your allowlist, deploy the backend or expose a secure dev URL. In GitHub repo Settings > Webhooks, set Payload URL `https://YOUR_BACKEND/api/github/webhook`, content type `application/json`, and secret exactly `GITHUB_WEBHOOK_SECRET`. Select Pushes, Pull requests, Workflow runs, Deployment statuses. GitHub redelivery is safe for the same delivery ID; failed queued events may be retried from Deployments. GitHub integration reads changed files (first 30), workflow status, failed-job and step names. It does not download arbitrary log archives, post comments, edit code or block deployments.

Use PR branch and test repository only. Review the failed/passed CI jobs; record verified feedback with the actual run URL in Risk Analyzer. Webhook analysis uses environment `ci`; use the matching repository and environment for manual feedback and memory retrieval.

## Deploy

- Push sources to your own private GitHub repository. `.env`, virtualenv, node_modules, local database and research reference of unclear redistribution rights must stay out of Git. Inspect staged files before committing.
- Render: deploy `render.yaml` as a Blueprint or create Python web service from the root. Build `pip install -r backend/requirements.txt`; start `uvicorn backend.app.main:app --host 0.0.0.0 --port $PORT`. Set secret variables and exact frontend CORS origin; use a persistent Supabase database (Render free filesystem is not durable). Plan availability/cost is not guaranteed.
- Vercel: import same repo, root directory `frontend`, Vite preset, build `npm run build`, output `dist`. Set public `VITE_API_URL=https://your-api.onrender.com` and rebuild. Never set credentials with a VITE_ prefix. Connect GitHub webhook after backend is live.
- Verify `/health`, operator token, real webhook event, cloud retain/recall and run evidence. No cloud deployment was performed in this workspace.

## Verify locally

```powershell
.\.venv\Scripts\python.exe -m pip install -r backend\requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest backend/tests -q
.\.venv\Scripts\python.exe scripts\benchmark.py
cd frontend
npm run build
```

## Project map

- `backend/app`: FastAPI, SQLAlchemy SQLite/PostgreSQL, integration adapters, security, risk engine and webhook processing.
- `frontend`: responsive React/Vite/Tailwind dashboard, repository activity, learning lab, analyzer, run history, memory explorer, benchmarks and settings.
- `data`: original-source train split (5,443) and evaluation splits (2,823), research labels (375). Source provenance and restrictions in docs; do not hold evaluation answers in memory. Dataset labels are not independently verified.
- `demo/`: bounded checker and independent GitHub Actions starter.
- `scripts/`: offline benchmark, live smoke test and optional live benchmark.
- `docs/`: architecture, dataset report, verified test results, limitations and hackathon deliverables.

## Scope and safety

Advisory operator MVP, not a production multi-tenant SaaS. No automatic fixes, deployment gates, arbitrary commands or writes to GitHub. Heuristic secret redaction is not complete; use synthetic/authorized sanitized code. One operator token protects routes; add proper user auth, RBAC, organization-level tenant isolation, monitoring and durable external job queue for production. A Hindsight call error is reported rather than faked. Local controlled test labels, source-reported data and developer attestations are distinguished. See `docs/FINAL_AUDIT.md`.

## ReleaseMind version and repository receiver

ReleaseMind AI is an upgraded edition of the original independently generated DeployGuard MVP, with a narrow permitted adaptation of IncidentMind's JSON handling and a paired memory-comparison experience. See docs/CONTRIBUTIONS.md for precise provenance. The repository page lists actual activity counts for the server allowlist; it does not provision repositories or claim that GitHub credentials have been validated.

GitHub's preferred receiver URL is `/api/v1/webhooks/github` (the earlier `/api/github/webhook` remains supported). The optional `/api/v1/outcomes/ci` receiver accepts GitHub-style `workflow_run` and `deployment_status` events only. To enable it, configure an independent `OUTCOME_WEBHOOK_SECRET` and set that same secret on the CI-only GitHub webhook. Both receivers verify HMAC over the unmodified request body; duplicate run identifiers are stored once. Use the normal receiver unless you have a specific reason to split deliveries. An observed CI result alone does not prove a particular root cause or remediation. Use the verified feedback workflow to associate a fix and retain it as a developer-attested experience.

The optional receiver is disabled if its secret is not configured; no additional secret is necessary for the ordinary receiver. Changing the default repository/bank prefix creates new isolated demo memory scopes; existing account data is not migrated automatically. The project does not issue PR comments or merge/block deployments.

## Compare an incident or proposed change

Open **Risk Analyzer**. Choose pre-deployment or incident diagnosis, supply sanitized change/log context and select **Compare memory**. The application runs the same input twice and displays both actual assessments. Live mode makes two model requests; offline mode uses deterministic rules. The comparison is not a prediction-accuracy benchmark.

After analyzing, you can optionally link a recorded successful or failed CI workflow when submitting verified developer feedback. The API checks repository ownership and outcome consistency. The selected run proves only the observed CI status, not causation. The developer must verify the specific resolution before retaining it.

The frontend integrates the supplied Google Stitch dark teal visual design into functional React screens. It includes a public landing page, token login, overview, repositories, repository details, risk analyzer, analysis report, learning lab, deployments, memory explorer, benchmarks and settings. Static sample metrics were not copied into the live UI. See docs/STITCH_FRONTEND_HANDOFF.md and docs/STITCH_DESIGN_SYSTEM.md.

**Repository datasets:** the hosted repository stores the licensed datasets as losslessly compressed `*.csv.gz` files; the backend supports the compressed training CSV directly. The original local ZIP uses raw CSVs.
