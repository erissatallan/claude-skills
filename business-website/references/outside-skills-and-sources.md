# Outside skills, videos and inspiration

Everything here belongs to its authors. This file links and credits it, says what we learned using it, and copies none of it. Facts checked **29 December 2026**; stars and commands move fast, so re-check before relying on one (`gh api repos/OWNER/REPO`, then the README).

Contents: [Recommended set](#recommended-set) · [Skills in detail](#skills-in-detail) · [The two videos](#the-two-videos-that-started-this) · [Asset tools](#asset-tools) · [Inspiration](#inspiration) · [Installing safely](#installing-safely)

## Recommended set
Pick few. Overlapping design skills argue with each other and slow every edit.

| Need | Use | Note |
|---|---|---|
| Baseline taste | Anthropic `frontend-design` | Official, light, safe everywhere |
| Stop the template look | Impeccable | Install per project: it checks every interface edit |
| Direction from the business type | Taste Skill, **or** UI/UX Pro Max | One, not both |
| Motion that feels right | Emil Kowalski's skills | Best return of the lot for polish |
| Plain-sounding copy | Humanizer | After the copy is factually right |
| Keep the look afterwards | Anthropic `skill-creator` | Turn the finished design into a brand skill |
| One showpiece | Scrollcraft, Meng To, `algorithmic-art` | Only if the idea needs it |

## Skills in detail

**frontend-design** by Anthropic. [anthropics/claude-plugins-official](https://github.com/anthropics/claude-plugins-official) (Apache-2.0), also in [anthropics/skills](https://github.com/anthropics/skills) (licence per skill).
`/plugin install frontend-design@claude-plugins-official`
Pushes away from default fonts and layouts toward a deliberate direction. *Used throughout; good floor for every sample.*

**Impeccable** by Paul Bakaus. [pbakaus/impeccable](https://github.com/pbakaus/impeccable), Apache-2.0, about 133k stars.
`/plugin marketplace add pbakaus/impeccable`, then `claude plugin install impeccable@impeccable --scope local` from inside the project. Or `npx impeccable install`.
A design vocabulary with commands (polish, audit, critique and more), plus a hook that scans interface files as they are edited. `npx impeccable detect src/` scans code, and `npx impeccable detect http://localhost:5173` scans the rendered page, which also covers contrast and tiny text.
*Used, and worth it.* Keep it at local scope, since the hook runs on every edit in every project otherwise. It downloads a checked binary on first use and has a telemetry setting; see its privacy page. Some flags are false positives (`clamp()` padding).

**Taste Skill** by Leon Lin. [Leonxlnx/taste-skill](https://github.com/Leonxlnx/taste-skill), MIT, about 135k stars.
`/plugin marketplace add Leonxlnx/taste-skill`, then `claude plugin install taste-skill@taste-skill --scope local`. Or `npx skills add Leonxlnx/taste-skill --skill design-taste-frontend`. Node 22+ and Chrome.
Classifies the business, chooses type and palette to match, and has a finish gate that checks the page in a real browser. Has a redesign mode for an existing site. *Used for direction. The gate can take several rounds.*

**Emil Kowalski's skills.** [emilkowalski/skills](https://github.com/emilkowalski/skills), MIT, about 69k stars.
`/plugin marketplace add emilkowalski/skills`, then `/plugin install emil@emilkowalski`. Or `npx skills@latest add emilkowalski/skills`.
When to animate, which curve, how long, and when not to. Reach for `emil-design-eng`, `improve-animations`, `choreograph`, `fix-layout-shift`, `break-ui` and `mobile-native`.
*Used for polish.* The set was reorganised in December 2026: `animate` moved into `emil-design-eng`, and `review-animations` became `improve-animations review`. If older copies are installed, its README gives the update and remove commands. `npx skills` also brings skills you will not need here (Swift, Expo).

**Humanizer** by Siqi Chen (blader). [blader/humanizer](https://github.com/blader/humanizer), MIT.
`/plugin marketplace add blader/humanizer`, then `/plugin install humanizer@humanizer`.
Removes machine-sounding habits from prose. Run it before the owner reads the copy.

**skill-creator** by Anthropic. In [anthropics/skills](https://github.com/anthropics/skills).
Use at the end to save the site's look (tokens, type, voice, do and don't) as a small brand skill, so later pages do not drift. The source project planned this and never did it; do it while the design is fresh.

**Scrollcraft** by Nate Herk. [nateherkai/scroll-craft](https://github.com/nateherkai/scroll-craft), MIT.
`/plugin marketplace add nateherkai/scroll-craft`, then `/plugin install nateherk-design`. Node 18+, a full ffmpeg, `playwright-core` and Chrome.
Pages where scrolling is the timeline: video scrubs, sections pin, numbers build. Generated assets go through Kie.ai and cost money (`KIE_AI_API_KEY`); your own footage costs nothing. Its README says it has only been run on Windows.
*Not installed: a trust-first site for busy owners did not need a scroll film, and paid generation was declined.* Worth it for a physical product, travel, events or a portfolio. Its written ideas are useful regardless: exclusive page grammars, one signature move, one engineered peak, a check for scroll that changes nothing.

**Meng To's skills.** [MengTo/Skills](https://github.com/MengTo/Skills), MIT.
`npx skills add MengTo/Skills`. The README links single skills if you want one, not the pack.
Three.js, WebGL and GSAP recipes. One 3D moment can carry a brand; keep it off prices, forms and anything people read. *Not used.*

**UI/UX Pro Max.** [nextlevelbuilder/ui-ux-pro-max-skill](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill), MIT, about 176k stars.
`/plugin marketplace add nextlevelbuilder/ui-ux-pro-max-skill`, then `/plugin install ui-ux-pro-max@ui-ux-pro-max-skill`.
A searchable library of styles, palettes and font pairs. An alternative to Taste Skill. *Not used.*

**shadcn/ui.** [shadcn-ui/ui](https://github.com/shadcn-ui/ui), MIT. Components for app screens. For a marketing site it pulls toward the default look; use it when the site includes a real app.

**algorithmic-art** by Anthropic. `npx skills add anthropics/skills --skill algorithmic-art`. Seeded generative art in p5.js, for a business about sound, flow, data or nature. Fewer lines on phones, a pause control, a still frame for reduced motion. *Not used: abstract art is not proof.* `brand-guidelines` in the same repo applies Anthropic's own brand, so do not use it for a client.

## The two videos that started this

**"I Built The Ultimate Claude Website Design Skill (steal this)"** by [Nate Herk](https://www.youtube.com/@nateherk): [watch](https://www.youtube.com/watch?v=QUI6Ug4cHnE). Introduces Scrollcraft and rebuilds his community's site live.

What to take from it:
- **The interview is the point.** It asks what the visitor meets first and in what order, what they must believe by the end in one sentence, which real assets exist, where the page should feel calm or intense, and one thing this site does that no other does.
- **Describe feelings and the journey,** not just sections. Models respond well to "premium and trusted, not hype".
- **Feed it the existing site and brand first.** The redesign kept copy and branding and changed the experience.
- **Expect a feedback round, and be specific.** His first version, after about 30 minutes, was "a little bland" in the hero and scrolled too fast in one section. One message listing what to keep, fix and delete, section by section, did the rest.
- **Watch for confident errors.** His build invented a caption for a photo from a different event, and a link pointed to the wrong page. Check captions and links by hand.
- **Not everything has to move.** The versions he liked best were calmer.
- The build checks its own screenshots before finishing. Ours does too, with `scripts/capture.mjs`.

**"This Claude Skill Changed Web Design Forever!"** by [Create With AI](https://www.youtube.com/@CreateWithAIYT): [watch](https://www.youtube.com/watch?v=85Avki4ihNE), [written version with every prompt](https://createwithaihub.com/articles/this-claude-skill-changed-web-design-forever-i-wish-someone-showed-me-this-befor). One brief for an invented focus app, first with no skills, then adding Taste Skill, `algorithmic-art` and Meng To's 3D skills.

What to take from it:
- **Without direction, a model averages:** same gradient, same safe font, same three cards.
- **Name what you do not want** in the brief: no purple gradient, no centred everything, no row of three identical icon cards. Ask it to classify the business first.
- **Skills stack,** each doing one job: direction, atmosphere, one showpiece.
- **Keep reading areas calm.** He kept 3D away from pricing.
- **Test on a real phone.** The generative background stuttered until it drew fewer lines on small screens.
- **Turn the result into a brand skill.** His test page made with it passed 12 of 12 brand checks, against 8 without.
- Read the final comparison with care: the skills were not installed in the last folder, so that build reused earlier work.

## Asset tools
- **Your own footage and coded visuals** first. Free, true and unique.
- **Remotion** ([remotion-dev/skills](https://github.com/remotion-dev/skills), `npx skills add remotion-dev/skills`): coded product clips with crisp text. Check Remotion's licence for company use.
- **Higgsfield** ([higgsfield-ai/skills](https://github.com/higgsfield-ai/skills), MIT; `/plugin marketplace add higgsfield-ai/skills`, `/plugin install higgsfield@higgsfield`): images and video from several models, paid by credit.
- **Kie.ai**: pay-as-you-go access to image and video models, used by Scrollcraft.
- **Lenis** ([darkroomengineering/lenis](https://github.com/darkroomengineering/lenis), MIT): the smooth-scroll library behind that "expensive" glide.

Ask before spending. Never present generated people, places or dashboards as the client's own.

## Inspiration
Galleries: [Godly](https://godly.website), [Land-book](https://land-book.com), [Awwwards](https://www.awwwards.com), [SaaS Landing Page](https://saaslandingpage.com), [Mobbin](https://mobbin.com), [motionsites.ai](https://motionsites.ai) (with prompts).

Sites worth studying for one thing each:
- [Linear](https://linear.app): spacing, type and restraint.
- [Verkada](https://www.verkada.com): selling cameras to large buyers without feeling creepy.
- [Scale](https://scale.com): dense, confident proof for enterprises.
- [Harvey](https://www.harvey.ai): calm authority for conservative buyers.
- [Hebbia](https://www.hebbia.com): showing the product at work in an editorial layout.

These notes describe each site's general character; look at it today before citing it. Take principles, never a layout, artwork or copy. Better still, ask the owner for three sites they admire and work out what the common thread is.

## Installing safely
- Ask before installing. List what, where it goes, and what it costs.
- Read a plugin's hooks and scripts first: does it download binaries, call the network, run on every edit?
- Prefer `--scope local` for anything with hooks, run from inside the project folder. Run elsewhere, it attaches to the wrong project.
- Local scope writes `.claude/settings.local.json`. Keep that out of git.
- `/reload-plugins` picks up a new plugin without restarting.
