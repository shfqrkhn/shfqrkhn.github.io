# Practice: quizzes and daily review on the Library

Status: built locally 2026-12-24, not published. Idea 2 (QuizQuokka) first slice. Built on the unpublished pack-format work.

## Job

Anyone can practise a Library quiz, keep a review log on this device if they ask, and open due course reviews from the Library.

## Why

Courses already schedule reviews. Pack quizzes only hid answers in a disclosure. One FSRS-5 engine can serve both without a second review store or a new page.

## Goals

- A quiz pack page keeps the closed answer disclosure and adds Check, a rating, and an optional Save progress tick.
- Saved events use the existing FSRS-5 log shape. Pack question slugs map to `1:` plus eight hex digits.
- The log key is `packquiz.<id>.reviewlog`. ProjectPopQuiz keeps `pmquiz.reviewlog`.
- Library Reviews due today opens a KD course at `#drill` and ProjectPopQuiz at `#review`.
- A saved pack log can appear in that same Reviews list and open the quiz.

## Non-goals

Typing practice, converting the 16 courses, a live published pack, a second scheduler, Braivo import, private accounts.

## Acceptance criteria

- **AC-1:** A guide pack page has no practice controls.
- **AC-2:** A quiz pack page still keeps each answer in a closed disclosure. Search still omits answers.
- **AC-3:** Check marks Right or Not yet. A review event is written only after Save progress is ticked and a rating is chosen.
- **AC-4:** Each saved event passes `OmnevumFSRS.validLogEvent`.
- **AC-5:** With no pack records, existing Library pages stay as they were except due links now include `#drill` or `#review`.
- **AC-6:** Tests cover the page, the log, and that self-test and deploy run this module.

## Calls made for this slice

1. Reuse ENGN-FSRS-5. Do not adopt ts-fsrs: it defaults to FSRS-7 and would be a second engine.
2. Typing stays later.
3. No live pack is published yet.
