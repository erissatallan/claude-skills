# Video, images and logos

Contents: [Rights](#rights-and-credits) · [Checking](#check-every-frame) · [Encoding](#encoding) · [Blurring](#blurring-plates-faces-and-names) · [Posters](#posters) · [Logos](#logos) · [LFS](#git-lfs) · [Caching](#caching-and-replacing)

## Rights and credits
- Ask where each clip came from. Client footage needs the client's yes; third-party footage needs a licence or written permission. Filming an hour of your own is often quicker.
- Credit on the video itself, small and always visible, plus one line in the footer. A credit shown once per loop is not read.
- Never label third-party footage as live or as client work.
- Keep a note of source file, start time, length and crop for every clip. Re-cutting without it means hunting through old folders.
- Work from the highest-quality original. A "share" copy in the same folder can be half the resolution.

## Check every frame
Before any video or poster goes public:
```bash
scripts/contact_sheet.sh clip.mp4            # one frame every 2 s
scripts/contact_sheet.sh clip.mp4 edge --from 21.8 --to 23.4 --every 0.1
```
Look for number plates, faces, names, phone numbers, addresses, account names such as "Demo" or "Test", banned words in captions, an end card from social media ("Book a demo", "Like and follow"), old brand names, burned-in place names, timestamps and figures that contradict the page. Check the poster separately: it is the largest frame most people see.

Do not call an animated explainer a "recording".

Ask whether each name and message visible in a product clip is real or made up. Publish made-up ones only once the owner confirms it, and note them in the claims register.

## Encoding
```bash
scripts/encode_video.sh source.mp4 public/media/hero --start 30 --duration 40 --poster 3 --crop 1600:900:0:0
```
- H.264, no audio, `yuv420p`, `+faststart`, capped bitrate. Capping the bitrate and shortening one busy clip took it from 18 MB to 11.
- 1080p at CRF 24 capped near 2.2 Mbit/s; 720p at CRF 26 near 1.1. Dark or calm clips can go lower.
- A 40-second hero lands near 11 MB at 1080p and 5 MB at 720p. Give phones the small one: `<source media="(max-width: 700px)" src="…-720.mp4">`, listed first.
- Trim screen recordings to the part that proves something; 576–720px wide is plenty inside a card.
- `<video autoplay muted loop playsinline poster width height>`, with a pause button. Play only on screen.
- If the owner asks for the huge original, explain the wait on mobile data and offer 1080p.

## Blurring plates, faces and names
Blur small regions for exact time windows. One big box for the whole clip leaves edges uncovered when things move and smears captions.
```bash
ffmpeg -i in.mp4 -filter_complex "[0:v]split=2[base][a];[a]crop=200:120:40:600,boxblur=9:3[A];\
[base][A]overlay=40:600:enable='between(t,12.0,12.4)'[v]" -map "[v]" -an -c:v libx264 -crf 20 -pix_fmt yuv420p out.mp4
```
- Add one crop and overlay per region and time window.
- On thin crops set the parts separately (`boxblur=luma_radius=8:luma_power=3:chroma_radius=6:chroma_power=3`): ffmpeg fails when the colour radius reaches half the crop's colour height.
- Check stills at each boundary, a tenth of a second apart, and at every camera cut.
- Blur a copy of the original, never an already-compressed web file, and keep the original out of a public repo. It stays in git history even after deletion.

## Posters
Choose a frame that shows the point, with nothing private and no awkward caption. Not frame one, not a blurred dashboard. Around 1280px wide for heroes, 480 for phone-shaped clips.

## Logos
- Get them from the company's own site first: SVG in the header, then a large transparent PNG, then their official social page. Confirm it is the right company, not a namesake.
- Make an ink version for light pages and a white version for dark ones; keep the colour original outside the public folder.
- For a logo on a solid background, derive transparency from brightness. For a white-on-colour logo, check it survives in one colour.
- Match by **visual weight**, not height. Monograms need more height, long wordmarks less.
- Never redraw someone's logo from memory. Redrawing your client's own mark as a clean vector is fine: trace, overlay on the original, compare.
- Link each to the company's site when it has one, with an accessible name. If a site is "coming soon", tell the owner.

## Git LFS
If `*.mp4` is tracked by Git LFS (see `.gitattributes`), a build that does not fetch LFS ships 130-byte text files in place of videos. It has to be switched on in the host's project settings before the first git-triggered deploy. Deploying from your own folder hides the problem, because your copy has the real files. `site_check.py` and `live_check.sh` both catch it. Details in `deploy-and-dns.md`.

## Caching and replacing
Files in `/media` keep their names when replaced, so do not cache them forever: a day with `stale-while-revalidate` is a fair balance. If something private or broken went out, rename the file so browsers fetch the new one, and purge the host's cache.
