# RecallRoom Flashcards (held)

Status: owner approved; fit check complete; **held branch only**. Open **one PR** after #49, #47, repo move, and **BlipBridge** (#2 in held queue). Apps stream.

## Fit check (Learning hub, `topic: learning`)

RecallRoom is user-authored decks, FSRS scheduling, and local backup. **ProjectPopQuiz Exams** shares FSRS and card review but ships a fixed PM question bank, not open deck editing (~35%). The fifteen **KD course readers** (BalanceBuddy through BlueprintBuddy, CashCrunch, ConfigCompass, DealDojo, DebtDial, GlobalGambit, LeadLantern, MoralMap, ProcessPilot, ScopeScribe, StatSafari, SupportScout, SystemSage, WattWatcher) teach scripted lessons; frame work may add a review queue later, but none offer standalone deck CRUD or portable deck backup (~20%). **RiffReady Music Practice** is score playback and technique tools, not Q&A cards (~5%). **StreamScholar YouTube Channels** is a channel list, not study content (~0%). No sibling reaches 70% overlap.

**Verdict: build as a new Learning app** (RecallRoom Flashcards), not a view inside ProjectPopQuiz or a course reader.

## Ship bar (when unblocked)

Single-file app, MIT, Tabler, demo with tour, theme, factory reset, axe clean, FSRS via shared engine pin when #49 engine lands.

## Harvested proposals (2026-12-03)

### Learning group

No new Learning harvest in this pass. RecallRoom verdict unchanged: **build** when the queue clears.

### Cross-hub harvests (coordinator record)

Recorded on both held plan branches; implementations follow verdicts below, not new PRs until #46, #53, and BlipBridge are in.

| Proposal | Group | Verdict |
| --- | --- | --- |
| Passphrase generator | AI and Tools | **Fold** into ToolTote (Secrets tab) |
| PDF reader | AI and Tools | **Fold** into ToolTote (Documents tab); share PDF.js pin with TrimTuck batch B |
| Cycle tracker | Health and Habits | **CradleChronicle Care Log** (`cursor/cradlechronicle-private-log-2643`) |
| Baby log | Health and Habits | **Same** as cycle (CradleChronicle views) |
| Paper trading | Money (StashSensei) | **Fold** into PennyPlanner StashSensei rebuild; simulated money only |