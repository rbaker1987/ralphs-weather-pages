# CLAUDE.md

Static weather pages for East Texas and the northern New Mexico mountains: plain HTML and CSS, no build step, hosted on Render. `data/today.json` holds the day's data and `tools/render.py` builds the pages.

## Agents

Use an agent whenever one fits. These are shared agents from the private `rbaker1987/claude-agents` repo. On the PC they're linked into `.claude/agents` from a local clone, so pulling that repo updates them. In cloud sessions and routines, where they aren't installed, do the step yourself following the same order. Agents can't call other agents, so the main session (or the routine) runs each chain in order. A repo agent in `.claude/agents` with the same name as a shared one would replace it here; this repo has none.

| Work                               | Agent(s), in order                                                                                            |
| ---------------------------------- | ------------------------------------------------------------------------------------------------------------- |
| Data for the pages                 | weather-data-collector                                                                                        |
| Page content and explainer cards   | forecast-writer (pattern-analyst first on a big event)                                                        |
| Facebook drafts                    | post-writer                                                                                                   |
| Building the pages                 | site-builder                                                                                                  |
| Before every push                  | page-checker (the private words cabin, Loma Linda and Lindale must not appear), secrets-guard, pre-pr-checker |
| Branches, commits, PRs, conflicts  | git-shipper, given the check results                                                                          |
| Every PR, before it's marked ready | changelog-writer                                                                                              |
| Before a merge                     | code-reviewer, then git-shipper merges only on Ralph's go                                                     |
| After a push or merge              | deploy-watcher                                                                                                |

## Git

- Work on a branch and open a draft PR with git-shipper; merge only on Ralph's go.
- Resolve review comments before a PR is merged or handed back to Ralph: address every review comment and mark each addressed review conversation resolved. Comments in the PR's main conversation have no Resolve button, so reply under each one saying how it was handled.
- Every PR adds its own entry under `## Unreleased` in `CHANGELOG.md` before it's marked ready (changelog-writer), not after the merge.
- Exception: a scheduled routine's data-only update (such as `data/today.json` and the pages rebuilt from it) goes straight to `main`, with no PR, after secrets-guard and page-checker pass. Layout, styles, scripts and anything else go through a PR.

## PR hand-off rules

Ralph's rules for any PR handed to him to merge:

- Mark it ready for review first. Never hand over a draft.
- Bring it up to date with the base branch, including everything merged since it was opened, and make sure CI passes on the updated branch.
- Give him the link to each PR that's ready to merge.
- Ralph merges PRs himself, by squash merge.
- Usage pacing: the usage week resets Thursday 2 AM Central. Early in the week, work lightly so scheduled routines have usage all week. Heavier repo work waits for leftover usage, mainly the Wednesday evening push.
