# Design directions: samples, feedback, taste

Contents: [Why samples](#why-three-samples) · [Making them differ](#make-them-differ-in-the-bet) · [Brief](#the-shared-brief) · [Signature visual](#the-signature-visual) · [Generic tells](#tells-of-a-generic-page) · [Type, colour, space](#type-colour-space) · [Presenting](#presenting-the-samples) · [Merging](#merging-feedback) · [Someone else's mockup](#reviewing-someone-elses-mockup)

## Why three samples
Owners cannot describe the site they want, but they can point. Three real pages turned "make it world-class" into a page of precise notes in one evening. One design invites polite edits; three invite a decision. More than three splits attention.

Both rounds in the source project worked this way: three for the original look, and three again weeks later when the homepage's message changed.

## Make them differ in the bet
Three colourways of one layout is one sample. Write for each: *the first screen argues ___, so a buyer feels ___*. Examples of bets:

| Bet | First screen |
|---|---|
| Proof first | The real product, place or finished work, as large as it deserves |
| Their world | The paperwork, tools or place the customer already knows, improved |
| Brand at volume | One strong idea in type and colour, motion as the hero |
| The people | Who the customer will deal with, and how they work |
| Their structure, our look | A stakeholder's own outline, drawn in the site's identity |

These are starting points. Invent the bets from this business, and do not run the same three every time.

Useful constraints borrowed from Scrollcraft: pick page structures that exclude each other, give each page one signature move that exists nowhere else, and engineer one peak rather than three.

## The shared brief
Give every sample the same facts, body copy, asset list, allowed numbers, rights and credits, and navigation. State what is off limits (names, words, numbers). The headline and first screen are each sample's own, since that is where they argue differently. Then let each be its own design.

Practical set-up:
- First round, before an app exists: self-contained static HTML files in a `concepts/` folder, with shared scenes and logos beside them and an index page linking all of them.
- Later rounds, on a built site: real pages in the app at `/concept/a`, `/concept/b`, `/concept/c`, each owning one component file and one CSS file scoped under a root class, plus an index at `/concept`. Mark them `noindex`.
- Work on a separate branch. If the repo is public, do not push: deploy a protected preview from the local folder instead.
- Delete the concept pages before launch, and remove their emptied folders.

With parallel helpers, follow `assets/builder-brief.md`: each touches only its own files, copies a shared component's markup rather than editing it, saves screenshots to its own folder, and does not commit, deploy, or run a build that shares an output folder.

## The signature visual
Ask: *what does this customer already look at every day, and what does our work do to it?* Then draw, photograph or film that. It can be an object, a place, a material, a sound turned into a shape, or the finished product itself. Paperwork is only one answer.

In the source project the hero redrew the customer's own daily paperwork, showed where it went wrong, then showed it fixed. No stock image can compete, because it is the customer's own problem on the page. Examples:
- Garage: the job card and the phone call that says the car is ready.
- School: the report book and the note home.
- Restaurant supplier: the delivery note with handwritten corrections.
- Law firm: the marked-up clause.

Rules that kept it good:
- Every figure in the artwork must agree with every other. If a sum appears twice, it matches, and the totals add up.
- Group what belongs together. One story per row.
- One unlabelled arrow beats a caption.
- On phones, drop the least important piece rather than shrinking everything.

## Tells of a generic page
Reject these unless the business gives a reason:
- Centred headline, badge pill above it, two buttons below, product shot underneath
- Three equal cards with an icon in a tinted square, tick lists inside
- Purple or blue gradients, gradient text, glassy cards, faint grid backgrounds
- The same eyebrow label on every section, `01 / 06` counters, "scroll" cues
- Cream with brass for anything "artisan"; dark with neon mint for anything "tech"
- Invented testimonials, dashboards full of made-up numbers, "trusted by" with no one named
- Logos standing still in a grey row, a pricing table nobody asked for
- Every section fading up in the same way

Test: hide the logo. Could a stranger say what this business does and roughly where? If not, it is a template.

A quick mechanical check is `npx impeccable detect <url or folder>`. It flags real problems but also some false ones, such as "cramped padding" when padding is set with `clamp()`. Judge, do not obey.

## Type, colour, space
- **One accent colour by default**, used for the thing that matters. A playful or children's brand may want several. Check it as text: a bright brand colour often fails contrast on white, so keep a darker sibling for small text and links.
- **Read the brand kit** before picking values. The old site, the logo and the brand kit may each hold a different version of the same colour. Use the kit for the interface and leave the logo as drawn.
- **Two families at most.** Choose them for this business's voice: a serif, a sans, a slab or a hand-drawn face can each be right. If you use a mono, keep it for data.
- Tight tracking and line height near 1 on large headings; 1.5 and 45–75 characters per line on body text.
- `text-wrap: balance` on headings, `pretty` on paragraphs.
- Tabular figures for anything that counts, so widths do not jump.
- Take the palette from the owner's answers and the business's own things, not from this file. Softened whites and blacks are often easier to read than pure ones, but a warm cream page is now a cliche: use it only with a reason.
- More space above a heading than below it. Vary section rhythm.
- Real details: a slim themed scrollbar, focus rings you can see, credits small enough not to shout.
- One theme, finished. Note that some visitors' browsers force dark mode on every site; that is their setting, not a bug.

## Presenting the samples
1. **Make them easy to open.** Files work on a computer: say which one to double-click. For a phone, a link is surest (a protected preview with a share link). A file sent by message must be one self-contained page, and phone previews may show it without its scripts, so say what they might not see.
2. Link to an index page with a line on each and a link to the current site.
3. Say what each one bets on, in the same words for all.
4. Recommend one, and what you would borrow from the others.
5. List what must change before it could go live: unproven claims, illustrative numbers, a scene that implies a feature the business does not sell.
6. Say how you checked them, and what you could not check.

If the preview is behind a login, say exactly which account opens it and how to share it.

## Merging feedback
A real round had about forty points across three samples. What worked:
1. **Sort** into keep, move, change, remove, question.
2. **Build the merged page from the favourite**, pulling pieces from the others.
3. **Resolve conflicts yourself** when the owner asked you to own the design, and list them: "Hero: leads with X as you asked, but keeps the Y card because it is a small visual, not a product list."
4. **Push back with a reason** where a note would hurt: "I did not loop the credit frame, because a credit that flashes past once is not read. Each clip carries a small credit all the time."
5. **Answer questions in place**, with a recommendation.
6. **Repeat "remove everywhere" requests as a search**, not a memory. A word removed from the copy survived in a video poster, a file label and an end card.
7. Move heavy extras (second animations) to the end so they never hold up the page.

Requests are often clues. "It feels like that's all we can do" was a positioning problem, not a layout one.

## Reviewing someone else's mockup
When a partner or colleague arrives with their own version:
1. View it top to bottom before judging. If opening it means accepting an invitation or signing in as someone else, use a read-only view or ask.
2. **Separate the argument from the execution.** State where they are right first, and be specific.
3. **List what you would reject and why**, in terms of buyers: generic look, claims you cannot back, proof that does not match the promise, decisions the owner already made.
4. **Check their claims.** Mockup tools invent features, tick lists and legal suffixes.
5. Propose the merged version, ask the two or three questions that block it, and build it as one of the samples so they see their idea at its best.
