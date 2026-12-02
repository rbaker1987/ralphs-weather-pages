# Ralph's Weather Pages

Static weather pages for East Texas and the northern New Mexico mountains.

- `/` landing page
- `/east-texas/` East Texas Weather (Tyler / Smith County area)
- `/nm-mountains/` Northern Mountains Report

Plain HTML and CSS, no build step. Hosted on Render as a static site (publish path `.`).

## Checks

Before pushing, run `python3 tools/validate.py` (add `--date YYYY-MM-DD` to also check the pages are for that day). It fails if `data/today.json` is missing a field or has one `tools/render.py` can't draw, if a private word slipped in, if the built pages don't match the data, or if a local link is broken. Tests: `python3 -m pytest tests`.
