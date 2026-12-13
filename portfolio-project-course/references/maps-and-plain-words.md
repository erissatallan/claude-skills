# Maps and plain words: the whole picture before the details

Many learners want to see the whole process before the details. This method adds, on top of the lessons:
a project map, one map per part, a "Where you are" strip on every lesson, a two-level plain explanation and
one picture at the top of each lesson, short "In short" notes inside the steps, and small diagrams where a
mechanism is hard to picture. Do one lesson, the project map and one part map first, show them to the user,
and only then roll the shape out to every part.

## Principles
1. **One overview first, then one section per question.** A map opens with one picture of everything, then
   answers the questions a reader actually asks ("what happens to one request?", "what gets stored?", "where
   does the AI run?", "what can go wrong?"), one section each, in the order data travels through the system.
2. **Every real branch and failure path is shown.** Retries, drops, fallbacks, timeouts, rejected input. A
   diagram with only the happy path teaches a false system.
3. **AI steps and plain code are always told apart.** Mark a box `ai` only where a model runs; everything else
   is deterministic code, a store, data, a person or an outside service. Readers should see at a glance how
   little of the system is a model.
4. **Real numbers only.** Every number traces to the lesson text or the verified reference code; example
   values say "(example)". No invented accuracy, latency or cost.
5. **Tables for many parallel items.** Six endpoints, eight config keys or five event types read better as a
   table than as six boxes.
6. **Two fixed explanation levels plus one idea.**
   - *High school*: 3 to 4 sentences, an everyday analogy, no jargon, and nothing false. If the true thing is
     hard, choose an easier true thing; never teach something wrong to make it simple.
   - *College*: 3 to 5 sentences with the real terms and the key mechanism.
   - *The one idea to keep*: one short sentence.
7. **Diagrams go under the steps whose mechanism is hard to picture**: a data shape, a state machine, a timing
   window, a request path, a matching rule. Not under every step.
8. **Say what the code really does**, including the uncomfortable parts (a privacy feature that is opt-in, a
   check that only runs in CI). A map that flatters the system is wrong.
9. **Check every figure visually, in light and dark, before publishing.**

## Files and what the page does with them
```
course/
  course-config.json    optional: title, lines, "strip" (see below), "defaultMap"
  maps/project.md       the project map, shown at #project
  maps/part<N>.md       one map per part, shown at #part-<N>
  part<N>/<ID>-*.md     lessons, with a Map: line and the sections below
```
`scripts/build_course.py` puts maps into `course.json` under `"maps"`; `assets/course-page.html` links the
project map from the header and the top of the lesson list, part maps from the part headings and the transit
line labels, and draws a progress overlay: a strip chip or map box whose lessons are all Done gets a tick or
a green outline, and lesson boxes in part maps fill when Done and dash when In progress.

### The strip (course-config.json)
```json
{"strip": [{"group": "Start", "items": [["setup", "Workspace"], ["data", "Data"]]},
           {"group": "Core", "items": [["ingest", "Ingest"], ["model", "Model"], ["store", "Store"]]},
           {"group": "Projects", "items": [["api", "API app"], ["eval", "Eval harness"]]}]}
```
Ids are the project map's boxes in the order data travels, grouped. Use the same ids as node ids in the
project map's overview diagram, so the overlay outlines those boxes as lessons are done. No `strip` key, no
strip. `"defaultMap": {"3": ["api"], "1.2": ["model"]}` gives a strip position to lessons without a Map line
(by lesson id, else by part).

## The project map (maps/project.md)
```
# How it all fits: the project map
One paragraph: what this describes, as of which date and lesson, what is planned but not built.
## In plain words              High school, College, The one idea to keep
## The whole system at a glance one ```flow (or ```figure) with the strip ids as node ids
## <question 1>                 e.g. What happens to one request, end to end
## <question 2>                 e.g. What gets stored, and who reads it
...                              in the order data travels; a picture or a table each
```

## Part maps (maps/part<N>.md)
```
# Part N: <name>
One sentence: how many lessons, about how many hours, what exists at the end.
## In plain words               High school, College (the one idea is optional here)
## How the lessons connect
    ```lessons
    caption: One sentence on the order and why.
    N.1 <what it produces, under 30 characters>
    N.2 ...
    ```
## (optional) Where each lesson sits in the pipeline   one ```flow with lesson links
## What you have at the end     4 to 6 bullets, each a real command or file from the checkpoints
```
The `lessons` fence draws one box per lesson; arrows come from each lesson's `Builds on:` line, earlier parts
fold into one "From Part N" box, and redundant arrows are removed.

## Each lesson
Right under the `Project:` line, in this order:
1. `Map: <ids>`: the strip boxes this lesson builds (one or two). Unknown ids fail the build.
2. `## In plain words`: exactly three paragraphs, starting `**High school.**`, `**College.**` and
   `**The one idea to keep:**`.
3. `## This lesson in one picture`: one ```` ```flow ```` block, 5 to 9 boxes, kinds marked honestly, a
   failure edge (`~>`) where the lesson handles one, and a `caption:` that states what the picture shows.

Inside the steps:
4. `**In short:**` one or two sentences (what this does and why) on the steps whose purpose is not obvious
   from the title: about a third to a half of them. In a numbered step it is a paragraph indented 4 spaces,
   with blank lines around it. One note may cover several steps: `**In short (steps 4 to 6):**`.
5. One to three small diagrams under the hard steps: ```` ```flow ```` for flows, ```` ```figure ```` for
   anything else. Inside a numbered step, indent the fence 4 spaces.

Never change commands, code, checkpoint outputs, hints or solution blocks while adding these.

## Diagram rules
- **Flow specs** (`scripts/flowmap.py` docstring has the grammar): under 25 lines. Box text: line 1 a name,
  line 2 a short detail, each under about 24 characters. Edge labels under about 18 characters. Kinds:
  `code`, `ai`, `store`, `data`, `person`, `ext` (an outside service), `fail`, `here`. Link a box to a
  lesson with ` @ #l-2-3` at the end of its line.
- **Hand-written figures**: one `<figure><svg ...>...</svg><figcaption>...</figcaption></figure>`. Give the
  `<svg>` a `viewBox` sized to the content (width at most 660) and a `width` attribute equal to the viewBox
  width, so a small figure never scales up to the full column; `style="max-width:100%;height:auto;font-size:12.5px"`;
  `role="img"` and an `aria-label` that states the claim. Text in `currentColor`, one accent colour, one
  warning colour, no `<style>`, `<script>` or `<foreignObject>`, ids prefixed with the lesson id so they stay
  unique on the page. Budget about 7 px per character of 12.5 px text when sizing boxes and columns.
- A picture says one thing; the caption says what that thing is.

## Checks before publishing
```bash
python3 scripts/normalize_lists.py <course-dir>          # fixes indentation inside numbered steps
python3 scripts/check_course.py <course-dir> --banned "Name1,Name2"   # expect: OK
uv run --with markdown --with pymdown-extensions python scripts/build_course.py <course-dir> --out <scratch>
python3 scripts/check_render.py <course-dir> --site <scratch>         # every line OK, problems: 0
python3 scripts/figsheet.py <course-dir> --site <scratch> 1.2 part-1 > <scratch>/figs.html
python3 scripts/figsheet.py <course-dir> --site <scratch> --dark 1.2 part-1 > <scratch>/figs-dark.html
```
Screenshot both sheets with headless Chrome (the `figsheet.py` docstring has the command; use your own
`--user-data-dir`), cut tall images into pieces, and look at every figure: no text spilling out of a box, no
label on top of another label or a line, no arrow through a box, readable in both themes. Then serve the
built page locally (`python3 -m http.server`) and screenshot `#project`, a `#part-N` and one lesson; stop
the server by its PID. `scripts/without_solutions.py <course-dir> <id>` prints a lesson without its long
solution blocks, with real line numbers, for reading before editing.

## Rolling it out with parallel writers
Write a short brief: the approved model lesson and maps to copy (shape and voice, not content), the strip
ids, a facts file for the pictures (from the lessons and reference code; those win on disagreement), the
rules above, the checks, and a short report format (per lesson: In short notes added, diagrams and what each
shows, any fact not confirmed, anything in the lesson that looks wrong, listed rather than fixed). One writer
per part, each editing only its own lessons and its own part map.
