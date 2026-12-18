# Hackathon edition verification

- Backend automated tests: 28 passed, 2 dependency deprecation warnings.
- Production frontend build: passed (Vite).
- Paired analysis: checked same change data, memory toggle and same reasoning provider for both arms.
- Linked feedback: valid observed workflow linked; incompatible status, other repo and unknown run rejected.
- JSON object parser: strict complete-fence handling tested; rejects extra prose, malformed JSON and non-object responses.
- Local controlled subprocess, HMAC signatures, repository allowlisting, deduplication, persistence, source training import and memory correction: regression tests passed.
- Final browser interaction: not re-run; Chromium executable did not launch in this environment.
- Real Hindsight, Groq and GitHub: not verified with user's credentials. Provider HTTP contracts tested via mocks.
- Live Supabase/Render/Vercel: not verified.
- Offline benchmark is a toy controlled test, not proof of production accuracy; actual case data and limitations in BENCHMARK_REPORT.md.
