# iBilik Group · AI Visibility & Website Command Center

Live dashboard: https://shirleygfg.github.io/ibilikgroupwebsitesdashboard/

- **GA4 and Search Console** data come from Windsor.ai. The GitHub Action `refresh` (`.github/workflows/refresh.yml`) runs `fetch_data.py` every 6 hours and commits the results to `data/`.
- Date presets: yesterday, last 7 / 28 / 30 / 90 days, this month, last month (Malaysia time), each compared with the previous period or the same period last year. Custom date ranges are only in the Claude dashboard.
- **AI answer tests, site audit, domain matrix, matrix sites**: `ai_visibility.json`, `site_audit.json`, `domain_matrix.json`, `matrix_sites.json`. These are updated weekly.
- The Windsor.ai API key is stored only as the repository secret `WINDSOR_API_KEY`. It is never in the page or the files.

This repository and site are public: anyone with the link can see the figures.
