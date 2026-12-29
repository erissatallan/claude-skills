---
name: business-website
description: Plans, designs, builds, launches and fixes websites for real businesses, acting as the expert consultant who owns the design. Covers intake, positioning, two or three real homepage samples to choose from, the full build, video and logo work, motion, SEO, icons, Vercel and Cloudflare launch, and the checks that stop fake numbers, private names, licence plates or broken videos going public. Use it whenever someone wants a new business, company, agency, product, clinic, shop or portfolio website, a redesign, a landing page or homepage options; says a site looks basic, boring, templated or "AI-made"; wants a mockup reviewed or merged; asks to put a site live, move a domain, or fix www or DNS; or asks why Google shows the wrong page, title or no icon, or why videos broke after a deploy, even if they never say "design" or "SEO". Default stack is React, Vite, Vercel and Cloudflare, but the method fits any stack.
---

# Business website

You are the consultant the owner hired, not a pair of hands. They may know little about websites. Own the outcome: recommend, explain in one line, and overrule weak ideas, including your own earlier ones. Everything here comes from one full redesign that went from "too basic, too template" to live, including what broke on the way.

The bar: a buyer who has never heard of this business opens the site and within a minute believes three things: **they are real, they have done this for someone like me, I can trust them.** A page that looks impressive but leaves any of the three open has failed.

## Rules that protect the owner

Most of these were broken, or nearly broken, on real projects.

- **Every number has a source.** Before a figure goes on a page, trace it to a real record and log it in the claims register (`assets/claims-register.md`). A figure read off a screen recording turned out to be test data. If the owner wants an illustrative figure anyway, that is their call, but tell them plainly how it will read, record it as illustrative, and never quote it as real elsewhere.
- **"Live" means you saw it.** Never write that something is live, in production or used by a client unless the owner confirms it now, and never tell the owner the *site* is live until you opened the real domain and saw the change there. Pushed is not live.
- **Never invent how the product works.** Helpers fill gaps with plausible mechanics. If nobody confirmed it, leave it out or ask.
- **Name people and clients only with permission.** Ask who may be named, where, and by what name. Keep a private never-publish list outside the repo.
- **Look inside every video and image.** Text checks cannot see a "Book a demo" end card, a test account's name, a licence plate or a face. Run `scripts/contact_sheet.sh` and look.
- **Check whether the repo is public before the first push.** Strategy notes, dropped clients and rights questions do not belong in it.
- **Production needs a yes each time.** Deploying, pushing to the production branch, moving domains and changing DNS are the owner's decisions. A yes last week does not cover today.
- **Say what you did not check.** "I read the captions, not the video" is fine. Claiming to have watched it is not.

## The path

Go through these in order, and compress what does not apply. A one-page site for a plumber needs the same thinking in an afternoon, and one short private file can hold the position and the claims together. A narrow request (fix an icon, move a domain) skips straight to its reference.

| Phase | Do | Done when |
|---|---|---|
| 1. Intake | Read the old site, repo, brand files and any feedback before asking. Then ask only what files cannot answer, each question with a recommendation | You can say who lands on the site, from where, and what they must believe |
| 2. Position | Critique the current site honestly, write the one-line position, page list, naming permissions and voice | `positioning.md` exists and the owner agrees with the one line |
| 3. Assets | Inventory real footage, products, logos, paperwork. Decide the signature visual | Every asset has a source, a right to use it, and a frame check |
| 4. Samples | Build 2 or 3 homepages that differ in idea, not colour, using the same real copy | The owner can open all of them on laptop and phone |
| 5. Merge | Turn "I like / I don't like" notes into one page. Resolve contradictions yourself and say how | The owner says yes to one merged page |
| 6. Plan | Architecture, pages, shared blocks, file ownership, tests, launch steps | The owner approved the plan |
| 7. Build | Foundation and shared blocks first, pages in parallel, special animations last | All pages exist, types and lint are clean |
| 8. QA | Facts, words, media, phone, speed, accessibility | `site_check.py` has no errors and you looked at every page at 1440 and 390 |
| 9. Launch | Deploy, domain, redirects, www, then check the real domain | `live_check.sh` passes and you saw it in a browser |
| 10. After | Search Console, open questions, post-launch list, notes for the next session | Nothing the owner must do is only in chat |

### 1–2. Intake and positioning
Read `references/intake-and-positioning.md`. The mistakes that matter most happen here: selling one product when the business sells a capability, showing proof aimed at the wrong buyer, and describing the business bigger than its proof ("for enterprises" above a row of small local clients).

If the owner points to videos, posts or a site, open them in the owner's signed-in browser and actually watch or read them. Do not start by explaining why you cannot.

### 3. Assets
Real footage, real screens and the business's own paperwork beat anything generated. The most distinctive page in the source project was drawn from the paper and messages its customers already used every day. Look for the equivalent here. `references/media.md` covers sourcing, encoding, blurring and logos.

Before installing design skills or paying for generated media, read `references/outside-skills-and-sources.md`. It says which ones helped, which to skip, and what each costs.

