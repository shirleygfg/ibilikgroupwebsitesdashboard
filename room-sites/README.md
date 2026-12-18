# Room-rental sites (weekly automation)

Builds and publishes the 13 iBilik room-rental sites. Runs every Friday 09:23 MYT from `.github/workflows/room-sites.yml`, or on demand from the Actions tab (Run workflow).

1. `scrape.py` re-reads the same areas and cities from ibilik.com location pages and saves `src/v2_rooms_latest.json`, a weekly snapshot in `src/snapshots/<date>.json` and `src/scrape_report.json`. Pages that cannot be read keep last week's figures and are listed in the report; if more than a third fail, nothing is published.
2. `sites_v3.py` rebuilds all sites into `out_v2/` (design, weekly rent trend from our own snapshots, AX files, sitemaps).
3. `deploy.py` publishes each site to its Netlify project (needs secret `NETLIFY_AUTH_TOKEN`) and pings IndexNow for domains that are live.
4. `gsc_report.py` writes `reports/gsc-near-miss-latest.json` and a dated markdown table (needs secret `WINDSOR_API_KEY`). Claude reads it weekly and drafts title, description and FAQ fixes for approval; nothing is changed on the sites without approval.

`seed.tar.gz` holds the logos, area photos, guides and the first data copy. KK and Putrajaya were merged into biliksewa.com.my and biliksewacyberjaya and only redirect.
