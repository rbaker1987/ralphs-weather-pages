# Changelog

## Unreleased

### Fixed

- NM page: the top of the page now opens with the day's highs across the mountain towns, worked out from the town table, so a visitor sees today's temperatures first. A big low from the forecast (like Saturday night's) now shows at the medium size so it isn't read as today's temperature. On phones the town table now keeps today's high and hides tonight's low instead (#7).
- Logo: the words are now drawn as shapes in the Anton font (SIL Open Font License), so the logo looks the same on every device and no longer depends on Impact being installed. Phones without Impact (Android, Linux) used to show "RALPH'S WEATHE", with the first word running into the lightning bolt.
- Contrast: menu links, the orange page label, panel headers, footer buttons, fact cards and the red high temperatures now meet the WCAG AA contrast level for small text. The current page in the menu is bold with a yellow underline.
- Long chips and hourly cards stay inside narrow phone screens, and hover lifts respect reduced motion (#3).

### Added

- Christmas week cards on both daily pages: East Texas gets storms Tuesday night, Dec 22, then the Christmas Eve and Christmas morning freeze odds and low snow chances; the NM page gets the Monday night to Wednesday winter storm, mountain snow amounts, road impacts and the cold that follows.
- CLAUDE.md with the agent map: which shared agent handles each kind of work, and a changelog entry inside every PR (#1).
- tools/validate.py, a standard-library check of today.json and the built pages (fields, icons, private words, page drift, broken local links), plus a .gitignore that keeps Python cache files out; a stray render.py cache file from #7 is removed (#2).
- Rule in `CLAUDE.md` to resolve review comments before a PR is merged or handed back: address each comment, mark each addressed review conversation resolved, and reply under comments in the PR's main conversation (#6).
- PR hand-off rules in `CLAUDE.md`: every PR handed to Ralph is out of draft, up to date with the base branch, passing CI and linked; plus usage pacing early in the week (#4).
- Live notices on both daily pages: active NWS alerts load when the page opens (NWS Shreveport's East Texas alerts; NWS Albuquerque's alerts for the Tusas, Jemez and Sangre de Cristo zones and the upper Rio Grande valley), and a note shows when the page is out of date. Both stay hidden when there is nothing to say or the alerts can't be reached.
