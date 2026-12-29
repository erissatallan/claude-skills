# Building it

Contents: [Choosing a stack](#choosing-a-stack) · [Layout](#default-layout) · [Order](#order-of-work) · [Tokens](#tokens-and-css) · [Speed](#speed-choices) · [Pages](#contact-legal-and-404) · [Clean up](#removing-the-old-site) · [Parallel pages](#building-pages-in-parallel)

## Choosing a stack
Keep what exists if it is sound; rebuild only when it blocks the result.

| Situation | Choose |
|---|---|
| Existing React + Vite site, or a small site with rich interaction | React + Vite + TypeScript. Our default. Needs `route_html.mjs` for search |
| New, mostly content, little interaction | Astro. Real HTML per page, so skip `route_html.mjs` |
| Many pages, frequent posts, server features | Next.js. Set metadata per route |
| The owner edits it themselves | WordPress, Webflow or Framer. Bring the design, copy, checks and launch steps |
| A shop | Shopify. Theme work plus the same proof and trust thinking |

The phases, checks, media, icons, DNS and Search Console steps apply to all of them. On hosted builders run `live_check.sh` and `capture.mjs` against the published address; `site_check.py` needs a built folder, so export one or skip it.

## Default layout
```
index.html                 head tags, fonts, structured data
vercel.json                cleanUrls, redirects, cache headers
scripts/route_html.mjs     per-page HTML after the build
public/brand/              logos, mark
public/media/              videos and posters
src/config/contacts.ts     email, phone, WhatsApp link, booking link: one place
src/config/sites.ts        client and partner addresses
src/config/meta.json       titles and descriptions: one place
src/components/            shared blocks, flat
src/pages/                 one file per page
src/scenes/                illustrated scenes, loaded on demand
src/styles/site.css        tokens and shared styles
src/styles/pages.css       page-specific styles
```
Read titles in the browser from the same `meta.json` the build script uses, so they never disagree.

## Order of work
1. Map the old code: routes, what each dependency is for, tests that will break.
2. Remove dead code and packages.
3. Tokens, fonts, header, footer, scroll handling, error boundary.
4. **Shared blocks, finished and listed** (what each renders, which props).
5. Pages.
6. Special animations.
7. QA, then launch.

## Tokens and CSS
Lift the approved sample's CSS instead of re-creating it in another system. The source project dropped Tailwind and its component kit because the approved page was already good plain CSS; about 700 lines covered the whole site.
- Name tokens by role (`--paper`, `--ink`, `--rule`, `--accent`, `--accent-deep`), not by colour.
- Fluid type with `clamp()`. A wrap of about 1240px, gutters of `clamp(20px, 4vw, 48px)`.
- Visible `:focus-visible` rings, a skip link, touch targets of at least 44px.
- `overflow-x: clip` on the body for bleeding artwork, plus `scroll-padding-top` for the sticky header.

## Speed choices
- **Import the homepage eagerly, lazy-load the rest.** Lazy-loading the first page adds a round trip before anything shows.
- **Fonts must not block:** preconnect, preload the stylesheet, load it with `media="print" onload="this.media='all'"`, and add a `<noscript>` copy. See `assets/head.html`.
- Posters at the size shown: 800–1280px wide, quality about 64–70. Logos no more than twice their display size.
- `preload="none"` or `metadata` on videos, play only on screen, pick 720p on phones.
- Give every image and video `width` and `height`.
- `loading="lazy"` below the first screen, never on the hero image.

After these, good phone runs scored 92–96. Results vary with the connection, so see the speed notes in `qa-and-launch.md`.

## Contact, legal and 404
- Put the contact options at the top of the contact page: call, message, email. Do not repeat them at the bottom.
- A prefilled WhatsApp link (`https://wa.me/<number>?text=<encoded>`) is a good second action where people use WhatsApp.
- If you drop a contact form, remove its endpoint too. An orphaned one kept an old private address as its fallback.
- If you keep a form, send one real test with the owner's agreement and confirm it arrives.
- Restyle privacy and terms; do not rewrite legal text without instruction. Check the date.
- A friendly 404 with links back. Name external links' destinations, and open them with `rel="noopener"`.

## Removing the old site
- Permanent redirects for every old page, including ones you merged away. The host may answer 308 instead of 301; both are fine.
- Delete concept pages, unused media, placeholder logos and packages. `site_check.py` lists media nothing refers to: it still ships and still loads the repo.
- Search the code for the old brand's words, colours and email address.

## Building pages in parallel
Works well once shared blocks exist. Give each helper whole files, a list of what shared blocks already show, the allowed facts, and the words to avoid. Then review for:
- the same block or sentence appearing twice on a page
- one product's wording on another product's page
- captions under clips and images: list the ones a helper wrote and have the owner confirm each
- mechanics nobody confirmed
- shared files edited by accident
Add a prop (`variant="short"`) rather than forking a shared block, once pages are being merged.
