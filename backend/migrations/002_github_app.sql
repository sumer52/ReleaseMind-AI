-- Additive only; create_all also creates these. No existing table altered.
CREATE TABLE IF NOT EXISTS users (id VARCHAR(60) PRIMARY KEY, github_login VARCHAR(120), created_at TIMESTAMPTZ);
CREATE TABLE IF NOT EXISTS github_installations (id VARCHAR(60) PRIMARY KEY, user_id VARCHAR(60), account_login VARCHAR(120), created_at TIMESTAMPTZ);
CREATE TABLE IF NOT EXISTS connected_repositories (id VARCHAR(400) PRIMARY KEY, user_id VARCHAR(60), installation_id VARCHAR(60), full_name VARCHAR(250), private INTEGER, monitored INTEGER, created_at TIMESTAMPTZ);
CREATE TABLE IF NOT EXISTS deployments (id VARCHAR(400) PRIMARY KEY, repository VARCHAR(250), provider VARCHAR(40), environment VARCHAR(60), commit_sha VARCHAR(100), branch VARCHAR(200), status VARCHAR(40), url TEXT, details JSON, created_at TIMESTAMPTZ);
CREATE TABLE IF NOT EXISTS audit_logs (id VARCHAR(60) PRIMARY KEY, actor VARCHAR(120), action VARCHAR(120), detail JSON, created_at TIMESTAMPTZ);
