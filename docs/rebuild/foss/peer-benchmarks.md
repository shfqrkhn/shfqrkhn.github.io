# Peer benchmarks for rebuild specs

Recorded: 2026-12-02. **Cite this file** from `specs/<slug>.md` as the best-in-class peer list (S-01). Peers are category leaders, not vendored dependencies. Each app keeps a **distinct** UI; peers inform features, UX, a11y and export bars only.

**UX north star** one-liners live in [`ux-emulate-index.md`](ux-emulate-index.md).

## Hub and method

| id | FOSS peers | Commercial peers |
| --- | --- | --- |
| hub-shell | GOV.UK Design System docs, Habitica shell (reference) | Apple Home Screen, iOS Settings |
| kd-engine | mdBook, HonKit | Medium, Kindle app reader |
| prompt-clipboard | espanso, TextBlaze patterns (reference) | Raycast snippets |
| factory-reset | n/a pattern | iOS erase flow, Android reset |

## Health and Habits

| id | FOSS peers | Commercial peers |
| --- | --- | --- |
| noodle-nudge | Standard Notes, Logseq graph (ref), Joplin | Day One, Reflect, Moodnotes |
| humhaven-radio | Moodist (sounds), Radio Browser clients | Endel, Spotify offline |
| done-depot | Tasks.org, Orgzly patterns | Things, Todoist, GoodNotes checklists |
| strength-tracker | wger (ref), FitNotes (Android ref) | Hevy, Strong |
| stepsleuth-steps | Gadgetbridge steps (ref) | Apple Health, Fitbit |
| apex-egg-salad / spoonspool | Tandoor (ref), Mealie (ref) | Paprika, Cookmate |

## TickleTodo Tasks (`done-depot`)

Things bar from PR #39 survey (`batch-health-habits.md`, `ux-emulate-index.md`).

| Bar | Peer signal | Rebuild target |
| --- | --- | --- |
| Checklist density | Things list rhythm | One-line quick add, compact task rows, drawer rail for contexts |
| Checkbox feel | GoodNotes checklists | Large tap targets, clear complete state, undo bar for mistakes |
| Today clarity | Things Today | Day numeral, Today filter, due and overdue counts without extra screens |
| Focus | Things plus Pomodoro habits | Per-task focus timer with pause and extend in the tools rail |
| Data trust | Todoist export habits | JSON and CSV export, safety copy before import or clear, formula guard on CSV |

**Commercial UX emulate:** Things checklist density plus GoodNotes checkbox feel. **FOSS bar:** Tasks.org and Orgzly patterns for offline lists; keep hand-rolled CSV (OWASP formula guard).

## Home and Gear

| id | FOSS peers | Commercial peers |
| --- | --- | --- |
| frugal-ferret | Actual Budget, Firefly III (ref) | YNAB, Monarch |
| gear-guardian | iFixit open guides (ref) | Apple Support, manufacturer manuals |
| canadian-eco-garden | OpenAg, Growstuff calendar (ref) | Farmer Almanac app, Gardenize |
| codex-ludus | BGG wiki patterns, BG Stats | Board Game Arena rules |
| fifa-wc-sim | openfootball data tools | FiveThirtyEight Soccer |
| rog-game-finder | ProtonDB, PlayOnLinux lists (ref) | Steam Deck compat |
| build-boss | PCPartPicker open data (ref) | Logical Increments |
| ledgersuite | Bear export patterns (ref) | Notion briefs |
| commonground | Focalboard (ref) | Linear, Jira |
| trimtuck-tools | Squoosh, GIMP single-file patterns | Photopea, Preview |
| slysolve (planned) | Puzzles from Simon Tatham ports, Lichess puzzles (ref) | NYT Games, Baba Is You |

## AI and Tools

| id | FOSS peers | Commercial peers |
| --- | --- | --- |
| ts-dash / chartchomp | Grafana, Observable Plot, uPlot demos | Tableau Public, Desmos |
| modeltab | Open WebUI (ref), LibreChat (ref) | ChatGPT, Claude |
| repo-radar / sourcesifter | awesome lists, libraries.io | Snyk Advisor |
| intelinsight (planned) | CyberChef patterns (ref), OSINT Framework | Maltego, Hunchly |
| trimtuck B to E | Stirling-PDF (ref), Stirling tools | Smallpdf, Adobe Scan |

## Learning

| id | FOSS peers | Commercial peers |
| --- | --- | --- |
| pmquiz | Anki, FSRS ecosystem | PM Exam Simulator |
| youtube-subscriptions / playlistprof | FreeTube (ref), NewPipe (ref) | YouTube, Notability |
| riffready-music-practice | TuxGuitar, alphaTab demos | Songsterr, Ultimate Guitar |
| hades-eris-protocol / levellore | Fandom wikis (ref) | IGN Pro Guides |
| balance-buddy | MIT OpenCourseWare layouts (ref) | AccountingCoach |
| blueprint-buddy | systemsinterviewhandbook patterns (ref) | SystemsExpert |
| cash-crunch | GnuCash calcs (ref) | CFI calculators |
| config-compass | ITIL PDFs (ref) | ServiceNow change form |
| deal-dojo | Harvard PON PDFs (ref) | Negotiation Genie |
| debt-dial | Damodaran models (ref) | Wall Street Prep |
| global-gambit | Stratfor open samples (ref) | Economist briefings |
| lead-lantern | Manager Tools podcasts (ref) | BetterUp guides |
| moral-map | Ethics Unwrapped (ref) | BBC Ethics |
| process-pilot | Camunda docs (ref) | Lucid operations |
| scope-scribe | BABOK guide (ref) | Jama requirements |
| stat-safari | Khan Academy data (ref) | Coursera data literacy |
| support-scout | Gartner public summaries (ref) | Forrester decision guides |
| system-sage | Open.Michigan (ref) | OReilly IS courses |
| watt-watcher | Home Energy Saver (ref) | Energy Star Home |
| auctionacademy (embed) | LAN quiz OSS patterns (ref) | Jackbox |

## Spec citation line

Example in a spec acceptance block:

`Peers: docs/rebuild/foss/peer-benchmarks.md#tickletodo-tasks-done-depot`