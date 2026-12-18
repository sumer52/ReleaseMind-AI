-- Initial schema for a dedicated ReleaseMind database. Run once if using manual migrations.
-- The application also creates missing tables at startup.
BEGIN;
CREATE TABLE IF NOT EXISTS analyses (
	id VARCHAR(40) NOT NULL, 
	repository VARCHAR(250) NOT NULL, 
	environment VARCHAR(40) NOT NULL, 
	commit_sha VARCHAR(100) NOT NULL, 
	phase VARCHAR(24) NOT NULL, 
	title VARCHAR(250) NOT NULL, 
	context JSON NOT NULL, 
	result JSON NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id)
);
CREATE INDEX IF NOT EXISTS ix_analyses_environment ON analyses (environment);
CREATE INDEX IF NOT EXISTS ix_analyses_commit_sha ON analyses (commit_sha);
CREATE INDEX IF NOT EXISTS ix_analyses_repository ON analyses (repository);
CREATE TABLE IF NOT EXISTS experiences (
	id VARCHAR(80) NOT NULL, 
	repository VARCHAR(250) NOT NULL, 
	environment VARCHAR(40) NOT NULL, 
	analysis_id VARCHAR(40) NOT NULL, 
	source VARCHAR(70) NOT NULL, 
	category VARCHAR(80) NOT NULL, 
	content JSON NOT NULL, 
	outcome VARCHAR(40) NOT NULL, 
	sync_status VARCHAR(30) NOT NULL, 
	sync_error VARCHAR(200) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id)
);
CREATE INDEX IF NOT EXISTS ix_experiences_environment ON experiences (environment);
CREATE INDEX IF NOT EXISTS ix_experiences_repository ON experiences (repository);
CREATE TABLE IF NOT EXISTS webhook_events (
	id VARCHAR(120) NOT NULL, 
	repository VARCHAR(250) NOT NULL, 
	kind VARCHAR(50) NOT NULL, 
	state VARCHAR(20) NOT NULL, 
	details JSON NOT NULL, 
	error VARCHAR(300) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id)
);
CREATE INDEX IF NOT EXISTS ix_webhook_events_repository ON webhook_events (repository);
CREATE TABLE IF NOT EXISTS workflow_runs (
	id VARCHAR(400) NOT NULL, 
	repository VARCHAR(250) NOT NULL, 
	commit_sha VARCHAR(100) NOT NULL, 
	name VARCHAR(250) NOT NULL, 
	status VARCHAR(30) NOT NULL, 
	source VARCHAR(40) NOT NULL, 
	url TEXT NOT NULL, 
	details JSON NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id)
);
CREATE INDEX IF NOT EXISTS ix_workflow_runs_repository ON workflow_runs (repository);
CREATE INDEX IF NOT EXISTS ix_workflow_runs_commit_sha ON workflow_runs (commit_sha);
COMMIT;
