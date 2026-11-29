-- v6.0b: operator work queue. An application can be claimed by one operator.
ALTER TABLE applications ADD COLUMN assigned_to INTEGER;
ALTER TABLE applications ADD COLUMN assigned_at TEXT;
