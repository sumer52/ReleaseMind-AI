# ShipGuard GitHub App setup (owner, one time)
1. GitHub → Settings → Developer settings → GitHub Apps → New GitHub App.
   Name: ShipGuard AI (slug becomes GITHUB_APP_SLUG). Homepage: https://shipguard-ai-sumer.vercel.app
2. Callback URL: https://shipguard-ai-sumer.vercel.app/api/auth/github/callback
   This must be the FRONTEND host, not the Render backend host: sign-in starts
   on the frontend, which proxies /api to the backend, and the OAuth nonce and
   session cookies belong to the frontend host. A backend-host callback would
   drop those cookies and sign-in would always fail the state check.
   Enable "Request user authorization (OAuth) during installation".
3. Webhook URL: https://releasemind-ai-api.onrender.com/api/github/app-webhook
   Webhook secret: generate a NEW 32+ char value → GITHUB_APP_WEBHOOK_SECRET.
   Do NOT overwrite the existing GITHUB_WEBHOOK_SECRET on Render: that belongs to the legacy PAT webhook, which stays untouched.
4. Permissions (read-only): Contents, Metadata, Pull requests, Actions, Deployments, Checks, Commit statuses.
   Subscribe events: push, pull_request, workflow_run, deployment_status, installation, installation_repositories.
5. Generate a private key (.pem). Copy App ID, Client ID, Client secret.
6. Render → releasemind-ai-api → Environment, set:
   GITHUB_APP_ID, GITHUB_APP_SLUG, GITHUB_CLIENT_ID, GITHUB_CLIENT_SECRET,
   GITHUB_APP_PRIVATE_KEY (full PEM; \n escapes accepted), SESSION_SECRET (new 32+ random, distinct from every other secret),
   GITHUB_APP_WEBHOOK_SECRET (from step 3), GITHUB_APP_ALLOWED_LOGINS=<owner-github-login> (public installation stays blocked until a login is listed),
   FRONTEND_URL=https://shipguard-ai-sumer.vercel.app, BACKEND_URL=https://releasemind-ai-api.onrender.com
   Optional: VERCEL_TOKEN, VERCEL_TEAM_ID, VERCEL_WEBHOOK_SECRET, RENDER_API_KEY, RENDER_WEBHOOK_SECRET.
7. Redeploy backend, open ShipGuard → Repositories → Sign in with GitHub (required) → Install app → select repos → Sync.
   Verify with the owner account first; only then add more logins to GITHUB_APP_ALLOWED_LOGINS.
Never paste these values in chat or commit them. Users never create personal access tokens.
