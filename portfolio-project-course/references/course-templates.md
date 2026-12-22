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
    maps/              optional: project.md and part<N>.md (see maps-and-plain-words.md)
    course-config.json optional: title, lines, the "Where you are" strip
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
Map: <strip ids this lesson builds, from course-config.json>

## In plain words
**High school.** 3 to 4 sentences, an everyday analogy, no jargon, nothing false.

**College.** 3 to 5 sentences with the real terms and the key mechanism.

**The one idea to keep:** one short sentence.

## This lesson in one picture
One ```flow block (5 to 9 boxes, AI boxes marked, failure edges shown) with a caption: line.

## Why this lesson
2 to 4 sentences: what it adds and why a hiring manager would care.

## Read first
Exact lesson links, one line each on what to take for THIS build and what to skip.

## What you will build
Files, functions, commands, inputs and outputs, data shapes. Specs, not solutions. Every function, class
and file named here must also be named in the step that first needs it ("then add `open_source` ... ; `cmd_run`
imports it"). A name that only the spec lists is how a learner runs a command mid-lesson and gets an
ImportError; `scripts/trace_steps.py` finds these once the reference solutions exist.

## Steps
Numbered, plain-English build order and the decisions to make. Every command the user runs
sits on its own line in a ```bash block with a `# what it does` comment; no command hides inside prose.
On a third to a half of the steps, an indented `**In short:**` paragraph says what the step does and why;
under the steps whose mechanism is hard to picture, a ```flow or ```figure diagram (indented 4 spaces).

## Hints
At most 3 lines each; API names and shapes only, verified against current docs. Never a solution.

## Checkpoint
Commands to run, the exact observable result, an acceptance checklist. A command that opens a file for the
learner to look at names a player that works on their OS: on macOS, QuickTime shows OpenCV `VideoWriter` files
(`mp4v`) as solid green, so play them with `ffplay -autoexit <file>` or encode H.264 with ffmpeg first.

## Common traps
3 to 6 bullets.

## Explain it in an interview
2 or 3 questions and what a good answer covers.

## Commit
Suggested commit message and the line to add to NOTES.md. When a step asks the learner to record measured
numbers, show one sample output line with a short table saying what each field means and which ones to copy,
and give the NOTES line one slot per measurement actually requested (two runs at two resolutions need two
fps slots, not one). Learners who cannot tell which number goes where stop there.

