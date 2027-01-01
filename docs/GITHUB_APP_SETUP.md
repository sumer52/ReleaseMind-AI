# ShipGuard GitHub App: private owner preview

This branch intentionally enables only **owner-only repository discovery**. The existing operator workspace and PAT webhook are unchanged. The new app does not analyze code, read deployment logs, write to memory, or give other users access to the operator dashboard. Do not publish it or install on an organization until tenant-scoped analysis, lifecycle revalidation, and real integration testing are complete.

## Configure a free, isolated staging environment

1. Use an isolated database (empty SQLite for disposable staging, or dedicated PostgreSQL for durable records). Never point staging at the production database or copy production secrets. Keep GitHub App disabled by default.
2. Serve the frontend and API through the same HTTPS origin. For Vercel use `/api/:path*` and `/health` rewrites to the **staging** backend, not production. The OAuth callback must be on the frontend origin so its HttpOnly cookie reaches the frontend's API calls. A staging build can also serve the compiled UI from the isolated FastAPI backend.
3. In GitHub → Settings → Developer settings → GitHub Apps, create a **private** app (Only on this account). Use a distinct staging name/slug, homepage set to the staging frontend URL, callback `https://YOUR_STAGING_FRONTEND/api/auth/github/callback`. Leave Request user authorization during installation unchecked: install first, then manually refresh OAuth from ShipGuard so the request has a valid browser-bound state.
4. Permissions: read-only Contents, Metadata, Pull requests, Actions, Deployments, Checks, Commit statuses. Select only personal test repositories. No write permissions, admin, organization or account scopes.
5. Webhook URL: `https://YOUR_STAGING_BACKEND/api/github/app/webhook`. Enable SSL verification and a new unique random 32+ character secret. Installation and installation-repositories events maintain revocations; push/PR/workflow/deployment events are deliberately ignored in this preview. Do not reuse or overwrite `GITHUB_WEBHOOK_SECRET` (legacy PAT integration).
6. Generate private key and client secret in GitHub. Enter values directly into staging Render Environment, never in chat, frontend variables, source files, or logs.

| Variable | Value |
|---|---|
| GITHUB_APP_ENABLED | true only for owner-only staging |
| GITHUB_APP_OWNER_ID | numeric GitHub user ID of the app owner |
| GITHUB_APP_ID | App ID |
| GITHUB_APP_SLUG | private GitHub App slug |
| GITHUB_CLIENT_ID | Client ID |
| GITHUB_CLIENT_SECRET | Client secret |
| GITHUB_APP_PRIVATE_KEY | PEM contents; escaped newlines supported |
| GITHUB_APP_WEBHOOK_SECRET | unique random secret |
| SESSION_SECRET | independent random secret, >=32 chars |
| FRONTEND_URL | exact HTTPS frontend origin, no trailing path |
| BACKEND_URL | staging backend URL |
| APP_MODE | demo for isolated staging; set a separate operator token |

7. Browse `/#connect-github` without an operator token. Sign in; install the private App in GitHub and choose an isolated personal repository. Return and select Refresh GitHub access. The user authorization API must list only repositories accessible to both owner and app. Disconnect removes the item from the preview; remove an installation grant in GitHub to revoke the actual GitHub access. Sign out and verify revoked sessions cannot read repository metadata.
8. Verify browser state mismatch/replay denial, nonowner denial, removal/suspend webhook, cross-origin POST rejection, and legacy webhook compatibility. Verify no user session can read the operator dashboard. Use an approved test account and repository before switching production or making the app public.

Production configuration and credential provisioning intentionally require separate approval. Render restarts may reset SQLite. No automated deployment or secret rotation should occur before backup and review.
