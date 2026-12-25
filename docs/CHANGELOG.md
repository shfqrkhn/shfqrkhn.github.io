# Change log

Newest first. History only: a line here is never a rule.

- 2026-12-25: StashSensei's backup now holds the calculator values, and DrizzleDiva's saved copy holds the forecast log. Restore brings both back. Test: `builder/test_backup_completeness.py`.
- 2026-12-25: Settings keeps the Back up and Reset row of a removed page while its data is still on the device. Test: `builder/test_retired_saves.py`.
- 2026-12-25: PlaylistProf is also the Library's watch-and-learn page, the Library front page lists a References group, and Delete all data removes everything it saved. Test: `builder/test_modes.py`.
- 2026-12-25: SpoonSpool is also the Library's cook page; the Recipes shortcut and recipe search results open there; the recipes page is not retired yet. Test: `builder/test_modes.py`.
- 2026-12-25: A page can live inside another as a mode. LevelLore is also the Library's game-guides page, and its backup now keeps the spoiler choice. The old page stays live until the owner retires it. Tests: `builder/test_modes.py`, `converge/tests/LevelLore/test_p10_levellore.py`.
- 2026-12-25: ProjectPopQuiz's log export carries your question notes, NestEggNinja's plan file carries the ageing-cost inputs, and MellowMuffle's delete card says what a backup leaves out. Tests: `converge/tests/ProjectPopQuiz/test_p10_projectpopquiz.py`, `converge/tests/NestEggNinja/test_tax_year.py`.
- 2026-12-25: SpoonSpool's backup, restore and Delete now cover favourites, the cook log, units and every recipe's saved ticks and notes, and other recipes remember the metric setting. Test: `converge/tests/SpoonSpool/test_p10_spoonspool.py`.
- 2026-12-25: The care guides (WidgetWhisperer), the game list (BatteryBingo) and the workstation guide (TowerTinkerer) are also in the Library as data-only packs, and SlySolve's Lights and Dials play inside DiceDigest. The old pages stay live until the owner retires each one. Tests: `builder/test_moved*.py`, `test_portfolio_count.py`.
- 2026-12-24: The offline tests no longer hang: the test server's queue of 5 refused requests under load, so the worker never installed. Tests: `builder/test_offline_packs.py`.
- 2026-12-24: The home page lists PlanePeeper as version 0.9.0-single.5, matching the live flight map. Test: `builder/test_hub_external.py`.
- 2026-12-24: DrizzleDiva no longer says "Needs a connection." when opened in a hidden tab; it shows loading or keeps the last result and fetches when the tab becomes visible. Test: `smoke_drizzlediva.py` `hidden_first_load`.
- 2026-12-24: A Library quiz pack can be practised on its page. Save progress keeps an FSRS-5 review log on this device. The Library opens due course reviews at the practice section. No live pack is published yet. Tests: `builder/test_practice.py`.
- 2026-12-24: The Library can hold a guide or quiz as a data-only pack: the build checks it, each pack has its own page, and search finds the readable words without quiz answers. No live pack is published yet. Test: `builder/test_packs.py`.
- 2026-12-24: The two shelves are one Library. It shows where you left off and the reviews due today across the 16 courses, lists every shelf, and its search reads the text of lessons. The Library only reads saved progress; a course now also records when you last finished a chapter, so Continue follows reading. Old shelf links still open. ScrollShed is found under Library. Tests: `builder/test_library_shelf.py`, `test_course_index.py`, `test_review_rules.py`.
- 2026-12-24: The Library YouTube playlist sorter is v2.1.1: tied search results keep YouTube's order, the reopened Focus panel shows the settings in force, and a bad playlist link gets a message. Signed-in sorting is not tried. Test: `builder/test_library_items.py`.
- 2026-12-24: DrizzleDiva status notes that the 360 x 640 live checks passed. The page itself is unchanged.
- 2026-12-24: DrizzleDiva keeps a typed airport code only on the first airport in that search, so a later airport does not get the PlanePeeper link. Test: `logic.test.js` search stories, `smoke_drizzlediva.py` `search_airport`.
- 2026-12-24: DrizzleDiva search labels two hits apart when they share a name, region and country; a postal miss asks for the town; a three-letter airport search lists the airport first and keeps the PlanePeeper link. Test: `logic.test.js` search stories, `smoke_drizzlediva.py` `search_apart`, `search_postal`, `search_airport`.
- 2026-12-24: DrizzleDiva place search asks for up to 20 matches, and a province, state or country after the name keeps only those matches, so a shared name such as Hope BC can be found. Saved places stay capped at 8. Test: `logic.test.js` search, `smoke_drizzlediva.py` `search_region`.
- 2026-12-24: The home page lists PlanePeeper as version 0.9.0-single.3, matching the live flight map. Test: `builder/test_hub_external.py`.
- 2026-12-24: SpoonSpool has a dough calculator on its recipe list: pieces, weight and baker's percentages give grams of flour, water, salt and yeast. Test: `converge/tests/SpoonSpool/test_dough.py`.
- 2026-12-24: TrimTuck can lock a file with a passphrase (AES-256-GCM, on this device) and open it again. Test: `converge/tests/TrimTuck/test_lock.py`.
- 2026-12-24: StashSensei has two more calculators: the price of something as hours of work, and what is safe to spend each day until payday, both from figures you type. Test: `converge/tests/PennyPlanner/test_calculators.py`.
- 2026-12-24: BatteryBingo carries its game data once instead of twice (about 1.1 MB to 650 KB); a saved copy still includes the recovery snapshot. Test: `converge/tests/BatteryBingo/smoke_batterybingo_p2.py`.
- 2026-12-24: A failed restore now puts back every setting it can instead of stopping at the first one that refuses, and keeps its journal until all are back. SpoonSpool's delete-all no longer says "Deleted." when it deleted nothing after such a failure. YapYard no longer adds `#prompts` to the address on first load. Old app tests match the current screens again; harnesses for two retired apps are gone. Test: `converge/tests/test_backup_core.py`.

Kept as the record of a decision:

- 2026-12-22: Installed-app shortcuts open Tasks, Workout, Recipes and Radio. PdfLite holds the one stream scanner (IntelInsight and TrimTuck cores delegate). FSRS-5 and the KD-App reader step are kept apart: they agree on first reviews, split after a lapse (the reader asks again the same day), and a converter keeps due dates but drops stability and difficulty (`builder/test_fsrs_pdflite_shortcuts.py`).

Older entries are in the git history.