## Stretch (optional)
```

The Map line, In plain words, the one picture, In short notes and diagrams are optional per course; the
method and its rules are in `references/maps-and-plain-words.md`. `check_course.py` does not require them.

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
- Every download that saves a file uses `curl --fail -L -o <file> <url>`: without `--fail`, a 404 page is saved
  as the file (9 bytes of "Not Found" named `model.pt`) and the error only shows later as a corrupt checkpoint.
  Status checks that expect an error code (`curl -s -o /dev/null -w "%{http_code}"`) stay without it.
- The core writer owns shared interfaces and messages the other writers; others align to it.
- A "Settled by Part N" section per finished writer, newest first in authority: the names, ports, env vars,
  schemas, pins and decisions that writer had to fix. The next writer reads them all; the lead adds each one
  from the writer's report and greps every lesson for any name it changed.

## Alignment
After the core part lands, send every other writer the contract (package, CLI, config files, database
path and schema owner, how apps plug in and add tables, time handling). When two writers disagree,
decide and tell both. Keep features right-sized for a portfolio; prefer the simpler format.

## Checks before publishing
`python3 scripts/check_course.py <course-dir> --map <provider>-map.json --banned "Name1,Name2"`
reports broken course links, missing template sections, banned names (whole words, case-insensitive), em dashes, code blocks over 25
lines and citation coverage per course. Grep for commands used in one part but never defined.

## Publishing the page
1. `uv run --with markdown --with pymdown-extensions python scripts/build_course.py <course-dir> --title "..." --subtitle "..."`
   (pymdown-extensions is required: without superfences, code blocks inside numbered steps render as inline text.
   After each build, check that the number of `<pre>` blocks equals the number of fenced blocks in the lessons.)
   writes `site/course.json` (parts, lines, lessons with rendered HTML, and `maps` from `maps/*.md`;
   it reads `course-config.json` from the course folder if present). `--out <scratch>` builds elsewhere
   for checks. Copy `assets/course-page.html` to `site/index.html` once, and again after the skill's page
   changes. Then run `scripts/check_render.py <course-dir>` (steps not merged or split, no leftovers).
2. Artifact tools: call `guide` (intent other, topic pages) once per session; publish with
   `publish_files` (`index.html`, `course.json`), then `declare_capabilities` with
   `{"db": {"rules": [{"path": "progress", "read": "view", "write": "owner"}]}, "user": {}}`.
   Republish only `course.json` after lesson edits.
3. Progress lives in db docs `progress/l-<part>-<n>` as `{status, at}`; read it later with `db_list`. When
   the learner says they started or finished a lesson, write it for them (`db_list` first: an existing doc
   needs `ifVersion`), and mark earlier lessons done if they skipped marking them.
4. Test with `python3 -m http.server` in `site/`: browser automation cannot click or scroll inside the
   sandboxed artifact frame, so a local copy is where interaction is checked.
5. If a publish is refused because the page is shared with an outside guest, stop and ask the user
   (it is often their own second account); do not work around it.
6. Save a memory pointer: URL, slug, rebuild command, where progress lives.
7. Before every republish, compare the new build with what is live (keep a copy of the last published file, or
   fetch it with the artifact tools): list the lessons that changed and check that the words outside solution
   blocks changed only where you meant them to (another session may have edited lessons too). After
   publishing, compare the served files' sha256 with your local files.
8. When the learner reports an error, read their repo read-only first (file contents, timestamps; never print
   `.env` values), tell them the fix with one-line explanations, then fix the lesson and look for the same
   pattern everywhere else: `scripts/trace_steps.py` for code needed early, a grep for commands (one bad
   `open video.mp4` usually has a twin in a later part). Republish and say what changed and where.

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
   Check that every public clip a lesson names contains the events the lesson labels or tests: run the
   detector over it, or count events in the dataset's own activity annotations, and pick files from those
   annotations, never by date and hour alone (in one course, four of five clips chosen by date showed an empty
   scene). A split by whole days needs a labelled day in every split, or the test set and any gate built on
   it stay empty; the reference build must hold the same clips the lesson names.
2. Back up the parts first, then spawn one background rewriter per 3 to 4 lessons, in dependency order:
   parts that build on a rewritten part start after it, so they inherit its corrected specs.
3. When writers finish, run a consistency pass yourself: grep every lesson for each reported spec change
   (renamed fields, new config keys, corrected sizes, model files, paths) and patch the stragglers.
4. Run `scripts/check_course.py`, rebuild, republish, and add the new spec changes to the brief's
   source-of-truth list before the next wave.
Expect lessons to roughly double in length; that is the cost of commands the user can follow.

## When writers cannot run everything: the live-run backlog
Check the learner's environment before spawning writers (for example `docker version` answers with a Server
section, the CLIs the course uses exist), because writers verify by running. If something is blocked, keep
writing and verify what can run offline, then run the rest in a verification pass once it is unblocked.
- Offline kit that worked: Postgres with pgvector from the `pgserver` package in a throwaway env; `httpx.MockTransport`
  for HTTP clients; an in-memory MCP client; a local OpenAI-compatible stub for self-hosted models; the model
  library's test models instead of paid calls; `docker compose config` (no engine needed); standalone binaries in
  scratch for `caddy adapt`, `actionlint`, `shellcheck`, `hadolint`; `terraform init -backend=false` plus
  `validate` and `fmt -check` with the real provider downloaded to scratch.
- Writers mark every step they could not run "(unverified: <what it needs>)" and append it, by lesson id, to
  `<course-dir>/LIVE_RUN_BACKLOG.md`. Steps only the learner can run (their cloud account, a remote server, an
  app console) get their own backlog section per system and stay marked in the lesson.
- The verification pass has its own short brief (`VERIFY_BRIEF.md`): run each lesson as the learner would, in a
  worktree at the previous lesson's tag; fix lessons and reference code (fix tags as above); record what was
  measured with the hardware and date ("measured on <machine>, <date>: <value>", never as a result to claim);
  remove verified items from the backlog. One verifier per part, in order: fixes ripple forward, and one heavy
  local stack at a time is all a laptop's container VM holds (Docker Desktop defaults to half the RAM, capped at
  8 GB).
- Background writers die with the session that spawned them (a restart or a network drop). Before replacing
  one, run `git status` in the reference repo and tell the new writer to keep, finish or discard the
  uncommitted work it finds; never reset tags.
- When a later lesson changes something an earlier lesson promised (a pass mark, a port, a deliverable), update
  the promising lesson too, especially a scope or contract document: the learner's client would read that one.

## Reference solutions (when the user asks to see the code)
Some users want each lesson's code available but hidden until they expand it, next to the step that writes it.
Never paste unrun code.
1. Keep a private reference repo outside the public one: copy the user's tracked files, symlink large data and
   weights, `uv sync`, and `git init` it locally (no remote). Tag the baseline `lesson-<id>` for the lesson the user
   last finished.
2. For each lesson in order: write the files the lesson specifies, run the lesson's tests and every checkpoint
   command, then commit and tag `lesson-<id>`. Later lessons grow earlier files, so a lesson shows each file as it
   is at its own tag. Lessons build on each other: do them in order (one writer per part, sequential).
   Optional lessons that are independent of each other can run in parallel: each on its own branch `opt/<id>`
   cut from the last core tag, worked in a git worktree in the writer's scratch folder. With writers in parallel,
   nobody checks out branches in the shared working tree, and each re-reads `solutions.json` right before merging
   its entries.
3. Map each lesson's files to the step that completes them in `<course-dir>/solutions.json`
   (`{"1.4": {"src/pkg/tracking.py": 3, "tests/test_tracking.py": 4}}`; `null` puts a file in a closing Solution
   section). Choose step numbers by hand: matching file or class names automatically puts blocks in wrong steps.
   If a later lesson fixes a bug in an earlier lesson's file, don't rewrite the reference history: map the earlier
   entry as `{"step": N, "ref": "<fix commit>"}` so that lesson shows the corrected file.
   Make that fix commit on a side branch cut from the earlier lesson's own tag (a git worktree, then re-apply or
   cherry-pick the fix) and tag it `fix-<lesson>-<topic>`: a fix committed on top of `main` also carries every
   later lesson's changes to that file, so the earlier block would show future code. Apply the same fix to every
   lesson that shows the file, and to `main` for the lessons still to come.
4. Run `python3 scripts/normalize_lists.py <course-dir>` then
   `python3 scripts/embed_solutions.py <course-dir> <reference-repo>`. The embed script places one collapsed
   `??? solution "<path>"` block inside each mapped step, indented 4 spaces; re-running replaces old blocks.
5. A file built across several steps must also show its part in the earlier steps, or the learner writes one
   class in step 4 with no solution until step 9. Map extra keys `"path#part": {"step": N, "only": [names]}` (or
   `"until"`), with `"drop"` for lines that import later code and a short `"note"` where a clean split is not
   possible. A step that adds a CLI subcommand gets two blocks: the command's function (`"only"`) and its
   registration in `main()` (`{"step": N, "parser": "<command>"}`, which shows just that command's
   `add_parser` lines). `main()` itself usually cannot be shown yet: it registers later commands too, and
   copying it would reference functions that do not exist. The step text also names the registration.
   `"parser"` takes a list for a step that adds several commands at once (code moved from another CLI).
   `python3 scripts/check_cli_steps.py <course-dir> <reference-repo>` lists every subcommand a lesson adds and
   fails when no block shows its registration by the first step that runs it (trace_steps.py cannot see
   registrations: they are calls inside `main()`, not imports). Then run
   `python3 scripts/trace_steps.py <course-dir> <reference-repo>`: it rebuilds the learner's
   code at every step and lists every import or name needed before any step has asked for it. Read each finding
   against the step text: either the text never tells the learner to write that code yet (add one sentence and a
   block), or a block shows a later version (split it or label it). A heuristic over step titles is not enough:
   code named only in the spec is exactly what it misses.
6. The build needs `pymdownx.details` (in `build_course.py`); the page styles `details.solution`;
   `check_course.py` exempts solution blocks from the code-block length limit and flags unindented text inside a
   numbered step.

## Adding a part to a course already in use
When the learner asks for a new part mid-course (a new project or capability), build it reference-first:
1. Spike the risky pieces before writing anything: the model or library loads and runs on the learner's machine,
   each public data set downloads and actually contains the events the part needs (count them: detector run or
   the dataset's own annotations), and anything the part claims to join really overlaps in the data.
2. One builder agent implements the part lesson by lesson on its own branch from the tag where the learner will
   start it, one tag per lesson, tests at every tag, and reports after each tag. At the end it writes a facts-only
   build notes file (per lesson: files, public names, exact commands with real output, decisions and why, traps,
   which file version a solution block should show). Writers who never saw the build write the lessons from those
   notes and the tags, in parallel, and each saves its solutions mapping to a file (long reports get cut off).
3. Score the held-out test once. If it fails, the failure is a lesson: explain it, then add a fix lesson that moves the
   spent test set to dev and scores a fresh one (a different day) once. Never retune on the set that failed.
4. If the new part's number is not its place in the learning order, set the order in the outline table (lessons are
   emitted in table order, which drives next/prev and the trace checks), and merge every later part's lesson tags,
   in order, onto the new part's last tag (`after<N>-<id>` tags). Point those later lessons' shared-file solution
   blocks at the merged tags, so copying a whole file never deletes the new part's lines.
5. Ship the part, its map, the project map figure and the page code in one update after every check passes.

## Markdown list rules (Python-Markdown is strict)
- Everything inside a numbered step ("N. **Title**"), including code fences and notes, must be indented 4 spaces.
  Otherwise the list ends, and the next step restarts at "1." (Python-Markdown ignores start numbers).
- A list needs a blank line before it, or it renders as one run-on paragraph.
- Fix both with `scripts/normalize_lists.py`; it indents block by block and never re-indents a block that is
  already deep enough (shifting a whole step uniformly turns nested bullet lists into code blocks).
- After each build, check: one `<ol>` per Steps section, `<pre>` count equals fenced-block count, no literal `???`.
