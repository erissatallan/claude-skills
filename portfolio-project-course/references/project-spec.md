# The twelve sections every project design covers

Write each project at this depth. The point is that the user can start building from the design
alone, and that every claim in it can be checked.

1. **Pitch, user, problem.** One line. Who uses it (the user themself counts), how, how often. What
   problem it removes.
2. **Why a hiring manager cares.** A table: skill it proves | the exact posting line it maps to
   (quote the line, name the company). Integrations, agents, evals, deployment, monitoring and
   customer framing are the usual columns for AI and forward deployed roles.
3. **Relation to present work and the long-term goal.** What it reuses conceptually from the user's
   current work (never code), what it adds, and which step towards the long-term goal it is.
4. **Architecture.** A component diagram in a text block, the data flow, where it runs, and targets
   (latency, throughput, cost) labelled as targets until measured. Use published benchmarks with
   their hardware as anchors and label your own estimates.
5. **Stack.** A table of layer | choice | version, every version verified and dated.
6. **Data.** Named sources with links, licences and sizes; what to label yourself, how much, with
   which tool; how to collect own data legally.
7. **The AI layer in detail.** What the model decides versus what code decides (a table helps), the
   prompt or tool definitions in draft, the output schema, the policy code applies to the model's
   answer, how false positives or bad answers are cut, and cost per unit and per day with arithmetic.
8. **Evaluation.** Metrics with definitions, a small labelled test set (size stated), confidence
   intervals when the set is small, and how results appear in the README (date, commit, model ids,
   data described). Never claim a number before it is measured.
9. **Privacy, legal, licensing.** The specific obligations from the law note, what never to publish,
   the licence consequences of the stack for a public repo and for commercial use.
10. **Build plan.** Milestones with hours at the user's weekly budget; an MVP that ships in one
    weekend; what "done" means (public repo tag, README with GIF or video, demo, write-up, a week of
    real use).
11. **Showcase.** README outline, a 2-minute demo script with timestamps, one resume bullet in past
    tense starting with a verb and containing no invented metric (to use only once built), and a
    LinkedIn angle.
12. **Risks and scope cuts.** A table: risk | what to cut.

## Around the projects
- **Seed idea verdicts** with reasons, and prior art.
- **Shared foundation:** repo layout, core architecture, shared schema, clean-room rules.
- **Ranking table** (hiring value, effort to MVP, value towards the goal, risk) and why the first one
  goes first (usually: its MVP builds the shared core and it has a user within days).
- **N-week plan** with dated weeks, hours per week, and what ships at the end of each.
- **The chain to the long-term goal**, stage by stage (signal, built in, who decides: code, model or
  human), plus a sober note on what is hard and what accuracy claims are realistic, with sources and
  a worked base-rate example where false positives matter.
- **Courses** that directly support the builds (opened and checked).
- **Open questions**, each with a recommendation.
- **Sources** grouped by topic, all dated.
