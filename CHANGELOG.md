# Changelog

## Unreleased

### Changed

- The East Texas page now names its area as East Texas instead of "Tyler · Smith County area", at Ralph's request (Dec 23: "Yes, East Texas"), to match his posts, which cover East Texas in general. The page's description and the home page card say East Texas too. Tyler's hourly forecast and the rest of the page are unchanged.
- Tuesday, Dec 22 midday refresh of both daily pages: East Texas now has NWS Shreveport's evening and overnight storm timing (storms near sunset, a second line with the cold front around midnight), the two Slight risk areas, Tyler's hourly forecast for this afternoon and tonight, Wednesday's Wind Advisory and updated Christmas Eve lows; the NM page has the 6 to 8 inches of new snow reported near Sipapu by midday, NWS Albuquerque's storm totals and remaining snow amounts, reported totals so far including Tuesday's SNOTEL estimates, updated Wednesday and Wednesday night lows for the mountain towns (Angel Fire -13, Red River -11), the Cold Weather Advisory and refreshed travel notes, including the Taos County Sheriff's Office notice on snow-packed, icy roads.
- Monday, Dec 21 refresh of both daily pages ahead of Tuesday's storms: East Texas now has the Storm Prediction Center's Slight risk for all of East Texas Tuesday afternoon and night, NWS Shreveport's storm timing, Tyler's hourly Tuesday forecast, and the Christmas Eve hard freeze, plus an explainer on why the risk is higher south of I-20; the NM page has NWS Albuquerque's Winter Storm Warning and advisories with snow amounts, Tuesday and Wednesday highs and lows for the mountain towns, wind, travel by route, Monday's snowpack and ski reports, plus an explainer on why Wednesday night drops below zero.
- CLAUDE.md's agents line now says the shared agents are linked into the PC's `.claude/agents` folder from a local clone of `claude-agents` (done Dec 18), so pulling that repo updates them; cloud sessions and routines still do each step themselves.
- Friday, Dec 18 refresh of both daily pages ahead of Christmas week: East Texas now has the Storm Prediction Center's latest Tuesday severe area (Ark-La-Tex south toward Houston, afternoon into Tuesday night), Christmas Eve freeze lows and the small snow chances to the north; the NM page has NWS Albuquerque's Monday night to Wednesday winter storm timing, snow amounts, wind, road timing and updated snowpack and ski reports.

### Fixed

- Phones: both daily pages and the home page read more easily at phone width (checked at 360 and 412 px). The four page links share one row under a smaller logo, section notes sit under their titles, each day in the week ahead puts its words across the full width under the day and temperatures, the key fact cards stack one per row, and the hourly cards go two across on the narrowest phones. Layout lives in `assets/style.css`, so the daily rebuilds keep it.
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
