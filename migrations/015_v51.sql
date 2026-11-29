-- v5.1: curated all-states scheme data. apply_mode distinguishes online apply pages from
-- offline processes (camps, village organisations, hospital desks) so the UI never fakes a link.
ALTER TABLE schemes ADD COLUMN apply_mode TEXT DEFAULT 'online';
ALTER TABLE schemes ADD COLUMN apply_process TEXT DEFAULT '';
