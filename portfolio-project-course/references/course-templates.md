# Course phase: templates, writer brief, publishing

## Workspace layout
```
<workspace>/
  research/            RESEARCH.md + notes/ (private; may mention employer internals)
  course/
    OUTLINE.md         parts, lesson table per part, reading keys, lesson template
    WRITER_BRIEF.md    rules every writer follows
    <provider>-map.json / .md   lesson-level maps of the real courses
    part0/ part1/ ...  one markdown file per lesson: <ID>-<slug>.md
    site/              course.json (built), index.html (from assets/course-page.html)
  <public-repo>/       the user's code; never contains research/ or course/
```

## OUTLINE.md lesson tables
One table per part, header `| ID | Title | Hours | Readings |`. IDs are `<part>.<n>`. The build
script reads these rows, so keep them on one line each. Optional lessons say "Optional" in the title.
Readings use short keys defined at the top (for example `UA TF video-inference` = Ultralytics Academy,
Train your first YOLO, lesson slug video-inference; `OCV 6` = OpenCV Bootcamp unit 6).

## Lesson template
```
# <ID> <Title>
Project: <project> · Milestone: <M from RESEARCH.md> · Time: <hours> · Builds on: <lesson ids>

## Why this lesson
2 to 4 sentences: what it adds and why a hiring manager would care.

## Read first
Exact lesson links, one line each on what to take for THIS build and what to skip.

## What you will build
Files, functions, commands, inputs and outputs, data shapes. Specs, not solutions.

## Steps
Numbered, plain-English build order and the decisions to make. Every command the user runs
sits on its own line in a ```bash block with a `# what it does` comment; no command hides inside prose.

## Hints
At most 3 lines each; API names and shapes only, verified against current docs. Never a solution.

## Checkpoint
Commands to run, the exact observable result, an acceptance checklist.

## Common traps
3 to 6 bullets.

## Explain it in an interview
2 or 3 questions and what a good answer covers.

## Commit
Suggested commit message and the line to add to NOTES.md.

## Stretch (optional)
```

## WRITER_BRIEF.md essentials
- Who the learner is (experience level, hardware, hours per week) and that they write all the code.
- Files to read in full: OUTLINE, RESEARCH sections for their part, notes, the course maps.
- Fetch and read every cited lesson page before citing it; never cite a lesson you did not read.
- A list of verified versions and known API changes (renamed classes, removed functions); verify any
  API in a hint against docs or source, else write "(check the docs: <link>)".
- No solution code; hints at most 3 lines; checkpoints runnable; no invented metrics.
- Privacy: no employer, client or company names; follow the "never publish" list.
- Style: plain words, short sentences, no em dashes, 700 to 1,400 words per lesson.
- No accounts, no large downloads, no git. Write only assigned files. Return files written and
  anything unverified.
- The core writer owns shared interfaces and messages the other writers; others align to it.

## Alignment
After the core part lands, send every other writer the contract (package, CLI, config files, database
path and schema owner, how apps plug in and add tables, time handling). When two writers disagree,
decide and tell both. Keep features right-sized for a portfolio; prefer the simpler format.

## Checks before publishing
`python3 scripts/check_course.py <course-dir> --map <provider>-map.json --banned "Name1,Name2"`
reports broken course links, missing template sections, banned names, em dashes, code blocks over 25
lines and citation coverage per course. Grep for commands used in one part but never defined.

## Publishing the page
1. `uv run --with markdown --with pymdown-extensions python scripts/build_course.py <course-dir> --title "..." --subtitle "..."`
   (pymdown-extensions is required: without superfences, code blocks inside numbered steps render as inline text.
   After each build, check that the number of `<pre>` blocks equals the number of fenced blocks in the lessons.)
   writes `site/course.json` (parts, lines, lessons with rendered HTML). Copy
   `assets/course-page.html` to `site/index.html` once.
2. Artifact tools: call `guide` (intent other, topic pages) once per session; publish with
   `publish_files` (`index.html`, `course.json`), then `declare_capabilities` with
   `{"db": {"rules": [{"path": "progress", "read": "view", "write": "owner"}]}, "user": {}}`.
   Republish only `course.json` after lesson edits.
3. Progress lives in db docs `progress/l-<part>-<n>` as `{status, at}`; read it later with `db_list`.
4. Test with `python3 -m http.server` in `site/`: browser automation cannot click or scroll inside the
   sandboxed artifact frame, so a local copy is where interaction is checked.
5. If a publish is refused because the page is shared with an outside guest, stop and ask the user
   (it is often their own second account); do not work around it.
6. Save a memory pointer: URL, slug, rebuild command, where progress lives.

## Browser gotchas
- Several Chrome profiles may be connected with generic names; use `switch_browser` so the user
  clicks Connect in the right one.
- Cloudflare blocks curl on some course sites; read those pages in the browser instead.
- Open edX courses: the outline page lists units with stable `jump_to` links; unit HTML is at
  `/xblock/<usage id>` and often links a public Colab notebook you can download and summarise.

## Revising lessons in place (rewrite passes)
Lessons written by subagents were never run, so expect a rewrite pass once the user starts building.
Run it a part or two ahead of the user, so they keep working while later parts are reworked.
1. Write one shared rewrite brief (`course/REWRITE_BRIEF.md`): the reason, the formatting rules (every
   command on its own line in a bash block with a `# what it does / what to expect` comment; Python stays
   a spec), a "source of truth" list of spec changes from parts already rewritten, how to verify (the
   user's own interpreter read-only, throwaway `uv run --no-project --with pkg==ver` envs in a scratch
   folder, generated test media), hard limits (never write in the user's repo, no git, no secrets, no
   paid API calls; git only in a throwaway repo inside the scratch folder, so git steps can be tested), and
   the report format (changes other parts must follow, listed separately). Writers will disagree across
   lessons; they report, you decide, and you send each decision to every writer it touches.
   Check data assumptions against the rules that use them (for example a public dataset filmed in another
   time zone never triggers "night only" rules).
2. Back up the parts first, then spawn one background rewriter per 3 to 4 lessons, in dependency order:
   parts that build on a rewritten part start after it, so they inherit its corrected specs.
3. When writers finish, run a consistency pass yourself: grep every lesson for each reported spec change
   (renamed fields, new config keys, corrected sizes, model files, paths) and patch the stragglers.
4. Run `scripts/check_course.py`, rebuild, republish, and add the new spec changes to the brief's
   source-of-truth list before the next wave.
Expect lessons to roughly double in length; that is the cost of commands the user can follow.

## Reference solutions (when the user asks to see the code)
Some users want each lesson's code available but hidden until they expand it. Never paste unrun code.
1. Keep a private reference repo outside the public one: copy the user's tracked files, symlink large data and
   weights, `uv sync`, and `git init` it locally (no remote). Tag the baseline `lesson-<id>` for the lesson the user
   last finished.
2. For each lesson in order: write the files the lesson specifies, run the lesson's tests and every checkpoint
   command, then commit and tag `lesson-<id>`. Later lessons grow earlier files, so a lesson shows each file as it
   is at its own tag. Lessons build on each other: do them in order (one writer per part, sequential).
3. List each lesson's files in `<course-dir>/solutions.json` and run
   `python3 scripts/embed_solutions.py <course-dir> <reference-repo>`. It writes a `## Solution` section (one
   collapsed `??? solution "<path>"` block per file) before `## Checkpoint`, with the date the code passed.
4. The build needs `pymdownx.details` (in `build_course.py`); the page styles `details.solution`;
   `check_course.py` exempts the Solution section from the code-block length limit.
