# Pack format: one data shape for Library guides and quizzes

Status: built locally 2026-12-24, not published. Idea 1 (PackPelican) first slice. Built on the unpublished Library merge.

## Job

Anyone can open a Library guide or quiz whose content is data only, with a named source and licence, and search can find the readable words without the answers.

## Why

Courses, Library notes, recipes and later archived-app guides each keep content in a different shape. One format lets later work add content without a new page engine. Braivo Learning Format draft 0.1 (braivo.org/spec, read 2026-12-24) was compared first.

## Braivo comparison

Braivo is a portable learning package: `manifest.json`, `content.json` with materials and activities, optional `assets/`, or a `.braivo` ZIP. Draft 0.1 says it is unpublished and may change incompatibly. Its useful rules match this site: data only, never execute package contents, stable ids, answers are not secret, untrusted text must not become markup.

Braivo is not adopted as the on-disk format. It has no Library fields this site already requires (licence, attribution, reviewed date, freshness), it does not cover recipes, userscripts or bookmarklets, and converting the 16 course pages now would risk saved progress. The first slice borrows Braivo's data-only rule, stable ids, choice and open question shapes, and the ban on executing pack text. A later change can export a pack to Braivo if the draft stabilises.

## Goals

- One Library record plus one JSON pack file for a guide or a quiz.
- The build refuses a pack that holds code, a bad path, a missing licence, or a broken question.
- Each pack has its own Library address, escaped text, source and licence.
- Search finds guide section text and quiz prompts, never answers or explanations.

## Non-goals

Converting the 16 courses, moving archived-app content, a practice scheduler, hunts, stories, life-event packs, Braivo import or export, private storage, Markdown rendering, running any pack text.

## Anti-goals

The change has failed, even if it works, if a pack can run script, if a quiz answer appears in a search file, if an existing Library item or course address changes, or if the Library writes progress for a pack.

## Constraints

- Existing Library records, course addresses, ids, storage keys and lesson links stay as they are.
- Static site, no server, no AI, no accounts, no new third-party service.
- Content Security Policy stays as strict: pack text is escaped; a pack page has no inline handler.
- Packs hold data only. Userscripts and bookmarklets stay their own kinds; they are shown as text and never run by the site.
- Allowed licences stay the current Library list: MIT, Apache-2.0, BSD-2-Clause, BSD-3-Clause, CC0-1.0, CC-BY-4.0, CC-BY-SA-3.0.

## Approaches

1. **Extend the existing Library record (picked).** `sources/library/<kind>/<id>/record.json` plus `<id>.json`. Search, rights checks and item addresses already work this way.
2. Adopt Braivo packages as stored. Portable, but draft 0.1 can break, and it would sit beside the current records.
3. Keep converting each new guide into its own HTML app. No format, more pages to maintain.

## Acceptance criteria

- **AC-1:** A pack record has `renderer` `pack` and `kind` `guide` or `quiz`. Its payload file is `<id>.json` beside the record. Existing kinds keep their current rules.
- **AC-2:** A guide pack is `{schemaVersion: 1, sections: [{id, title, text}], sources?: [{title, href}]}`. A quiz pack is `{schemaVersion: 1, questions: [...]}`. Each question is `choice` (at least two options, `answer` an option id) or `open` (a model `answer` string). Ids match `^[a-z0-9]+(-[a-z0-9]+)*$` and are unique in the pack.
- **AC-3:** The build stops when the pack file is missing, over 200 KiB, not an object, holds an unknown key, names a path outside its folder, or contains a question whose answer is not one of its options.
- **AC-4:** Each pack has `library/guides/<id>/` or `library/quizzes/<id>/`. The page shows title, summary, source, licence, and the pack text escaped. A quiz question keeps its answer inside a closed disclosure until the reader opens it.
- **AC-5:** The Library Guides shelf lists guide packs and quiz packs with the existing guides. Search type Quiz finds quiz packs. Opening the Library fetches no pack file.
- **AC-6:** Search word files include guide section titles and text, and quiz prompts and option labels. They do not include quiz answers or explanations.
- **AC-7:** With no pack records present, the built Library, search files and existing item pages are unchanged.
- **AC-8:** A test writes a fixture guide and a fixture quiz, builds their pages, checks AC-3 to AC-6, and checks that markup in pack text stays text.

## Table packs

Added 2026-12-25 for the handheld game list. A record of kind `table` is listed at `library/tables/<id>/`. Its payload file is `<id>.json.gz`, at most 1 MiB gzipped (16 MiB unpacked):

`{schemaVersion: 1, columns: [{id, title, type, filter, list?, key?, group?, order?, sum?}], rows: [[...]], details?: {}, sources?: [{title, href}]}`

- `type` is `text`, `number`, `date` (`YYYY-MM-DD`) or `link` (`https://` only). A cell is empty (`null`), one value, or a list of values. A row has one cell per column.
- `list` columns form the grid; the rest show when a row is opened. The filter box searches the `filter` columns. `order` sorts a text column by rank instead of spelling. Columns that share a `group` hold matching lists and are shown together.
- One number column may set `sum`; the table then also needs a number column `qty`. Both become inputs, and the page totals quantity × price over all rows. These optional columns shape the totals: `max` (largest quantity), `cap` (largest quantity in the starter total, which appears only if a row has one), `included` (quantity that costs nothing), and `needs` with `needsQty` (the row counts only when the row named in `needs` has at least that quantity). Edits are not stored.
- A part of `details` keyed by the values of the `key` column is shown with its row. Any other part is shown once, under About this table.
- The page fetches its file when opened and needs `connect-src 'self'`; other pack pages do not. Search reads the column names, row names and source titles. Nothing is stored.

## Storage and offline

No new storage keys. Pack pages are not added to the offline cache in this slice, matching Library text items.

## Accessibility

Keyboard reaches every disclosure and link. Pack text wraps at 320 px. Answers stay hidden until the disclosure is opened.

## Group and budget

Learning group. Each pack page is one small HTML file plus the pack JSON.

## Demo dataset and feature tour

None. Tests use fixture packs that are not published.

## Left to the builder

Page layout within AC-4, and whether guide `sources` are shown as a list of links.

## Calls made for this slice

1. First kinds are guide and quiz only. Hunts and stories wait.
2. No live pack is published yet. The next content change can add one.
3. Quiz answers use `<details>`. Practice on a quiz page is specified in `specs/practice.md`.
4. Course conversion stays later, after this format is live.
