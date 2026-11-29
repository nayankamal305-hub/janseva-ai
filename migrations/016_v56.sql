-- v5.6: jobs depth (education levels derived from listing text, short factual summary,
-- documents from the source's own detail page; '' = "see official notice") and
-- results/admit-card kinds reuse the same table via the existing `kind` column.
ALTER TABLE gov_jobs ADD COLUMN levels TEXT DEFAULT '';
ALTER TABLE gov_jobs ADD COLUMN summary TEXT DEFAULT '';
ALTER TABLE gov_jobs ADD COLUMN docs TEXT DEFAULT '';
