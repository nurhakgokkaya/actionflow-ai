-- ActionFlow AI — PostgreSQL Schema Reference
-- Matches SQLAlchemy models in backend/app/models.py

CREATE TABLE IF NOT EXISTS meetings (
    id VARCHAR(36) PRIMARY KEY,
    title VARCHAR(180) NOT NULL,
    source_type VARCHAR(20) NOT NULL DEFAULT 'text' CHECK (source_type IN ('text', 'file', 'sample')),
    raw_notes TEXT NOT NULL,
    summary TEXT NOT NULL,
    decisions JSONB NOT NULL DEFAULT '[]'::jsonb,
    risks JSONB NOT NULL DEFAULT '[]'::jsonb,
    mode VARCHAR(32) NOT NULL DEFAULT 'smart-nlp',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_meetings_created_at ON meetings(created_at DESC);

CREATE TABLE IF NOT EXISTS tasks (
    id VARCHAR(36) PRIMARY KEY,
    meeting_id VARCHAR(36) NULL REFERENCES meetings(id) ON DELETE CASCADE,
    title VARCHAR(220) NOT NULL,
    assignee VARCHAR(100) NOT NULL DEFAULT 'Unassigned',
    due_date VARCHAR(60) NOT NULL DEFAULT '',
    priority VARCHAR(20) NOT NULL DEFAULT 'medium' CHECK (priority IN ('critical', 'high', 'medium', 'low')),
    status VARCHAR(20) NOT NULL DEFAULT 'todo' CHECK (status IN ('todo', 'in_progress', 'done')),
    category VARCHAR(40) NOT NULL DEFAULT 'General',
    rationale TEXT NOT NULL DEFAULT '',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_tasks_meeting_id ON tasks(meeting_id);
CREATE INDEX IF NOT EXISTS idx_tasks_status ON tasks(status);
CREATE INDEX IF NOT EXISTS idx_tasks_priority ON tasks(priority);
