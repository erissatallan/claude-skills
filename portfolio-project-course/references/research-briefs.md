# Research subagent briefs

Spawn these in one message as background `general-purpose` agents. Adapt the topic lists to the target area; the shared preamble stays.

## Shared preamble (paste into every brief)

```
You are researching facts for a design document. Context: <one paragraph: the user's target roles,
their present work in generic terms, the kind of projects, the long-term goal, the hardware>.
Today is <date>.

RULES: Research only. Do not create accounts, sign in, buy anything, install packages, or download
datasets, models or large files. Verify every fact online today from primary sources (official docs,
PyPI JSON https://pypi.org/pypi/<pkg>/json, GitHub releases and LICENSE files, regulator sites).
Never rely on memory for versions, licences, prices, dataset terms or laws. For every fact give the
URL and "checked <date>". Mark anything you could not verify as UNVERIFIED. Do not put the user's
name, employer or clients in any search query. Do not run git.

WRITE your findings to <workspace>/notes/<topic>.md (markdown, tables welcome, up to ~2,500 words).
Write nowhere else. Then return a 10 to 15 line summary.
```

## Topic briefs (pick 4 or 5)

1. **Models, frameworks, licences.** Latest versions and release dates; what each supports; official
   benchmark numbers with the hardware they were measured on; export or deployment formats for the
   user's hardware; the licence of code AND weights, quoted (copyleft such as AGPL-3.0 changes what a
   company can do with it); licence-friendly alternatives with their versions and status (flag stale
   repos); evaluation tools.
2. **Data.** Named public datasets or data sources: official link, exact licence and whether commercial
   use is allowed, size, annotation type, how access works, realistic fit (viewpoint, domain). Free
   stock sources and their restrictions. How much labelled data the main framework recommends.
   State clearly when no commercially usable data exists.
3. **AI or integration layer and costs.** Current model IDs and prices, how inputs are billed (for
   example the image token formula), caching and batch discounts, structured outputs and tool use,
   protocol versions (MCP spec, SDK versions, renamed classes), local or open alternatives with
   licences and speeds, channels (messaging APIs, their prices per region, size limits, buttons).
   End with a worked cost table: cost per unit and per day at three volumes, arithmetic shown.
   Include prior art (what already exists, stars, licence) so projects can differentiate.
4. **Law, privacy, ethics.** The user's jurisdiction's data protection law (quote sections), its
   regulations and registration rules, regulator guidance and enforcement cases with amounts, rules
   for filming or collecting data, the international context foreign employers will ask about, and
   research on realistic accuracy and bias. End with derived checklists (labelled as derived, not
   legal advice): collecting own data, running a pilot with a friendly business, what a public repo
   must never contain.
5. **Tools, hosting, hardware, courses, prior art.** Labelling tools (version, licence, free limits),
   app stack versions, cheap demo hosting (what fits a recorded replay vs a live demo), edge hardware
   prices, cheap devices to collect own data, courses (OPEN each page; title, provider, price, length,
   what it covers), and the closest existing repos to differentiate from.

## After they return
Read every notes file in full before writing. Cross-check figures that appear in two notes. Keep the
notes in the deliverable: they are the source trail.
