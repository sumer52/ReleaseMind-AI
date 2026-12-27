# ReleaseMind AI (now ShipGuard AI) — Stitch integration verification (18 December 2026)

## Verified locally

- 31 backend tests passed, covering real local contract-check execution, learning, webhook signature validation, provider response contracts, protected queries, and repository details.
- Vite production build passed with the supplied Stitch-inspired dark teal UI.
- Headless Chromium rendered all twelve screens using an isolated FastAPI/SQLite demo server. No JavaScript page exceptions were observed. Six representative pages passed a 390 px mobile horizontal-overflow check.
- Local fixture analysis and controlled learning produced real API/database records and a visible report. The screenshots and temporary database are not part of this release.
- External credential probe: Hindsight bank-list request returned HTTP 200. Groq model-list request returned HTTP 403; earlier user audit reported HTTP 401. Full live inference, retain/recall/reflect and GitHub webhook operation were not verified against the user's account.

## Deployment instructions

- Private repository: https://github.com/sumer52/ReleaseMind-AI (created; source upload requires repository-specific connector authorization).
- Backend: Render Python service, root repository directory, build `pip install -r backend/requirements.txt`, start `uvicorn backend.app.main:app --host 0.0.0.0 --port $PORT`, health check `/health`.
- Vercel: import the repository, root directory `frontend`, Vite preset, build `npm run build`, output `dist`. Set `VITE_API_URL` to the backend URL and backend `CORS_ORIGINS` to the exact production frontend origin.
- A protected hosted demo uses `APP_MODE=demo`, a randomly generated `APP_ACCESS_TOKEN`, and `ENABLE_CONTROLLED_DEMO=true`; SQLite on a free ephemeral host may reset. It is not a live LLM demo.
- Real cloud mode requires rotated `GROQ_API_KEY` and `HINDSIGHT_API_KEY` as backend secrets, a strong access token and a configured repository or controlled lab. GitHub automated analysis additionally requires scoped read token, allowlist and HMAC secret. Keep all keys out of the repository, ZIP, and VITE_ variables.
- Use a dedicated persistent PostgreSQL database if records must survive backend restarts. Neither unrelated project databases nor existing hosting projects should be changed.
- Run `scripts/live_smoke.py` with newly issued keys on an authorized isolated bank, then verify actual webhook delivery, before judging the integration live. The benchmark remains an offline controlled evaluation, not proof of production risk improvement.

The package deliberately omits the research replication files without confirmed redistribution rights. Dataset provenance and original public source links remain in the documentation.

Repository deployment stores the same licensed CSV files losslessly compressed as .csv.gz; the backend supports either form.
