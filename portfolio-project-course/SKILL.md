---
name: portfolio-project-course
description: Finds and designs a handful of showable portfolio projects that prove competence in a target area (for example AI engineering, forward deployed engineering, computer vision, data engineering), sit close to the user's present work, ship one by one and build on each other towards a bigger goal; verifies every tool, dataset, licence, price and law online; then turns the projects into a self-paced course whose lessons point to exact lessons in real courses the user is taking, published as a progress-tracking page. Use it whenever someone asks for portfolio projects, side projects to get hired, "projects that show I can do X", a build plan or roadmap of projects for a job search, stepping-stone projects towards a hard goal, or wants a set of projects turned into a course, curriculum or study plan tied to Ultralytics Academy, OpenCV University, Hugging Face, DeepLearning.AI, Claude Academy or similar, even if they never say "portfolio" or "course".
---

# Portfolio projects, then a course to build them

Two phases. Phase A researches and designs 3 to 5 projects. Phase B turns them into a course the user works through, writing the code themselves. Either phase can run alone: some users want only the research, some arrive with projects and want the course.

The quality bar comes from what hiring managers trust: projects with a real user, measured results, honest limits, and evidence that maps to lines in real job postings. Everything below serves that.

## Ground rules (why they matter)

- **Verify, never recall.** Versions, licences, prices, dataset terms and laws change monthly. Every one you cite needs a URL and the date you checked it; mark anything you could not confirm as UNVERIFIED. A wrong licence or a dead API in a portfolio plan costs the user weeks.
- **Never invent numbers.** No accuracy, latency or cost figure is stated as a result unless it was measured; estimates are labelled as estimates with their arithmetic. Projects are designed to *measure* things, and the README reports what was measured on what data.
- **Close to present work, but clean.** Projects should reuse what the user already knows (less overwhelm, better interview stories) while never copying employer or client code, data, names or numbers. Read their existing code read-only to learn patterns; the public repo is written fresh. Private research that mentions employer internals stays outside the public repo folder.
- **The user writes the code** in Phase B unless they say otherwise. Lessons give specs, readings, hints and checkpoints. If the user wants to see solutions, add them as collapsed, verified reference code per lesson ("Reference solutions" in `references/course-templates.md`), never as unrun code.
- **Every terminal command is written out.** The user writes the program logic, but never has to guess a shell command. Each step that runs something shows the exact command on its own line in a code block, with a one-line comment saying what it does and what output to expect. Exploration steps (browsing a bucket, finding a device URL, probing a file) give the next command to type, not "walk down the folders".
- **Each project ships on its own** (a public repo, README with GIF or video, a demo, a short write-up) and also moves the long-term goal forward. A project that only makes sense after three others is a milestone, not a project.

## Phase A: research and design

### A1. Read before asking
Read whatever the user points to: their profile or CV, current work (code read-only; skip client folders and never open `.env`, `*.conf` or credential files), notes on what is safe to publish, and 2 to 4 target job postings. Pull out:
- the patterns and stack they already use (these become "reuses conceptually");
- the gaps their current work has that a public project could honestly fix (for example "no accuracy was ever measured");
- the exact posting lines each project should map to.

Ask only what the files cannot answer: hours per week, the long-term goal, hardware, what may be public, where to write, git rules. Give a recommendation with every question.

### A2. Research in parallel, into sourced notes
Spawn 4 to 5 background research subagents in one message, each writing a notes file (`<workspace>/notes/<topic>.md`) and returning a short summary. Typical split: (1) core tools, models, versions and licences, plus licence-friendly alternatives; (2) public datasets or data sources with licence, size, access and commercial-use status; (3) the AI or integration layer and its costs (models, prices, token formulas, protocols, channels), with a worked cost-per-unit table; (4) law, privacy and ethics in the user's jurisdiction plus the international context employers will ask about, with a sober note on realistic accuracy claims; (5) labelling, hosting, hardware, courses (opened and checked) and prior art to differentiate from. Brief template: `references/research-briefs.md`.

While they run, draft the designs that do not depend on pending facts.

### A3. Test the seed ideas, then design
Make a verdict table for every seed idea (keep, merge, split, reject, add) with a one-line reason; prior art is the usual reason to reshape an idea ("chat with your cameras already exists; a measured false-alarm reduction does not"). Then design 3 to 5 projects. For each, cover all twelve sections in `references/project-spec.md` (pitch and user, posting map, relation to present work and the long-term goal, architecture with targets, stack with verified versions, data, the AI layer in detail, evaluation, privacy and licensing, build plan with an MVP weekend, showcase, risks and scope cuts).

