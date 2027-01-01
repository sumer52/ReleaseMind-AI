# ShipGuard GitHub App setup (owner, one time)
1. GitHub → Settings → Developer settings → GitHub Apps → New GitHub App.
   Name: ShipGuard AI (slug becomes GITHUB_APP_SLUG). Homepage: https://shipguard-ai-sumer.vercel.app
2. Callback URL: https://releasemind-ai-api.onrender.com/api/auth/github/callback
   Enable "Request user authorization (OAuth) during installation".
3. Webhook URL: https://releasemind-ai-api.onrender.com/api/github/webhook
   Webhook secret: generate 32+ chars → GITHUB_WEBHOOK_SECRET.
4. Permissions (read-only): Contents, Metadata, Pull requests, Actions, Deployments, Checks, Commit statuses.
   Subscribe events: push, pull_request, workflow_run, deployment_status, installation, installation_repositories.
5. Generate a private key (.pem). Copy App ID, Client ID, Client secret.
6. Render → releasemind-ai-api → Environment, set:
   GITHUB_APP_ID, GITHUB_APP_SLUG, GITHUB_CLIENT_ID, GITHUB_CLIENT_SECRET,
   GITHUB_APP_PRIVATE_KEY (full PEM; \n escapes accepted), SESSION_SECRET (32+ random),
   FRONTEND_URL=https://shipguard-ai-sumer.vercel.app, BACKEND_URL=https://releasemind-ai-api.onrender.com
   Optional: VERCEL_TOKEN, VERCEL_TEAM_ID, VERCEL_WEBHOOK_SECRET, RENDER_API_KEY, RENDER_WEBHOOK_SECRET.
7. Redeploy backend, open ShipGuard → Repositories → Sign in with GitHub → Install app → select repos → Sync.
Never paste these values in chat or commit them. Users never create personal access tokens.
