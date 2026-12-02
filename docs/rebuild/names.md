# Approved page names (rebuild map)

Last updated: 2026-12-02. Source for each app rebuild PR until the hub and live app match atomically.

## Rules

- Apply title, slug, id, source stem, in-app chrome, storage keys, and registry **aliases** together in one rebuild PR per page.
- No roster-only hub change: that would show new names while HTML still shows old ones.
- URL or storage changes need **aliases** plus `storage-map.json` migration; see `builder/rename.py`.
- PR #20 is superseded; this file is the name ledger. bc-f6358e37 owns legacy app renames in place.

## Unchanged on main (keep until rebuild)

- ProjectPopQuiz Exams
- FlexxFiles Workout Log
- TickleTodo Tasks
- StepSleuth Step Counter
- DebtDial Capital Structure
- TrimTuck Tools

## Renames (main → approved)

| Main id | Main title | New id | New title | Aliases (kind/slug) |
| --- | --- | --- | --- | --- |
| commonground | MeetingMediator Sessions | agendaanchor-sessions | AgendaAnchor Sessions | apps/commonground, apps/huddlehub, apps/meetingmediator, apps/meetingmediator-sessions |
| watt-watcher | WattWatcher Energy Audit | ampauditor-energy-audit | AmpAuditor Energy Audit | courses/wattwatcher-energy |
| deal-dojo | DealDojo Negotiation Guide | bargainbout-negotiation-guide | BargainBout Negotiation Guide | courses/dealdojo-negotiation |
| process-pilot | ProcessPilot Operations Reader | batchbrigade-operations-reader | BatchBrigade Operations Reader | courses/processpilot-operations |
| rog-game-finder | HandheldHunter PC Games | batterybingo-pc-games | BatteryBingo PC Games | references/roggamefinder, references/handheldhunter, references/handheldhunter-pc-games |
| config-compass | ConfigCompass Change Control | changechisel-change-control | ChangeChisel Change Control | courses/configcompass-change |
| ts-dash | TrendTracker Charts | chartchomp-charts | ChartChomp Charts | tools/tsdash, tools/trendtinker, tools/trendtracker, tools/trendtracker-charts |
| blueprint-buddy | BlueprintBuddy Systems Design | diagramduel-systems-design | DiagramDuel Systems Design | courses/auctionacademy-game, games/auctionacademy-game, courses/blueprintbuddy-systems |
| codex-ludus | MeepleMentor Board Game Guides | dicedigest-board-game-guides | DiceDigest Board Game Guides | games/codexludus, games/meeplementor, games/meeplementor-board-game-rules, games/meeplementor-board-game-guides |
| fifa-wc-sim | WorldCupWizard Predictions | fixturefortune-predictions | FixtureFortune Predictions | games/fifawcsim, games/goalguru, games/worldcupwizard, games/worldcupwizard-predictions |
| lead-lantern | LeadLantern Leadership Reader | influenceinn-leadership-reader | InfluenceInn Leadership Reader | courses/leadlantern-leadership |
| hades-eris-protocol | WalkthroughWizard Game Guides | levellore-game-guides | LevelLore Game Guides | guides/hadeserisprotocol, guides/tartarustactics, guides/boonbuilder, guides/boonbuilder-hades-ii-guide, guides/boonbuilder-hades-guide, guides/walkthroughwizard-game-guides |
| humhaven-radio | HumHaven Radio | mellowmuffle-radio | MellowMuffle Radio | apps/humhaven-radio |
| support-scout | SupportScout Equipment Decisions | mendmentor-equipment-decisions | MendMentor Equipment Decisions | courses/supportscout-equipment |
| ledgersuite | DecisionDesk Briefs | mullmatrix-briefs | MullMatrix Briefs | apps/ledgersuite, apps/ponderpad, apps/decisiondesk, apps/decisiondesk-briefs |
| noodle-nudge | NoodleNudge Journal | musingmug-journal | MusingMug Journal | apps/noodlenudge, apps/noodlenudge-journal |
| stat-safari | StatSafari Data Reader | outlieroutpost-data-reader | OutlierOutpost Data Reader | courses/statsafari-data |
| system-sage | SystemSage Information Systems | packetpicnic-information-systems | PacketPicnic Information Systems | courses/systemsage-info-systems |
| global-gambit | GlobalGambit Strategy Reader | pivotpassport-strategy-reader | PivotPassport Strategy Reader | courses/globalgambit-strategy |
| youtube-subscriptions | StreamScholar YouTube Channels | playlistprof-youtube-channels | PlaylistProf YouTube Channels | references/youtubesubscriptions, references/bingebrain, references/streamscholar, references/streamscholar-youtube-channels |
| cash-crunch | CashCrunch Accounting Calculators | ratiorodeo-accounting-calculators | RatioRodeo Accounting Calculators | courses/cashcrunch-accounting |
| canadian-eco-garden | SproutScheduler Planting Calendar | rootroutine-planting-calendar | RootRoutine Planting Calendar | guides/canadianecogarden, guides/sproutscheduler, guides/sproutscheduler-planting-calendar |
| moral-map | MoralMap Ethics Guide | scruplescope-ethics-guide | ScrupleScale Ethics Guide | courses/moralmap-ethics |
| repo-radar | RepoRadar GitHub Catalogue | sourcesifter-github-catalogue | SourceSifter GitHub Catalogue | references/reporadar-github |
| scope-scribe | ScopeScribe Requirements Guide | specspinner-requirements-guide | SpecSpinner Requirements Guide | courses/scopescribe-requirements |
| apex-egg-salad | RecipeRolodex Recipes | spoonspool-recipes | SpoonSpool Recipes | recipes/apexeggsalad, recipes/eggspresseats, recipes/eggspress-egg-salad, recipes/reciperolodex-recipes |
| frugal-ferret | PennyPlanner Budget | stashsensei-budget | StashSensei Budget | apps/frugalferret, apps/pennypounce, apps/pennyplanner, apps/nesteggninja-retirement, apps/nfire, apps/nesteggninja, apps/pennyplanner-budget |
| build-boss | BuildBoss PC Workstation Guide | towertinkerer-pc-workstation-guide | TowerTinkerer PC Workstation Guide | guides/buildboss-workstation |
| balance-buddy | BalanceBuddy Accounting Reader | trialtrek-accounting-reader | TrialTrek Accounting Reader | courses/balancebuddy-accounting |
| gear-guardian | GearGuardian Care Guides | widgetwhisperer-care-guides | WidgetWhisperer Care Guides | guides/setupsherpa-devices, guides/allyace-handheld, references/drumdeck-kit, guides/gearguardian-care |
| modeltab | PromptPlayground AI Chat | yapyard-ai-chat | YapYard AI Chat | tools/modeltab, tools/promptplayground, apps/promptpantry-library, tools/transcripttidy-ai-exports, tools/aistudiocleaner, tools/chatterchomp, tools/transcripttidy, tools/promptplayground-ai-chat |

## New apps (survey order #39)

Only apps with **no row** in **Renames** above are new hub pages.

1. **SlySolve Puzzle Parlour** (Home and Gear, `topic: home`; planned PuzzleParlour folded into #53)
2. **IntelInsight Workbench** (new; no main id maps here)

**Not new apps (use one rebuild PR each from the table):**

- **SourceSifter GitHub Catalogue** = rename of `repo-radar` / RepoRadar (`sourcesifter-github-catalogue`). Owner: bc-7b014dc4; pure rename after #10 and #54, with aliases and storage migration; content (e.g. Reddit refresh) is separate.
- **PlaylistProf YouTube Channels** = rename of `youtube-subscriptions` / StreamScholar (`playlistprof-youtube-channels`). Rebuild PR: full bar, aliases, storage migration, user-started network with terms warning.

Each new or rebuild app ships look, #49 frame when landed, and `sources/engine/demo-mode.js` where applicable.