Also write: a shared foundation (one monorepo with per-project tags is usually right when projects share a core), a licensing decision (call out copyleft dependencies such as AGPL and what they mean for the user's employer), a ranking, an N-week plan that ships two projects at the user's real hours, the chain from the projects to the long-term goal, courses that directly support the builds, open questions with recommendations, and a sources section.

### A4. Deliver
One `RESEARCH.md` (summary first) plus the notes folder. Commit and push after each change if the workspace is a repo. Tell the user the outcome in five lines with the path, and flag anything urgent you found (for example a licence problem in their current product) as soon as you find it, not at the end.

## Phase B: the course

### B1. Map the real courses first
Before writing lessons, build a lesson-level map of every course the user is taking or wants tied in, so lessons can cite exact lessons, not course names.
- Public catalogues: fetch the course pages and extract every lesson slug, title and one-line description into `course/<provider>-map.json`. Lesson pages that are public can be read by the writers.
- Logged-in courses: use the user's browser profile (Claude in Chrome; let the user pick the profile with `switch_browser` if several are connected). Read the outline and each unit; many platforms link notebooks you can download and summarise (headings and API calls). Never create accounts or submit enrolment forms yourself; ask the user to log in.
- Record what each unit really covers and what to skip, in `course/<provider>-map.md`.

### B2. Outline, template, brief
Write `course/OUTLINE.md`: parts (one per project, plus setup and the shared core), lessons with IDs (`1.4`), titles, hours and mapped readings. Then a lesson template and a writer brief (`references/course-templates.md` has both). The template's sections: why this lesson, read first (one line per reading on what to take), what you will build (specs), steps, hints (short, API shapes only, collapsible), checkpoint (runnable command plus acceptance list), common traps, explain it in an interview, commit, stretch.

If the user wants to see the whole before the details, add maps and plain explanations: a project map, part maps, a "Where you are" strip, a two-level plain explanation and one picture per lesson, short "In short" notes and diagrams under hard steps. Method, file formats and checks: `references/maps-and-plain-words.md`. Approve one lesson and the maps with the user before rolling the shape out.

### B3. Write lessons in parallel, then align
Spawn one named background writer per part (or two small parts per writer), each told to read the brief, fetch and read every cited lesson page, and verify every API against current docs or source. The writer of the shared core defines the interfaces (package and CLI names, config files, database, hooks, migrations) and messages the other writers; you resolve cross-part disagreements by deciding, not by letting writers negotiate. Expect one alignment round after the core lands. If writers cannot run some steps (no container engine, no access to the learner's accounts or servers), they verify offline, mark the rest and log it in a live-run backlog; run a verification pass when it is unblocked ("When writers cannot run everything" in `references/course-templates.md`).

### B4. Check, publish, track
Run `scripts/check_course.py` (valid course links against the maps, banned names, missing sections, long code blocks, em dashes, citation coverage per course). Fix or explain each finding. Then build and publish the course page: `scripts/build_course.py` turns the outline, lessons and maps into `course.json`, and `scripts/check_render.py` checks the rendered steps; `assets/course-page.html` renders it as a network map (one line per project, a station per lesson) with a reader and Not started / In progress / Done buttons saved to the artifact database so progress follows the user across devices and later sessions can read it. Publish with the artifact tools (publish files, then declare `db` with a `progress` rule and `user`), test locally with `python3 -m http.server` because browser automation cannot click inside the sandboxed artifact frame, and save a memory pointer to the page and its slug. Details and gotchas: `references/course-templates.md`.

When the user starts building, run rewrite passes a part or two ahead of them to turn prose into exact, verified commands ("Revising lessons in place" in `references/course-templates.md`).

Report coverage honestly ("cites 45 of 59 Academy lessons; the rest are segmentation and paid features these projects do not use") and offer optional lessons that would close a real skill gap (for example a fine-tuning lesson if no project trains a model).

## Output checklist
- Phase A: `RESEARCH.md`, `notes/*.md`, every fact sourced and dated, no unmeasured numbers, no employer or client names beyond what is public.
- Phase B: `course/OUTLINE.md`, maps per provider, one markdown file per lesson, `course/site/` with the page and build script, a published page link, a memory note with where progress lives.
