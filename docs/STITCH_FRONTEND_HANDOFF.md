# Google Stitch integration handoff

The supplied Google Stitch export contained 12 static screen designs. This version adapts those layouts and design tokens into working React screens connected to the existing FastAPI backend, with real loading, empty and error states. It does not carry the sample dashboard numbers from the mockups. Set VITE_API_URL to the allowed API origin when hosting separately.

| Screen | Live API mapping |
|---|---|
| Landing | Public product introduction, workspace link |
| Workspace access | Session-only operator token; API status authorization |
| Overview | GET /api/status, GET /api/dashboard |
| Repositories | GET /api/repositories; server allowlist in .env |
| Repository detail | GET /api/repositories, /api/analyses?repository=, /api/runs?repository=, /api/memories?repository= |
| Risk Analyzer | POST /api/analyze, POST /api/analyze/compare, GET /api/analyses, POST /api/analyses/{id}/feedback |
| Analysis report | GET /api/analyses/{id}, POST /api/analyses/{id}/feedback |
| CI/CD History | GET /api/runs, GET /api/events, POST /api/events/{id}/retry |
| Memory Explorer | GET /api/memories, POST /api/reflect, POST /api/dataset/import, POST /api/memories/{id}/correct, POST /api/memories/{id}/retry |
| Learning Lab | GET /api/demo/cases, POST /api/demo/{case}/{baseline,learn,predict} |
| Benchmarks | GET /api/benchmark (offline report only; optional cloud benchmark via CLI) |
| Settings | GET /api/status; operator token session; server environment configuration |

All protected requests use Authorization: Bearer APP_ACCESS_TOKEN if configured. Keys for provider integrations stay server-side. Repository management and cloud connection setup are server configuration rather than arbitrary browser credential editing. Status shows configured, not verified; use scripts/live_smoke.py. Use loading, empty, failure and retry states. Do not display sample metrics as real.

Keep the twelve screens, dark obsidian palettes, high contrast, restrained teal accents, reduced-motion support, mobile navigation, and evidence-focused design. Any generated decorative illustrations should be original. Test the final Stitch interface using real API responses before deployment.
