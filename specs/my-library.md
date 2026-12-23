# My Library: published notes, prompts, userscripts and bookmarklets

Approved by the owner 2026-12-23.

## Job

Anyone can find, read, copy and use published Markdown (including AI prompts), userscripts and
bookmarklets from the Library.

## Non-goals

No private or per-visitor storage, no uploads, no editing in the browser, no accounts, no running of
scripts by the site, no Markdown rendering (the text is shown as written).

## Approaches

1. **Records in the existing Library catalogue (picked).** `sources/library/<kind>/<id>/` holds
   `record.json` and one text file. The current directory search lists them. No second system.
2. A separate content folder and generator. Freer layout, but duplicates search and checks.
3. Links to external gists. Least code, but content cannot be checked and links rot.

## Acceptance criteria

- **AC-1:** Kinds `note` (prompts and notes), `userscript`, `bookmarklet` are listed in the Library as
  Note, Userscript and Bookmarklet, and are found by the existing search and filters.
- **AC-2:** Each item has its own address, `library/<type>/<id>/`, showing title, summary, source and
  licence, the full text, and a Copy button.
- **AC-3:** Each item has a plain-file address beside its page: `<id>.md`, `<id>.user.js` or `<id>.js`,
  byte for byte the source file.
- **AC-4:** A userscript page has an Install link to its `.user.js` file. A bookmarklet page has a link
  to drag to the bookmarks bar.
- **AC-5:** Item text is escaped: markup inside a note never becomes part of the page.
- **AC-6:** The build stops on: no reuse licence (allowed: MIT, Apache-2.0, BSD-2-Clause,
  BSD-3-Clause, CC0-1.0, CC-BY-4.0, CC-BY-SA-3.0), a missing or oversized file (over 100 KiB), a userscript without
  a metadata block naming it, or an empty bookmarklet.
- **AC-7:** Content is a small curated set, each file read in full before it is added, plus items the
  owner hands over, each checked for personal details first.

## Storage and offline

Nothing is stored. Items are not added to the offline cache.

## Accessibility

Keyboard reachable Copy and links, visible focus, 320 px reflow (long lines wrap).

## Note

Published items are public for good: the repository keeps its history.
