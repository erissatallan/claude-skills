# Search, icons and share previews

Contents: [Per-page HTML](#give-each-page-its-own-html) · [Titles](#titles-and-descriptions) · [Structured data](#structured-data) · [Sitemap](#sitemap-and-robots) · [Icons](#icons) · [Share image](#share-image) · [Search Console](#search-console-the-owners-part) · [Common complaints](#common-complaints)

## Give each page its own HTML
A single-page app sends the same HTML for every address and fills in the title later with JavaScript. Google may run that script late; link previews in WhatsApp, LinkedIn and Slack never do. Fix it at build time:
1. Keep all titles and descriptions in `src/config/meta.json` (`assets/meta.example.json`).
2. `"build": "tsc && vite build && node scripts/route_html.mjs --meta src/config/meta.json --dist dist"`.
3. Serve `about.html` at `/about`: on Vercel, `"cleanUrls": true`.
4. **Remove the catch-all rewrite** once every page is listed in `meta.json`. The `/404` entry becomes `404.html`, which the host sends with a real 404 status. With a catch-all, every made-up address answers 200 (a soft 404). From then on a page missing from `meta.json` is "not found" when opened directly, so add new pages there and to the sitemap.
5. Addresses made from data (`/products/:id`) need their own HTML too, or a rewrite for that prefix only: `/products/(.*)` to `/`.
6. Have the app read the same file when the visitor moves between pages, and show its own not-found page for unknown addresses.
7. Test it: `node scripts/serve_dist.mjs dist --config vercel.json`, then open each page and a made-up address. `vite preview` answers unknown addresses with the homepage, so it cannot show this. Repeat on the preview deployment.

This gives correct tags, not full page text. If search traffic matters a lot, use a stack that renders each page (Astro, Next.js).

## Titles and descriptions
- Homepage: the promise first, under 60 characters. The name is shown separately when the site name is set (below), so it need not lead.
- If people mostly search for the company by name, or the name is a common word, put it at the end when it fits: "The promise · Business".
- Other pages: "What this page is · Business".
- Under 160 characters for descriptions, different on every page, naming the offer and the place.
- When the hero's message changes, change the title too.
- Google may still rewrite a title. Say so to the owner.

## Structured data
Put JSON-LD in the homepage head (`assets/head.html`):
- `WebSite` with `name` and `url`: tells Google the site name to show above the result.
- `Organization` (or `LocalBusiness` with address and hours for a shop, clinic or restaurant): legal name, logo, email, phone, place.
Only state what is true and public. Test with Google's [Rich Results Test](https://search.google.com/test/rich-results).

## Sitemap and robots
- `sitemap.xml`: every public page, honest `lastmod`. Google ignores `priority`; it does no harm.
- `robots.txt`: allow everything, plus the sitemap address. Remove leftovers that block concept folders.
- Mark samples `noindex`.

## Icons
**A missing icon in search results usually means the favicon is a wide wordmark.** Google shows only square icons of at least 48px.
```bash
python3 scripts/make_icons.py public/brand/mark.svg public --name "Business" --bg "#FBFAF7"
```
- Use the symbol. If there is only a wordmark, take its most distinctive letter, traced as a vector.
- Look at the 16 and 48px versions at real size.
- Remove older `<link rel="icon">` lines; keep icon files at the site root.
- The printed links start with `/`, which works on a server. For a page the owner opens as a file, remove that slash so icons, fonts and images load, and put it back if the site gains sub-pages.
- Link the manifest, or delete it together with `icon-192.png` and `icon-512.png`.
- **No domain yet:** leave out the canonical, `og:url`, `og:image` and sitemap rather than guess an address, and tell the owner they come once the domain is known.
- Check with `live_check.sh`. A browser under automation may show its own tab icon.

## Share image
1200×630, a full `https://` address in `og:image`, readable at thumbnail size. A clean screenshot of the hero in its final state works. After changing it, refresh with [LinkedIn's inspector](https://www.linkedin.com/post-inspector/) or [Facebook's debugger](https://developers.facebook.com/tools/debug/).

## Search Console: the owner's part
It needs their Google account, so give exact steps:
1. Open [Search Console](https://search.google.com/search-console) and add the bare domain as a **Domain** property.
2. Copy the TXT record it shows into the domain's DNS, wait a few minutes, press Verify.
3. **Sitemaps:** submit `https://domain/sitemap.xml`.
4. **URL inspection:** paste the homepage, press **Request indexing**. Repeat for the main pages.

Results usually change within days to two weeks. Icons can take longer than titles.

For a local business add a Google Business Profile. It often matters more than the site.

## Common complaints
| Owner says | Usual cause | Fix |
|---|---|---|
| "The top result is our privacy page" | Google still holds the old site, all pages look the same to it, or nothing links the pages together | Per-page HTML; real `<a href>` links between pages, with the logo linking home; enough text on each main page to be worth showing; redirects for old addresses; request indexing. Check that listings and social profiles link to the homepage. Do not block the privacy page |
| "The title is the old one" | Not recrawled yet | Request indexing, wait |
| "It shows our name instead of the headline" | Title starts with the name | Put the headline in the title, the name in `WebSite` data |
| "No icon" | Wide, small or blocked icon | Square set at the root, then wait |
| "Old pages still show" | No redirects | Permanent redirects to the closest page |
| "Unknown addresses look fine to Google" | The app answers 200 for everything (a soft 404) | Ship `404.html` and remove the catch-all rewrite (above) |
