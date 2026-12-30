# ShipGuard AI

An advisory AI release-intelligence prototype that helps developers assess change risk, recall relevant deployment experience and verify remediation outcomes.

[Project case study](https://sumer-ai-engineering-lab.vercel.app/projects/shipguard/) · [Developer portfolio](https://sumer-ai-engineering-lab.vercel.app/)

## Project snapshot

| Area | Overview |
| --- | --- |
| **Engineering focus** | GitHub webhook and change analysis, repository/environment-scoped memory, structured AI recommendations, CI evidence and developer-approved retention. |
| **Technology stack** | Python, FastAPI, React, Vite, Hindsight, Groq, GitHub webhooks and CI. |
| **Current scope** | Advisory prototype with operator access; no autonomous code changes, release enforcement or production actions. |

**Explore the repository:** [Architecture](ARCHITECTURE.md) · [Backend](backend/) · [Frontend](frontend/) · [Documentation](docs/) · [Delivery checklist](TASKS.md)

> Documentation and source manifest review only. Existing test results and deployment links are historical evidence; no new runtime verification or production promotion is implied.


> **Ship smarter. Release safer.**

ShipGuard AI is an advisory-first, self-learning DevOps assistant built for **HackWithHyderabad 4.0**. It analyses code changes before deployment, retrieves relevant operational experience from Hindsight, recommends safe checks and fixes through Groq, and records actual GitHub CI outcomes so developers can learn from verified resolutions.

**[Live application](https://shipguard-ai-sumer.vercel.app/)** · **[Backend health](https://releasemind-ai-api.onrender.com/health)** · **[Architecture](ARCHITECTURE.md)** · **[Test evidence](#verified-deployment-and-test-results)**

The interface uses a navy, azure and mint shield-and-release mark. Existing infrastructure endpoints and data namespaces remain compatible.

## The problem

Ordinary CI tells developers that a check failed. A generic chatbot can suggest a fix, but it does not automatically remember a repository's earlier verified deployment failures or associate them with actual workflow outcomes. ShipGuard brings these together in one workflow: **analyse → recall → recommend → verify → learn**.

The product helps a developer make an informed deployment decision; it does not automatically modify code, merge pull requests, or block production deployments.

## Main features

| Feature | What ShipGuard does |
| --- | --- |
| AI risk analysis | Reviews sanitised code changes and logs, identifies potential risks, and returns structured evidence-aware recommendations. |
| Long-term DevOps memory | Uses repository- and environment-scoped Hindsight Cloud banks to retain and recall operational experience. |
| Memory comparison | Runs the same proposed change with memory disabled and enabled, displaying both actual assessments side by side. |
| GitHub automation | Receives signed push, pull request, workflow-run and deployment-status events; retrieves authorised changes through a read-only GitHub token. |
| Intelligent fix recommendations | Suggests safe validation checks and human-approved fixes rather than executing arbitrary commands. |
| Continuous learning | Retains a resolution only with the appropriate verification context; a workflow result alone does not prove causation. |
| Learning Lab | Reproduces an isolated failure, verifies a known correction, retains it, and evaluates a distinct candidate. |
| Operational dashboard | Displays repository activity, risk analyses, workflow outcomes, webhook deliveries, memory and benchmark results from the backend. |

## How it works

1. A developer submits a sanitised change, or GitHub delivers an authorised repository event.
2. FastAPI validates the request, checks the allowlist, and collects relevant changed-file context.
3. Hindsight recalls scoped historical experience. Groq returns a schema-validated risk report and suggestions.
4. The developer reviews the findings and verifies the proposed resolution. GitHub workflow outcomes are recorded independently.
5. Verified experience is retained for future retrieval. A subsequent assessment can use that evidence to avoid repeating the same mistake.

```text
GitHub / Risk Analyzer
          |
          v
FastAPI -> validation + repository allowlist + risk checks
          |
          +--> Hindsight Cloud: retain / recall experience
          +--> Groq: structured risk assessment
          |
          v
React dashboard -> human review -> verified feedback -> memory
          ^
          |
Signed GitHub workflow and deployment outcomes
```

## Verified deployment and test results

**Last verified: 19 December 2026 (IST).** The frontend is deployed on Vercel and the FastAPI backend on Render. The live instance uses `openai/gpt-oss-120b` via Groq and Hindsight Cloud, with operator-token access.

| Integration / test | Observed result |
| --- | --- |
| Vercel frontend and Render backend | Live; authenticated dashboard and API connected |
| Groq live inference | Real structured risk reports returned, including baseline and memory-enabled assessments |
| Controlled learning | Bundled listener-contract checker failed with exit code 1; the verified correction passed with exit code 0 |
| Hindsight retain and recall | Experience synced successfully; six Hindsight evidence items retrieved in the live comparison |
| Distinct candidate | Memory-enabled analysis identified the conflict between proposed port 9090 and required port 8080 |
| Signed GitHub webhook | Ping returned HTTP 202 with `{"accepted":true,"ping":true}` |
| Actual GitHub push | Documentation-only commit on `releasemind/webhook-smoke-20261219` produced a completed analysis |
| Actual GitHub Actions outcome | Repository CI checks completed successfully and workflow events were recorded as Done in the dashboard |
| Automated regression checks | Backend tests and production frontend build passed |

The isolated webhook test used [commit `e901d438`](https://github.com/sumer52/ReleaseMind-AI/commit/e901d4380b6e2065a3f0011128e66286122a7a86) and [GitHub Actions run](https://github.com/sumer52/ReleaseMind-AI/actions/runs/50410261008). No test change was merged into the main branch.

One auxiliary branch-creation push exceeded the provider request-size limit (HTTP 413); the normal documentation push and completed CI outcome were processed successfully. The live demonstration verifies functionality on a small controlled case, **not general production prediction accuracy**.

## Hackathon demo walkthrough

1. Open the [live application](https://shipguard-ai-sumer.vercel.app/) and unlock the workspace using the operator token supplied privately by the project owner.
2. Open **Learning Lab**, select **Listener contract conflict** and run the baseline.
3. Select **Learn resolution**; review the failing/passing checks and Hindsight sync status.
4. Select **Compare results**; inspect the actual without-memory and with-Hindsight reports, and expand retrieved evidence.
5. Open **Repositories** or **Deployments** to inspect real GitHub activity, workflow outcomes and webhook delivery states.
6. In **Risk Analyzer**, submit a sanitised proposed change or incident for a paired assessment. Link a matching workflow outcome if submitting verified feedback.

The hosted service uses a free Render instance. It can take time to wake after inactivity. SQLite data can be reset by a restart or redeploy; Hindsight Cloud memories are stored externally. Run the controlled lab again when demonstration records are absent.

## Tech stack

| Layer | Technology |
| --- | --- |
| Frontend | React, Vite, Tailwind CSS; responsive dark teal Google Stitch-inspired interface |
| Backend | Python 3.12, FastAPI, SQLAlchemy, Pydantic |
| Reasoning | Groq API, GPT-OSS 120B, strict JSON schema validation |
| Memory | Hindsight Cloud |
| Data storage | SQLite for the MVP; PostgreSQL supported for durable deployment |
| Automation | GitHub REST API, HMAC-SHA256 webhooks, GitHub Actions |
| Hosting | Vercel (frontend), Render (backend) |

## Run locally

### Quick start

Install **Python 3.12** and **Node.js 22+**, then clone the repository (repository access is required):

```bash
git clone https://github.com/sumer52/ReleaseMind-AI.git
cd ReleaseMind-AI
```

**Windows PowerShell**

```powershell
powershell -ExecutionPolicy Bypass -File .\start.ps1
```

**Linux / macOS**

```bash
bash start.sh
```

Open http://127.0.0.1:8000. The script creates a local `.env` from `.env.example`, installs dependencies, builds React and starts FastAPI.

The default configuration is **demo mode**: deterministic local risk rules, local SQLite memory and the real bundled checker, without Groq or Hindsight calls. This is useful offline but is not proof of cloud integration.

### Separate development servers (Windows)

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements-dev.txt
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --reload --port 8000
# In a second terminal:
cd frontend
npm ci
npm run dev
```

Frontend: http://localhost:5173 · Local demo API docs: http://localhost:8000/docs

## Configure live mode

Copy `.env.example` to `.env`. **Never commit API keys, webhook secrets, access tokens or database credentials.** Set real values only in the server environment or your local ignored `.env`.

```dotenv
APP_MODE=live
APP_ACCESS_TOKEN=<unique-random-operator-token-at-least-32-characters>
DATABASE_URL=sqlite:///./releasemind.db
CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173

HINDSIGHT_BASE_URL=https://api.hindsight.ai
HINDSIGHT_API_KEY=<your-hindsight-key>
HINDSIGHT_BANK_ID=releasemind-hackathon

GROQ_API_KEY=<your-groq-key>
GROQ_MODEL=openai/gpt-oss-120b

ENABLE_CONTROLLED_DEMO=true
GITHUB_ALLOWED_REPOS=your-owner/your-repo
GITHUB_TOKEN=<repo-scoped-read-only-token>
GITHUB_WEBHOOK_SECRET=<distinct-random-webhook-secret>
OUTCOME_WEBHOOK_SECRET=
```

- Generate independent random operator and webhook secrets with `python -c "import secrets; print(secrets.token_urlsafe(40))"`. The operator token is for dashboard login, not an AI-provider or GitHub credential.
- The deployed model is **`openai/gpt-oss-120b`**. Explicitly set it in your environment; the original example's Llama model is no longer available on Groq's free/developer plans.
- Use the Hindsight base URL from your Cloud Connect page. The bank ID is a prefix: ShipGuard creates isolated banks from the repository and environment.
- GitHub automation is optional. Leave all three GitHub settings empty when using only the controlled lab. If configuring GitHub, use an exact repository allowlist and a fine-grained token with read-only Contents, Pull requests, Actions and required Metadata.
- For durable records use a dedicated PostgreSQL/Supabase connection string with SSL. Do not reuse a database with unrelated sensitive data. The local SQLite file is not a durable database on free Render.
- Keep the controlled lab enabled only for the hackathon or isolated demonstration instance. Restart the backend after environment changes. Live mode rejects missing required credentials.

### Validate with actual provider calls

```powershell
.\.venv\Scripts\python.exe scripts\live_smoke.py
.\.venv\Scripts\python.exe scripts\live_benchmark.py --cases 2 --confirm-provider-usage
```

The smoke script requires live mode, the controlled lab and an authorised GitHub repository/token. It exercises a fresh Hindsight smoke-test bank and valid Groq schema output, including retain, recall and reflect. For a lab-only setup, use the three live Learning Lab steps instead. It makes real provider calls and the bank is not automatically deleted. The optional live benchmark compares the same model with and without memory; provider quotas and charges can apply. The hosted live demonstration above is not a claim that a full live benchmark was run.

## Configure automatic GitHub webhooks

For a fresh authorised test repository, copy `demo/test_repository/` and retain its `.github/workflows/contract.yml`. Set that repository in the backend allowlist and configure the read-only token and HMAC secret.

In **GitHub repository → Settings → Webhooks → Add webhook**:

| Setting | Value |
| --- | --- |
| Payload URL | `https://YOUR_BACKEND/api/v1/webhooks/github` |
| Content type | `application/json` |
| Secret | The same server-side `GITHUB_WEBHOOK_SECRET` |
| SSL verification | Enabled |
| Events | Pushes, Pull requests, Workflow runs, Deployment statuses |
| Active | Enabled |

The older `/api/github/webhook` endpoint remains supported. An optional CI-only receiver, `/api/v1/outcomes/ci`, can use a separate `OUTCOME_WEBHOOK_SECRET` and its own GitHub webhook; it is not required for the normal receiver. Both validate HMAC over the unmodified request body. Duplicate delivery/run identifiers are handled safely.

GitHub analysis is intentionally bounded to the first 30 changed files; review the linked workflow if details are missing. Failed queued events can be retried via Deployments. In webhook analyses, use the matching repository and environment `ci` for feedback and retrieval. A recorded workflow outcome is not proof of a specific root cause; a developer must verify the fix before retaining it.

## Deploy your own instance

- **Render:** deploy `render.yaml` or create a Python web service from the repository root. Build: `pip install -r backend/requirements.txt`. Start: `uvicorn backend.app.main:app --host 0.0.0.0 --port $PORT`. Configure secrets in Render's Environment section and set exact frontend CORS origins.
- **Vercel:** import the repository, select `frontend` as the root directory, Vite preset, `npm run build`, and output directory `dist`. Set the public `VITE_API_URL=https://YOUR_BACKEND`. Never use a `VITE_` prefix for credentials.
- After deployment, verify `/health`, dashboard operator-token authentication, actual provider calls, signed GitHub delivery and recorded outcomes.

## Dataset and evaluation

The dataset pack contains **8,641 records**: 5,443 training-source rows, 2,823 evaluation rows and 375 research labels. The repository preserves the CSV data in losslessly compressed `.csv.gz` files. See [dataset documentation](docs/DATASET_REPORT.md) and [source notes](docs/DATASET_SOURCE_NOTES.md) for provenance and usage restrictions.

Training-source and evaluation records are separated to avoid answer leakage; the upstream labels are not independently verified deployment outcomes. Do not claim all 8,641 records are in Hindsight Cloud.

The bundled [offline benchmark](docs/benchmark_results.json) is a ten-case controlled evaluation across five service-contract types. It checks local rules and local memory mechanics; it does **not** measure independent production accuracy or live Groq/Hindsight performance.

## Tests and repository structure

```powershell
.\.venv\Scripts\python.exe -m pip install -r backend\requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest backend/tests -q
.\.venv\Scripts\python.exe scripts\benchmark.py
cd frontend
npm ci
npm run build
```

```text
backend/        FastAPI, database models, risk engine, providers, webhooks, tests
frontend/       React/Vite application and Stitch design integration
data/           Compressed training and evaluation datasets
demo/           Isolated service-contract checker and starter CI repository
scripts/        Offline benchmark, live smoke test, live benchmark
docs/           Architecture, provenance, dataset and hackathon documentation
.github/        GitHub Actions regression and frontend build checks
render.yaml     Backend deployment configuration
.env.example    Configuration template (no real credentials)
```

## Limitations and safety

ShipGuard is a single-operator, advisory MVP, not a production-grade multi-tenant SaaS.

- The free Render filesystem is ephemeral; local analyses and workflow records may reset. Persistent PostgreSQL and durable external job processing are recommended for production.
- Risk recommendations are advisory, and redaction is heuristic. Use only authorised, sanitised repository changes. External providers can receive sanitised context.
- Oversized changes can exceed provider request limits. One initial branch-creation event returned HTTP 413 during the integration test.
- Only a small controlled live comparison and actual push/CI delivery were verified. No claim of general prediction accuracy, production deployment safety or guaranteed hackathon award is made.
- The separate pull-request and deployment-status handlers are configured, but their end-to-end delivery was not independently exercised in the recorded smoke test.
- Rotate provider and repository credentials before expiration. Production use requires full user authentication, RBAC, tenant isolation, monitoring and a persistent database.

## Project provenance

ShipGuard AI extends the independently implemented DeployGuard/ReleaseMind MVP. The project includes a narrow permitted adaptation of IncidentMind's JSON-handling approach and a paired assessment experience inspired by its incident-intake and memory comparison flow. The original project is credited in [Contributions and provenance](docs/CONTRIBUTIONS.md); see that document for the owner's reported reuse permission, original contributions and attribution notes. Tools and AI assisted development. Verify competition reuse and submission rules independently.

The [earlier readiness audit](docs/FINAL_AUDIT.md) documents the pre-deployment state; the dated verified results above supersede its earlier pending cloud-integration status.
