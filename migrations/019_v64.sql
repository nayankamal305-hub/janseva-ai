-- v6.4: operator messages to the citizen, inside the platform, tied to one application.
CREATE TABLE IF NOT EXISTS application_messages(id INTEGER PRIMARY KEY AUTOINCREMENT, application_id INTEGER, sender_admin_id INTEGER, sender_name TEXT, body TEXT, ts TEXT);
CREATE INDEX IF NOT EXISTS idx_am_app ON application_messages(application_id);
