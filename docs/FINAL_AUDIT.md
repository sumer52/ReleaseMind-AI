# Final readiness audit

## Ready to run without credentials
- Local dashboard, isolated three-step learning lab, SQLite persistence, advisory risk analysis, memory list and correction history, source-reported candidate import, benchmark screen.
- Automated local and mocked HTTP contract tests; a production frontend build.
- Backend/frontend deployment configuration; separate safe demonstration CI repository.
- Starter scripts, source attribution, architectural notes, pitch/demo guide, draft posts and deliverable checklist.

## Requires your accounts before submission
1. Configure Hindsight, Groq, GitHub repository allowlist/token and webhook secret. Set a unique operator access token. Do not commit real credentials.
2. Run the live smoke script, then a real retain → recall → reflect flow. Inspect the Hindsight bank and actual references; confirm the configured model supports JSON response mode.
3. Run a real GitHub Actions failure then a corrected run in the authorized demo repo. Record verified feedback and test a second distinct regression candidate. Check actual webhook event processing in the dashboard.
4. Provision PostgreSQL/Supabase and test persistence. Deploy backend and frontend; confirm live requests and exact CORS. Use the lab only on an isolated demo instance.
5. Run live benchmark against held-out controlled cases. Collect broader real deployment outcomes if time permits. Never present the offline toy result as cloud or production accuracy.
6. Use Band AI Desktop as required by the organizer; capture genuine activity, not fabricated usage. Publish and submit the official article, video and social deliverables, with accurate individual contributions.

## Limitations
- Single operator MVP. Not a public production multi-user service; no automatic merge, deployment blocking, arbitrary shell execution, or automated code modifications.
- Background work uses database-tracked jobs rather than a production external durable task broker. Repo/environment scoping reduces accidental memory crossover but is not full multi-tenant authorization.
- Redaction is heuristic. Only send authorized, sanitized test material to external providers.
- Live provider credentials, quota, API behavior, real webhook deliveries, Supabase/Render/Vercel were not verified. Keys alone do not guarantee service compatibility or deployment. The test scripts are provided to expose errors.
- Dataset labels are upstream claims, not independently validated deployment outcomes. Evaluation files are held out of import; the private research reference must not be redistributed publicly without permission.
- No hackathon submission, ranking or prize is guaranteed. Actual judged readiness depends on demonstrating the required integrations and complying with the event rules.

## ReleaseMind update
- Repository activity screen/API: new, allowlist-based, no fabricated connection status.
- Versioned GitHub webhook plus optional separately signed CI-only receiver: implemented; GitHub-style signed events and deduplication tested locally with mocked provider calls.
- Do not confuse completed workflow status with a verified fix; a human must confirm root cause and action before retaining a fix.
- Credentials, live Groq/Hindsight evidence and real GitHub deliveries remain blocked until operator configuration. The newer locally modified project described in the user's external audit was not supplied; this package uses the original independently implemented source.


## Hackathon edition
- PASS: automated regression tests, strict JSON decoder, paired memory comparison and outcome-link validation.
- PASS: production frontend build.
- BLOCKED: live credentials and end-to-end cloud integration, including actual GitHub event delivery, Supabase persistence and real provider benchmark.
- NOT RUN: final headless browser interaction tests (local browser executable unavailable); use the manual checklist.
- PENDING: genuine Band AI usage and required official submission materials.
- Design uses original React/CSS, not an exported Stitch design.
