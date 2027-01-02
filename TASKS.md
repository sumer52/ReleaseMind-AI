# Delivery checklist

- [x] FastAPI/SQLAlchemy backend; SQLite demo, PostgreSQL adapter/migration.
- [x] React/Vite/Tailwind responsive dashboard and controlled lab.
- [x] CI/CD dataset training/evaluation separation and source labeling.
- [x] Hindsight retain/recall/reflect HTTP adapters and bank isolation; mocked HTTP contract tests only.
- [x] Groq JSON Object API adapter and Pydantic validation; mocked HTTP contract tests only.
- [x] GitHub HMAC verification, event queue, read-only diff and run/step retrieval; mocked GitHub tests only.
- [x] Verified real local contract-check learning with SQLite; local offline benchmark.
- [x] Developer feedback, correction and sync retry endpoints; correction audit history.
- [x] Render/Vercel configs, independent GitHub test repo, start scripts, documentation.
- [ ] Set keys and run live smoke script (operator action).
- [ ] Validate real GitHub webhook and Hindsight recall on separate PRs.
- [ ] Verify Supabase/Render/Vercel cloud deployment (accounts needed).
- [ ] Run live benchmark, inspect individual evidence and compare results honestly.
- [ ] Use Band AI Desktop as required and record actual usage.
- [ ] Each team member publishes required article/social post/video and submits official deliverables.
- [x] Rebranded ShipGuard and added repository activity screen.
- [x] Added versioned webhook and optional separately signed CI outcome receiver.
- [ ] Configure dedicated live account keys; verify Groq HTTP 200, Hindsight evidence, actual CI outcomes and persistent database.

- [x] Added paired comparison, linked CI evidence and strict Markdown-fence JSON extraction.
- [x] Dark teal branding and accessible motion.
- [ ] Test final browser at desktop/mobile widths and all controls.

- [x] Integrated the supplied Google Stitch 12-screen design with real API responses; added repository detail and analysis report routes.
- [x] Headless Chromium smoke-tested all 12 screens and six mobile layout widths (390 px); no JS exceptions.
- [ ] Complete hosted deployment after repository authorization and verify live credentials.

- [x] Rebrand product UI, API metadata, documentation, and mark to ShipGuard AI; retain legacy data namespaces and hosted endpoints for continuity.

- [x] Matched the ShipGuard AI interface to the navy/azure/mint brand: shared shield, release arrow and check mark, favicon, touch icon and accessible responsive navigation.
- [x] Verified production frontend build and local demo browser smoke tests at 1440, 390 and 320 px widths.
- [ ] Merge reviewed logo/theme PR and verify existing production deployment.

- [x] Retested the current rename baseline: 32 local backend regression tests (including CORS compatibility) and offline benchmark completed.

- [x] Implemented read-only Release Advisor with typed, authorized evidence responses, scoped follow-up context and mobile conversation interface.
- [x] Added shared engineering workspace visual refinements, session lock, route loading and connection error states.
- [x] Added advisor regression coverage and CI browser, axe and Lighthouse audit scripts.
- [ ] Verify CI execution, review audit artifacts, confirm live authenticated integrations and deploy only after passing checks.


- [x] GitHub App/OAuth + risk/readiness/rollback/metrics/troubleshoot + deployment sync (PR #6, backend 47 passed)
- [x] Session/repository-access security hardening (isolated branch): typed+revocable sessions, browser-bound OAuth state, CSRF header, allowlisted GitHub App installation (public blocked), per-user installation links (no stealing), scoped deployments/metrics/risk, separate GITHUB_APP_WEBHOOK_SECRET (legacy webhook untouched); 66 backend tests passed, frontend build pass. Production merge pending approval; owner GitHub App setup still required.
- [ ] Production-readiness audit fixes (preview branch fix/prod-readiness-audit-20270102, not merged): OAuth callback returns to frontend host (cookie domain), rate-limiter budget only for authenticated callers + auth-failure cap + body-size cap + bounded limiter memory, HSTS/CSP tightening, webhook bare-hex signatures + malformed-payload 400s + allowlist-only deployment records, dashboard/metrics SQL aggregates + readiness formula fix, frontend fetch timeouts. CI (backend tests, build, Playwright/axe/Lighthouse) must pass on the PR before merge approval; owner GitHub App setup still required, callback URL is the frontend host.
