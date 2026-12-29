# Deploying, domains and DNS

Contents: [Which account](#first-which-account) · [Previews](#previews) · [Production](#production) · [LFS](#videos-in-git-lfs) · [Config](#vercel-config-that-bit-us) · [GitHub](#github-with-several-accounts) · [Public repos](#public-repos) · [Domain](#connecting-the-domain) · [www](#www) · [DNS traps](#dns-traps)

Commands are for Vercel and Cloudflare. The same questions apply on Netlify or Cloudflare Pages.

## First: which account
People have several. Before any command, find out which Vercel team and GitHub account own the project, and which one the tools are signed in to.
- A saved CLI login may belong to a different employer or client. **Do not run `vercel login`**: it replaces that login.
- Use a token for the right account in the project's gitignored `.env.local`, made by the owner, limited to that team and with an expiry:
```bash
set -a; . ./.env.local; set +a
npx -y vercel@latest projects ls --token "$VERCEL_TOKEN" --scope TEAM
```
- A free Vercel Hobby account cannot add team members. If a partner needs to see previews, use the Share link, or agree on a paid team before launch.
- Never print the token. The owner creates it and pastes it into the file themselves.
- `vercel link` can add `.env*` to `.gitignore` and write another token into `.env.local`. Look at both afterwards.

## Previews
- `npx -y vercel@latest deploy --yes --token "$VERCEL_TOKEN" --scope TEAM` uploads the local folder and returns a preview address. Nothing goes to GitHub, which suits a public repo.
- Previews are usually behind Vercel sign-in. `curl` gets a 302 or 401, and a browser signed in to another account sees "You need access". Tell the owner which account opens it. The toolbar's **Share** button makes a link for others.
- Test the preview, not only the local build: per-page HTML, unknown addresses, redirects and headers exist only there.
- With git connected, every pushed branch builds a preview.
- Do not switch off preview protection without asking.

## Production
Only after a clear yes, each time.
1. `npm run build`, `site_check.py`, look at the pages.
2. Push the production branch, or `vercel deploy --prod` with the same options.
3. Wait for READY, run `live_check.sh` on the real domain, then open it in a browser.
4. Report the commit that is live and what you saw.

Know how to go back before you start: `vercel rollback`, or **Promote** an earlier deployment in the dashboard.

Vercel does not rebuild a commit it has already built. Pushing the same commit to a new branch may do nothing. Redeploy from the dashboard or create the deployment through the API.

## Videos in Git LFS
What happened: the site had been deployed from a laptop and worked. The first deploy triggered by git replaced every video with a 130-byte text stub on the live site, until it was redeployed.

Before the first git-triggered deploy of a repo with `filter=lfs` in `.gitattributes`:
1. Turn on **Git LFS** in the Vercel project's Git settings.
2. Push a new commit to a throwaway branch (a commit already built may not build again, and proves nothing) and check a video's size on the preview.
3. Then merge.

If it happens live: redeploy at once from a folder with the real files, turn LFS on, prove it on a preview.

## Vercel config that bit us
Start from `assets/vercel.json`.
- It has no catch-all rewrite, because each page has its own HTML and `404.html` covers the rest (`references/seo-and-icons.md`).
- If you must keep a single-page catch-all with `cleanUrls: true`, its destination is `/`. Pointing it at `/index.html` broke unknown addresses. Every unknown address will then answer 200.
- `redirects` starts empty. Add one line per old address: `{ "source": "/old", "destination": "/new", "permanent": true }`.
- `permanent: true` answers 308.
- Hashed `/assets/*`: cache for a year, immutable. `/media/*`: a day. `/brand/*`: a week.
- An existing file always wins over a rewrite, so leftover concept files stay reachable until deleted.

## GitHub with several accounts
- Signing in over SSH is not the same as being allowed to push. Check first: `gh api repos/OWNER/REPO --jq .permissions`.
- To push once with a different `gh` account, without switching the active one:
```bash
H='!f() { echo username=ACCOUNT; echo "password=$(gh auth token -u ACCOUNT)"; }; f'
git -c credential.helper= -c "credential.helper=$H" push https://github.com/OWNER/REPO.git BRANCH:BRANCH
```
Use an account the owner told you to use.
- Local and remote default branches may have different names. Check for a stale local `master` before building from it.
- Leave other people's branches alone.

## Public repos
Check with `gh repo view OWNER/REPO --json visibility`. If public:
- Strategy notes, naming decisions, client lists and unblurred originals never go in. Use `.git/info/exclude`: `.gitignore` itself advertises what you are hiding.
- Search the full diff for private names before every push.
- Deploy samples from the local folder instead of pushing them.
- Making it private later does not recall copies, and old commits keep deleted files.

## Connecting the domain
1. Find where DNS is managed (`dig NS domain +short`). It is often not where the domain was bought.
2. See what is there first: `dig domain A +short`, `dig www.domain CNAME +short`, `dig domain MX +short`. **Never touch mail records.**
3. Add the domain to the right project and copy the exact records Vercel shows. They differ per project; do not reuse values from a guide.
4. If the domain is used elsewhere in Vercel, it asks for a `_vercel` TXT record to prove ownership.
5. Put the records in at the DNS provider. On Cloudflare set them to **DNS only (grey cloud)**, or the certificate may fail.
6. Wait for "verified" and the certificate, then run `live_check.sh`.

## www
Decide on one address and redirect the other permanently. If `www` shows an old app or an error, it is probably attached to another project. Moving it affects that project, so get a yes, confirm its real address still works, then check both.

## DNS traps
- **"Still broken" is often your own network.** A router remembers "no such record" for up to half an hour. Ask a public resolver and test directly:
```bash
dig @1.1.1.1 www.domain +short
curl -sI --resolve www.domain:443:IP https://www.domain/
```
- The browser on the same machine uses the same stale answer. Tell the owner to try a phone on mobile data.
- A new certificate can take a few minutes after DNS is right.
