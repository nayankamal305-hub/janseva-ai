-- v4.8: state-first scheme browsing (category + priority on schemes) and the government-jobs section.
ALTER TABLE schemes ADD COLUMN category TEXT DEFAULT '';
ALTER TABLE schemes ADD COLUMN priority INTEGER DEFAULT 0;
UPDATE schemes SET category='agriculture', priority=10 WHERE slug='pm-kisan';
UPDATE schemes SET category='health', priority=10 WHERE slug='pmjay';
UPDATE schemes SET category='pension', priority=10 WHERE slug='nsap-ignoaps';
UPDATE schemes SET category='education', priority=10 WHERE slug='nsp-scholarships';
UPDATE schemes SET category='employment', priority=10 WHERE slug='eshram';
UPDATE schemes SET category='business', priority=10 WHERE slug='udyam';
CREATE TABLE IF NOT EXISTS gov_jobs(
  id INTEGER PRIMARY KEY,
  uid TEXT UNIQUE,
  title TEXT,
  org TEXT,
  state TEXT DEFAULT '',
  kind TEXT,
  last_date TEXT,
  issued TEXT,
  link TEXT,
  source TEXT,
  source_url TEXT,
  fetched_at TEXT);
CREATE INDEX IF NOT EXISTS idx_gov_jobs_issued ON gov_jobs(issued);
