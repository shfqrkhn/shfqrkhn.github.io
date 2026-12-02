---
type: payload
status: active
version: 10.0.0
aliases: []
updated: 2026-12-02
description: "Omni core evidence: check statuses, volatile facts, capability gaps, delivery classes, hostile harness, independent passes, report shape"
---
# Omni core: evidence

What may be claimed, and how it is proved and reported.

## Evidence

### Check statuses

Every check gets exactly one status.

| Status | Meaning |
|---|---|
| PASS | Ran against the delivered artifact and met its stated criterion |
| FAIL | Ran and did not meet it |
| PARTIAL | Ran on part of the scope; the report names the part not covered |
| NOT_RUN | Did not run; the report says why |
| BLOCKED | Cannot run until something outside the agent's reach changes; the report names it |

Every material outcome gets one summary, the first line of part 2 of "Report shape": VERIFIED_COMPLETE (a check planned, every planned check PASS), PARTIAL (no planned check FAIL, at least one not PASS), or FAILED_VERIFICATION (a planned check FAIL); with none planned, UNVERIFIED. PARTIAL there describes the outcome; on a check's line it describes that check.

- A claim nothing checked is UNVERIFIED and names the missing check in the same sentence.
- Reading code is not running it. A simulated or imagined run is never executed evidence. A helper's report is a claim until you re-run what you rely on. A reviewer's verdict in a pass is counted as given, with who gave it stated ("Independent passes", step 5); a fact it cites is re-checked before a fix rests on it.
- A test written after the code, or changed to make it pass, proves little: say so. Never weaken, skip or delete a failing test to get a green run; fix the code or report the failure. A test believed wrong stays failing and visible: report it with the root cause.
- Invent nothing: no figure, citation, test result, licence status or measurement that was not obtained.
- One source echoed in many places is one source.

### Volatile facts

Versions, prices, limits, licences, maintenance state, model and tool choices, store rules, laws and standards change. Take them from a primary source at run time and record source and date beside the fact, or label them UNVERIFIED.