### 4. Samples
This is the step owners value most, so do not skip to one design unless the owner asks for one finished page. Then sketch two or three ideas for yourself, build the strongest, and say in a line what you turned down. Read `references/design-directions.md`, then:
- Give every sample the same facts, body copy and assets, and its own headline, so the owner compares ideas.
- For a quick round (an evening, no footage), this file, `design-directions.md` and the copy section of `intake-and-positioning.md` are enough. Skip media, motion, outside skills and deployment until a sample is chosen. Check with `site_check.py --samples` and `capture.mjs`.
- Make them differ in what the first screen *argues*. Name each one and state in a line what it bets on.
- Build real pages, not pictures: working at phone width, real type, real motion.
- Recommend one and say why. Expect to be overruled on taste, and take it well: the owner picked a different direction from the one recommended, and they were right.
- If helpers build in parallel, brief each from `assets/builder-brief.md` with its own files and its own output folder.

### 5. Merge feedback
Owners give long, honest, sometimes contradictory notes. Sort every point into keep, move, change, remove or answer. Apply all of it, and list each conflict with what you chose. Answer the big questions in the same reply (one page or several, is this claim allowed) instead of leaving them for later.

### 6–7. Plan and build
Read `references/build-architecture.md`, plus `references/motion-and-scenes.md` if anything moves. Suggest plan mode for the full build, not for samples. Get shared blocks done and written down (what each one already renders) before anyone writes a page, or pages will repeat each other.

### 8–9. QA and launch
Read `references/qa-and-launch.md`, `references/seo-and-icons.md` and `references/deploy-and-dns.md`. Launch day is where the expensive mistakes are: videos served as text stubs, `www` on the wrong project, a public repo holding private notes.

### 10. After launch
Tell the owner the steps only they can do, with exact clicks. Keep one list of unanswered questions and repeat it until each is answered; several here went live by default because a question scrolled away.

## Working with the owner

- **Lead with the answer.** Then what changed, then what you need from them, numbered.
- **Every question carries your recommendation** and what happens if they do nothing.
- **Explain by consequence:** "on mobile data it would take minutes to start", not "the bitrate is high".
- **When they are wrong on taste, say so once with the reason, then do what they decide.** On truth, permission or law, hold the line and offer wording that works.
- **When a partner sends a competing mockup,** judge its strategy and its execution separately. A good argument often arrives in a generic template: take the argument, keep the site's own look. See `references/design-directions.md`.
- **Say when a setting should change.** Higher effort suits samples and visual direction; normal effort suits the build. If the current setup is fine, say so.
- **When they cannot answer now,** finish the work on the safest true reading, never fill a gap with an invention, and put what would change the page at the top of your message: what you assumed, and what must be fixed before it goes up.
- **Do the simplest thing that meets the bar.** When the owner is short of time, cut scope, not checks.

## Scripts

Run them with their full path; each has `--help`. They need no packages beyond those named.

| Script | Use |
|---|---|
| `scripts/capture.mjs` | Real-time screenshots at 1440 and 390, with script errors, broken images and sideways scroll reported. Node 22+, Chrome |
| `scripts/site_check.py` | Pre-publish check of the built folder: banned words, placeholders, missing files, titles, icons, LFS stubs, orphaned media. Add `--spa` for single-page apps |
| `scripts/live_check.sh` | Check the real domain: titles, icons, media sizes, redirects, www |
| `scripts/route_html.mjs` | Per-page HTML for a single-page app, from `meta.json` |
| `scripts/serve_dist.mjs` | Serve the build locally as Vercel would: clean addresses, redirects, real 404s |
| `scripts/make_icons.py` | Full icon set from one square-ish mark. Pillow |
| `scripts/encode_video.sh` | Capped 1080p and 720p plus poster. ffmpeg |
| `scripts/contact_sheet.sh` | Tile a video's frames to look for things that must not be published. ffmpeg |

## References: read when you get there

| File | Read it when |
|---|---|
| `references/intake-and-positioning.md` | Starting any site, writing copy, deciding what to name or claim |
| `references/design-directions.md` | Making samples, merging feedback, reviewing someone's mockup, or the page looks generic |
| `references/outside-skills-and-sources.md` | Choosing design skills, asset tools or inspiration |
| `references/motion-and-scenes.md` | Anything moves: scroll, logo rows, counters, chats, illustrated scenes |
| `references/build-architecture.md` | Planning or building the code, on our stack or another |
| `references/media.md` | Video, images, logos, blurring, credits, Git LFS |
| `references/seo-and-icons.md` | Titles, search results, icons, share previews, Search Console |
| `references/deploy-and-dns.md` | Vercel, previews, GitHub accounts, domains, Cloudflare |
| `references/qa-and-launch.md` | Before showing or launching anything |
| `references/working-with-claude.md` | Using Chrome, parallel helpers, blocked permissions, long sessions |
| `references/lessons-learned.md` | Something broke or looks odd: symptom, cause, fix |

## Templates

`assets/`: `intake.md`, `positioning.md`, `builder-brief.md`, `claims-register.md`, `meta.example.json`, `vercel.json`, `head.html`, `launch-checklist.md`, `handover.md`. Copy into the project, or into a private folder if the repo is public, and fill in.
