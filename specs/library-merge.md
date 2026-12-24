# Library merge: one shelf, and a place to carry on studying

Status: built 2026-12-24, not yet published. Approved and approach picked by the owner 2026-12-24.

## Job

Anyone can find, carry on with and review every course, guide and text item from one Library.

## Why

There are two shelves today (ScrollShed for the 16 courses, Library for search and text items). Each
course keeps its own progress, so no page shows where you left off or what is due for review.

## Goals

One shelf, one search over lesson text, and one view of saved progress, with no saved work lost.

## Non-goals

A pack format, new practice tools, new content, private or per-visitor storage, and merging the guide
pages into one page. The remaining old RepoRadar entries and the useful content of archived apps are
later changes.

## Anti-goals

The change has failed, even if it works, if any saved progress or old link breaks, if the Library
opens noticeably slower on a phone, or if the shelf changes a course's saved record.

## Constraints

- Course pages keep their addresses, ids, storage keys and links to a lesson (`#...`).
- Static site, no server, no AI, no accounts, no new third-party service.
- Current Content Security Policy rules and the full self-test stay as strict as they are.

## Approaches

1. **One Library, courses stay where they are (picked).** One shelf on top of unchanged course pages.
   Least risk to saved progress.
2. One study app that loads every course as data. One progress store and more features, but every saved
   record and link must be migrated, and the course engine rewritten.
3. Keep both shelves and only add "reviews due" to each. Smallest change, but leaves the duplication.

Ready-made replacements (H5P, Adapt, LiaScript, mdBook, Kolibri) were rejected in the 2026-12-22 plan.

## Acceptance criteria

- **AC-1:** The home page has one tile, **Library**, in place of the two shelves. Home search still
  finds it by the name ScrollShed, and a pinned ScrollShed tile stays pinned.
- **AC-2:** The Library shows, in order: the search box ("Ask the Library"), **Continue**, **Reviews
  due today**, then Courses, Guides, Prompts and notes, Scripts and bookmarklets, Recipes. The other
  types now in the search filter stay searchable.
- **AC-3:** `/courses/` and its `#shelf-...` links still open, and land on the Courses section.
- **AC-4:** **Continue** names the course studied most recently and its first unfinished lesson, and
  opens that lesson. With no saved progress it is not shown.
- **AC-5:** **Reviews due today** shows "N (from M courses)" and lists those courses. For any saved
  record, N per course equals the number the course itself shows. With nothing due it is not shown.
- **AC-6:** The Library only reads course records. A damaged or unreadable record is skipped, left
  untouched, and the other courses still show. A record saved under a course's earlier id counts.
- **AC-7:** Search matches lesson text as well as titles. A lesson result names its course and opens
  that lesson. A word with one wrong letter still finds it. No match shows "Not in the Library" (or "No title matches" when lesson text
  could not load).
- **AC-8:** Opening the Library fetches no course page and no lesson index. The lesson index loads on
  the first search, stays under 300 KB compressed, and a failed load says so and still searches titles.
- **AC-9:** Back from a course opened in the Library returns to the Library.
- **AC-10:** A test loads a saved record for every course and checks AC-4 to AC-6, and that the record
  is byte for byte unchanged afterwards. Every old course address and lesson link still opens.

## Storage and offline

No new keys and no migration. Reads `<course id>.progress` (and the earlier id's). A course record also
holds `at`, the time a chapter was last finished, so Continue follows normal reading; older records
without it still load. A date later than now is ignored when choosing Continue. The lesson index is built
from the course sources at build time and is saved for offline use with the Library.

## Accessibility

Keyboard reaches search, Continue, reviews and every shelf in reading order. Result counts are
announced. No sideways scrolling at 320 px.

## Group and budget

Learning group. The Library page grows only by the Continue, reviews and shelf markup and script.

## Demo dataset and feature tour

"See an example" shows invented progress for two courses, held in memory, so Continue and Reviews can
be seen. It never reads or writes real progress.

## Left to the builder

Page layout within AC-2, the index format, how the review rule is shared with the course engine
(one copy, not two), and the order of work.

## Changes made while building

1. ProjectPopQuiz has no lessons and saves a review log: it counts in Reviews, can be Continue (without
   a lesson name) and is found by title and description only.
2. A course with every lesson done is never the Continue course.
3. A "See an example" button replaces the demo mode: the invented record lives in memory, so real
   storage is never touched.
4. Recipe records stay search-only; the type sections list apps and text items.
5. The lesson index is saved for offline use with the Library (about 110 KB more on first install), and
   titles show while it loads.
6. Bare three-digit numbers are left out of the lesson index (the privacy gate reads digit runs).
7. The old /courses/ address is a small page that moves on to the Library.
