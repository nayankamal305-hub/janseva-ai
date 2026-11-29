# State-scheme data pipeline (Kamal, 2026-11-29 7:05-7:06am voice notes)

Goal: for EVERY state/UT (36), per scheme, the verified direct official apply page. Ship all batches together in ONE tested release (parent 7:04am), with the new "welfare" category (approved 7:04am).

## Discovery layer: MyScheme (myscheme.gov.in), per Kamal
- robots.txt allows fetching (User-agent: * Allow: /). Copyright Policy: material may be reproduced free of charge, accurately, not derogatory/misleading, with prominent source acknowledgment. Our cards already carry per-scheme source + link-outs + verified date. Compliant.
- Pages are Next.js SPA, JS-rendered -> harvest via CLOUD BROWSER (config-c, rarely blocked), offline snapshot into data files. Never a live runtime dependency.
- api.myscheme.gov.in is private: in-page fetch returns {"message":"Forbidden"} without the SPA's headers. Do NOT reverse-engineer it. Use the DOM path below (proven 2026-11-29).

## Proven DOM harvest procedure (cloud browser)
1. acquire config-c lease.
2. navigate-and-read https://www.myscheme.gov.in/search/state/<StateName> (e.g. Bihar) -> wait ~4s -> execute-js: collect a[href*="/schemes/"] -> list of {name, url, slug}.
3. Per scheme (paced, ~1 per 6-8s): navigate -> wait ~5s -> execute-js extract:
   - title, state, tags (category chips in header area)
   - tab click "Application Process" (leaf element exact text) -> read following section text (starts "Online"/"Offline" + steps)
   - tab click "Sources And References" -> collect external links (filter out myscheme/digitalindia/ux4g)
   - Documents Required section text
4. Raw harvest -> data/myscheme-harvest/<state>.json (unverified raw).
5. Curate top schemes per state (flagships first) -> verify each apply URL live (web_fetch; NIC-blocked -> browser) -> <state>.json in THIS dir (verified only) with per-link evidence + excluded list with reasons.

## File formats
- data/state-schemes/<state>.json: {"state","curated_on","rule","schemes":[{slug,name,benefit,link,source,state,category,priority,verified,...}],"excluded":[{name,url,reason}]}
- Fields match sevadmin.upsert_scheme -> import is one loop over the admin catalog POST (or a tested boot loader, TBD in the release).

## Categories (current): agriculture, business, education, employment, health, pension, scholarship.
- Welfare cash-transfer schemes (Ladki Bahin, Kanya Sumangala, Lakshmir Bhandar...) fit none -> category "" (shows under All) until "welfare" ships.

## Blocked-portal queue (verify via cloud browser later)
- UP: scholarship.up.gov.in, sspy-up.gov.in, diupmsme.upsdc.gov.in (CRAWL_TIMEOUT/UNKNOWN x2)
- Bihar: sspmis.bihar.gov.in, 7nishchay-yuvaupmission.bihar.gov.in
- MH: jeevandayee.gov.in (also offline enrollment via Arogya Mitra)

## Order (parent 7:03/7:04): Maharashtra, UP, Bihar, WB done -> MP, Tamil Nadu, Rajasthan, Karnataka, Gujarat, Andhra, Telangana, Odisha, Kerala, Jharkhand, Assam, Punjab, Chhattisgarh, Haryana, Delhi, J&K, Uttarakhand, HP, then the rest + UTs.

## Progress
- 2026-11-29: MH 5, UP 1, BR 4, WB 3 = 13 verified schemes. MyScheme feasibility validated + terms green.
