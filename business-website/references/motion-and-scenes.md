# Motion and illustrated scenes

Motion earns its place by explaining something or making the page feel cared for. If it does neither, cut it. For curves and timing, use Emil Kowalski's skills; this file is a menu of pieces and the traps in each. Most sites need one or two of them, and some need none. Pick what suits this business; do not add them all.

## House rules
- **Reduced motion is a real state, not a fallback.** Every animation needs a still frame that makes sense by itself.
- **Pause off-screen** with `IntersectionObserver`: videos, scenes, logo rows, canvases.
- **Animate transform and opacity.** Reserve space before anything loads so nothing jumps.
- **Load heavy scenes on demand** with a dynamic import, and clean up on unmount.
- **Add a review switch.** `?still` in the address freezes all motion in its final state for screenshots. Give each scene a seek option (`?scene-t=12`) so any moment can be captured and discussed. Put both behind the same helper as reduced motion:

```ts
export const isStill = typeof location !== 'undefined' && /[?&]still\b/.test(location.search);
export const prefersReducedMotion = () =>
  isStill || matchMedia('(prefers-reduced-motion: reduce)').matches;
```

## Smooth scrolling
The "expensive" feel on many agency sites is inertia: the page glides to a stop. Lenis does it (`npm i lenis`), with lerp around 0.1.
- Off for reduced motion; leave native scrolling on touch.
- Start once in the layout, stop on unmount.
- Remove CSS `scroll-behavior: smooth`; the two fight.
- Send in-page links through `lenis.scrollTo` with an offset for the sticky header, jump instantly to the top on page change, and handle `#anchor` after the new page has rendered.
- Mark inner scroll areas with `data-lenis-prevent`.

## Logo rows
- Constant **speed**, not constant duration: duration = track width ÷ about 42 px per second. Doubling the gap then doubles the loop time without speeding up.
- Measure after fonts load, and again on resize.
- Repeat the set enough times to fill the widest screen. Copies get `aria-hidden` and `tabIndex={-1}`.
- Fade the edges with a mask. Under reduced motion, show a static wrapped row.
- A monogram logo needs the company name beside it. A business with no logo gets its name in plain type.
- Wide gaps look calmer than dense rows. Run the second row the other way.

## Counters and live tags
- A slow count that rises during the visit feels alive. Use a curve that flattens, random gaps between steps, `sessionStorage` so it survives page changes, and tabular figures.
- **It is decoration.** Label it so no one takes it for client data, and log it as illustrative.
- A recording dot should visibly dim: opacity 1 → about 0.12 → 1 over 1.6 s with a soft ring. A drop to 0.55 was too subtle to notice.
- For a "last month" figure the owner wants to grow over time, generate it from the date with seeded noise so it never changes on reload, test the formula, and log it as **not real**.

## Chat replays
Typing dots, then messages in order, hold about 15 seconds, replay. Play only on screen. Keep it readable at 350px wide. Copy real wording from the product, or mark it as an example.

## Illustrated scenes
Useful when a service is hard to photograph or explain. Where good photos or footage exist, use those instead. On one project, small hand-coded SVG scenes explained the services better than any paragraph. Choose a drawing style that belongs to this business.

How they were built:
- One plain JavaScript module per scene with `mount(el, opts)` returning `{ destroy, seek }`; no libraries. A thin component loads it on demand.
- Shared projection, palette, figure style and line weight, so all scenes feel like one family.
- A timeline of named moments in seconds, written at the top of the file: 0.8 enters, 5.0 counted, 9.9 doors open.
- Colours and fonts from CSS variables, styles injected once with low specificity (`:where()`).
- A compact layout below about 620px: fewer labels, cards above the scene.
- `role="img"` with a label that tells the whole story.

What made them work:
- **The accent colour is the moment of value.** Grey until the service does its job, then the brand colour.
- One idea per act. A second act can follow in the same frame (a harder case, a different service).
- A little human feeling: sweat drops in the rush, relief at the end.
- **If the literal idea hides the point, change it.** If a realistic object blocks the view of the work, use one that shows it. Tell the owner you swapped it.
- **A scene is a claim.** Showing a service being performed implies the business sells it. Clear it with the owner, especially in a hero.

Build special scenes last, one helper per scene file, and check stills at several moments and at 390px. An empty first frame in a looping scene looks like a broken page in a screenshot; seek to a full moment before reporting a bug.

## Interactive backgrounds
A canvas behind the last call to action, that responds to the visitor's own pointer, can be a memorable end. Keep the text side calm, listen for the pointer on the parent section so buttons stay clickable (`pointer-events: none` on the canvas), respect device pixel ratio, and stop when off-screen.
