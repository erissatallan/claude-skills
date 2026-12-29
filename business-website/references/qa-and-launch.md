# Checks before showing or launching

Contents: [Order](#run-in-this-order) · [Facts](#facts) · [Words](#words) · [Looking](#looking) · [Speed](#speed) · [Accessibility](#accessibility) · [Launch day](#launch-day) · [Reporting](#reporting-to-the-owner) · [After launch](#after-launch)

## Run in this order
```bash
npm run build
python3 SKILL/scripts/site_check.py dist --src src --spa --ban demo --ban-file ~/private/never-publish.txt
node SKILL/scripts/serve_dist.mjs dist --config vercel.json --port 4173 &   # the real build, with real 404s
node SKILL/scripts/capture.mjs http://127.0.0.1:4173 --out /tmp/shots / /about /contact
```
Drop `--spa` for sites with real HTML pages. Fix errors, read every warning, then **open every image**. Stop the preview server when done.

## Facts
Open the claims register and walk the site against it:
- Each number: source, date, may it be public? Illustrative ones: does the owner know how they read?
- Each "live", "running for" or "used by": confirmed this week?
- Numbers in artwork agree with each other and with the text.
- Claims about hosting, privacy and law are limited to the product they are true for.
- Dates, spelling of client names, phone and email. Send one email to the address.
- Scenes and videos do not imply a service that is not sold.

## Words
- Banned words gone from text, code, alt text, file names, posters and video.
- No leftovers: old brand, old email, placeholder names, "lorem", TODO.
- No sentence repeated on the same page. Copy fits the product it sits under.

## Looking
At 1440 and 390 wide, and once near 1024:
- First screen: what is it, for whom, what next, in five seconds?
- Text clipped, overlapping or too long a line. Awkward single-word last lines in headings.
- Images cropped through a face or a heading. Set `object-position`, or show the whole image.
- Logos balanced. Columns aligned at the top.
- Large empty gaps between sections.
- Menu opens, closes and moves focus on a phone. Every button and link goes where it says: call, message, email.
- Videos play, pause off-screen, have good posters.
- Turn on reduced motion: does every scene still make sense?

One real phone beats any simulation. Ask the owner to open the preview on theirs, on mobile data.

If the site looks dark in one browser and there is no dark theme, that browser is forcing it. Judge in another.

## Speed
```bash
npx -y lighthouse https://site --form-factor=mobile --only-categories=performance,accessibility,seo,best-practices --view
```
- Aim for 90+ on phone for the main pages, and check desktop too.
- **Do this before launch.** We did it after, and found render-blocking fonts, a lazy-loaded homepage and oversized posters.
- The same page swung between 75 and 96 because of the test machine's connection. Run it at least twice and compare server response time before changing code. An odd one-off failure (robots.txt "could not be downloaded") is usually the same thing.
- Fix in order: blocking fonts and scripts, hero image and poster size, first-page JavaScript, everything else.

## Accessibility
One `h1`, headings in order, alt text (empty for decoration), labels on icon buttons, visible focus, a skip link, contrast of 4.5:1 for text, no information by colour alone, controls to pause moving content, a language on `<html>`.

## Launch day
Use `assets/launch-checklist.md`. In short:
1. Owner says go, for this version, today.
2. Rollback route known. Samples and test pages deleted. LFS on. Public repo searched for private terms.
3. Deploy. Confirm the commit that is live.
4. `live_check.sh https://domain /page … --media /media/hero.mp4 --redirect /old=/new --www`
5. Open the real domain in a browser: home, one inner page, a video, the main button.
6. Check that sibling sites on the same domain or account still work.

## Reporting to the owner
1. **It is live** (or not), at which address, and what you saw there.
2. What changed, in their words.
3. What you could not check.
4. What only they can do, with steps.
5. Unanswered questions, numbered, each with your recommendation and what happens by default.

## After launch
Keep one list and bring it up until it is empty: Search Console, footage to re-record, missing logos, real numbers to replace illustrative ones, legal dates, repo visibility, a second speed run, saving the look as a brand skill. Write down anything a later session needs (`assets/handover.md`).
