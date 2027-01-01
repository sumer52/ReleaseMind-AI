-- Additive only. Existing production credentials/secrets are untouched.
CREATE TABLE IF NOT EXISTS user_installations (user_id VARCHAR(60) NOT NULL, installation_id VARCHAR(60) NOT NULL, created_at TIMESTAMPTZ, PRIMARY KEY (user_id, installation_id));
CREATE TABLE IF NOT EXISTS auth_sessions (id VARCHAR(64) PRIMARY KEY, user_id VARCHAR(60), expires_at TIMESTAMPTZ, revoked INTEGER DEFAULT 0, created_at TIMESTAMPTZ);
INSERT INTO user_installations (user_id, installation_id, created_at)
  SELECT user_id, id, created_at FROM github_installations
  ON CONFLICT (user_id, installation_id) DO NOTHING;