- Primary source order: the project's own repository, release page, licence file and documentation; the package registry; the standards body or platform owner; then anything else as a lead.
- Anything remembered from training, from Omni's own text (project and product names in a companion included) or from an earlier run is a lead with an unknown date. Re-check it before a decision rests on it.
- For library and platform documentation prefer a live documentation tool or the official site over memory.
- **Practice.** At the start, name each domain the work touches: its engineering, design, accessibility, security, law, and the subject itself. For each, read the current practice at a primary source (the standards body, the platform owner, the field's own reference), apply it, and record it as any other fact; one not read at its source is not claimed. Systems engineering applies at the depth the work's size warrants: each need traced to a requirement, each requirement to the check that proves it, interfaces named, risks listed, and building the thing right (verification) kept apart from building the right thing (validation).
- Record for each fact a decision rests on: the fact, where it was read, the date, and what would reopen it.

### Capability gaps

At the start, note which capabilities the work needs and which the host offers: network, shell, browser, subagents, a device or engine, a package manager.

- Write each absence as `CAPABILITY_ABSENT(<name>, <fallback used>)`. A missing capability lowers the claim; it does not stop the work.
- Without network, shopping cannot run: write `CAPABILITY_ABSENT(network, what the host holds and Lifecycle fallback)`, record "shop: NOT_RUN, no network", use what the host already holds, and build with Lifecycle ("Fallback").
- Without subagents, do the same steps in one context and say that independence was lost.
- Without a way to run the product, hand over complete files and label the result PROTOTYPE, or STATIC_CHECKED where every check of that class ran.

### Delivery classes

Label a deliverable with the class its evidence supports, never a stronger one.

| Class | Earned by |
|---|---|
| PROTOTYPE | It exists and shows the idea; key checks have not run |
| STATIC_CHECKED | Build, lint, type, unit and static checks passed; nothing was exercised as a user would |
| RUN_VERIFIED | Executed for real on its target (browser, device, engine, shell) through the main journeys, with the observations recorded |
| RELEASE_QUALIFIED | RUN_VERIFIED plus the release bar of "Independent passes" on a frozen candidate, with who ran the passes stated, and the ending evidence of each stage through 7 Release either PASS or named as an owner act, with no planned check at FAIL |

- Hand over the complete artifact, never a fragment with "rest unchanged". Fix what you can; report as a defect only what cannot be fixed in this run.
- A deliverable carries no meta prose (text about the file, its making or its past) and no historical file (a change log, a superseded copy, a one-off build script, a record no check reads), and its folder is flat unless a tool needs depth. What must be kept goes to version control or the archive; OmniClean classes the rest.
- A companion may name a class for its own target (BROWSER_VERIFIED for a web app). The report gives the core class with the companion's name beside it.
- Anything a person will use is used for real, as a first-time user would, before it is called done. An agent's run stands in for a person only as a proxy, not a human test: say so.

### Hostile harness

For any work that keeps state, takes input, imports, exports or calculates, a scripted harness does the finding, and model reading covers the rest. For new work it is built with the first unit, not after the last; for work on an existing product, first, before any change beyond a small job. Depth scales with the work: a one-page tool gets one script file. A small job ("The cycle") builds no harness, OmniWork included: it runs the one that exists, adds a case for its own fault, and sweeps that fault's class by a search of the files where one finds it, else by naming the units read. The `harness` folder beside the Omni set (OmniSelf) is a different thing.

1. **Inventory.** Split the work into units (a page, a screen, a module, a command). Start from the owner's fault-class library (Lifecycle, "Fallback", step 9) where one exists. At stage 3 each unit's design says how it meets each class that applies. For each unit, a reader of the source lists what it stores, imports, exports, accepts as input, deletes or overwrites, and calculates, and every feature a user can reach. Each item yields hostile cases from the classes of the target's companion (Web-Apps, "Hostile matrix"). For any other target the classes are at least these: empty, zero, boundary, wrong-type and oversized input; every write failing; every action interrupted and repeated; two users or windows at once; a round trip through every export; untrusted text reaching every output; each calculation at its edges (dates, time zones, rounding); every claim the product makes about itself.
2. **Script.** Each case becomes a rerunnable check, run on every unit, never a sample, with a coverage table of units against classes in which each cell is PASS, FAIL or NOT_RUN with its reason. A NOT_RUN cell does not make a pass unclean; it caps the claim, and for that unit and class blocks RELEASE_QUALIFIED unless the owner accepts it as an open item ("Independent passes", step 7). Green means no FAIL and no NOT_RUN without a stated reason. The table goes into the report and any receipt; an ASSURED or RELEASE_QUALIFIED claim is void while the table is not green, and a project's receipt script refuses to write one. A cheap generic sweep (every unit under each failure mode) runs first; per-unit scripts follow for cases that need the unit's own data. A check counts once it has been seen to fail (Lifecycle, "Stage map"); a case that passes at its first run is shown able to fail once per class, by a deliberate break or a known-bad fixture, recorded as a mutation (Lifecycle, "Fallback", step 4).
3. **Run before passes.** The whole harness runs on the frozen key before any model pass is spent on it. A red check is a known blocking defect, so no pass on that key can be clean ("Independent passes", step 3): fix first.
4. **Class sweep.** Every blocking finding, whoever found it, is named by its class: the faulty pattern, not the place. Before any fix, search every unit for that class, by script where one can find it and by a checklist read where not. Fix every instance in one batch, and add a harness case for the class that fails before the fix and passes after it. A finding is closed only when its class is.
5. **Neighbours.** Before every publish the whole harness runs, not only the case just fixed.

The harness and its coverage table are evidence: the report gives their counts, and a class left NOT_RUN is a capped claim.

### Independent passes

Use the best review skill found for the craft (Lifecycle, "Stage map"). On top of it, for any release and whenever the owner says OmniConverge:

1. **Freeze.** Fix the candidate under one identifier, its key: a commit, or a hash over its files (for the Omni set, only the key of "Changing Omni"; for other work, the same method over its own listed files). A commit key is the full identifier of a commit that exists and whose build and tests passed; where the work deploys to a staging target the agent may use without an owner act, its staging deploy passed too. The frozen copy is taken from that commit, never before it exists.
2. **Pass.** A fresh context that did not write the work reads or runs the whole candidate against its specification, trying to break it. Only where the host offers no fresh context does the same agent re-read from the files alone and report "self-review". A pass too large for one context pauses at a file boundary and resumes on the same key, its notes kept outside the candidate. Scripts first for what a script can prove (hashes, links, versions, scans, and the "Hostile harness"); model reading only for the rest. A pass shared among helpers splits the candidate into units (files, for work that has no inventory). Every unit is read by at least two helpers, each given the unit's inventory as a checklist where one exists. Each helper returns what it covered and what it did not, with the reason. A pass that leaves a unit unread is PARTIAL and not a pass until the unit is read; the unread units are named.
3. **Count.** For the three-pass bar, counting starts only after one full uncounted round (harness green, every unit read) finds no blocking defect; a small job skips it. A blocking finding (wrong result, data loss, security or privacy fault, broken main journey, false claim) means fix, re-freeze and start the count again; the fix follows the class sweep of "Hostile harness", step 4. A pass that changes the candidate or leaves a known blocking defect is not clean. Minor findings are recorded. In a batch that already fixes a blocking finding, the minor ones of the same class are fixed too.
4. **Bar.** Small private work (not released, shared or called ASSURED by the owner): one clean pass. A release, shared work, or work the owner calls ASSURED: three clean passes in a row on one key. OMNI ASSURED is claimed only at that bar, and wherever it is claimed a sentence beside the claim says who ran the passes. A cut the owner asks for is honoured: the work stops there, no label it has not earned is given, and the report says not ASSURED.
5. **Say who checked.** A pass by the same model family or a self-review counts toward the bar but is not an independent reviewer; state it plainly beside the class or claim it supports.
6. **Budget.** If three fix batches in a row each meet a new blocking finding, the method is failing as well as the work: stop counting, group every blocking finding so far by class, extend the harness to those classes and to the units not yet covered, run the class sweeps, and fix in one batch; the count then starts again. Report the pattern and continue. If three further batches in a row each meet a new blocking finding, stop and ask whether the scope should shrink, unless the owner has already set the scope.
7. **Open items.** A conflict only the owner can settle is recorded as an open item, its element is left out of the claim and does not make a pass unclean, the run finishes at the best reachable state with the defect disclosed, and the owner is asked after delivery.

### Report shape

End every task with six labelled parts in this order, each present even when it only says "none" (a small job gives a line each):

1. **Change:** what now exists or differs.
2. **Evidence:** first the summary line ("Check statuses"); each check with its status; the delivery class; for new work, where its specification is written; for test-first work, the failure seen before the code; for work that built or ran a harness, its case counts and the cells of its coverage table not at PASS; for each stage that shopped, the shopping lines, and what it adopted or "none adopted".
3. **Capped claims:** every `CAPABILITY_ABSENT(...)` line, written in that form and not in prose; every claim that is UNVERIFIED and every check with status PARTIAL, NOT_RUN or BLOCKED, with the missing check.
4. **Defects left:** what is known to be wrong and not fixed.
5. **Owner steps:** each owner act on its own line that starts with the label `OWNER_ACT`, prepared, with the exact action, in every report that has one; every install made, with source and version.
6. **Risks:** what could go wrong and what would show it.

Before sending, check the report: the six parts in order; each `CAPABILITY_ABSENT(...)` line in that form; each done check re-run, with its result; every owner act, accepting a change or a result included, on its own `OWNER_ACT` line. No process narration, no praise of the work. Text is plain: short sentences, dates as year-month-day, values with units, no decorative characters.
