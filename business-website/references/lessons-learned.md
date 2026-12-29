# What went wrong, and the rule it left

Look here when something seems off. Each entry happened, on the source project or a sibling one.

## Truth and trust
| Symptom | Cause | Fix | Rule |
|---|---|---|---|
| An impressive usage figure on the page was test data | It was read off a screen recording made on a test account | Replaced it on the page; it was still visible inside a video, which needs re-recording | Trace every figure to a real record, and look for it in media too |
| Pilot-design figures read as measured results | "Illustrative" labels were removed at the owner's request | Told the owner, kept them out of every other document | Removing a label changes the claim |
| A page explained a feature nobody had confirmed | A helper filled a gap | Removed it | Check mechanics written by helpers |
| A hosting claim sat under products hosted elsewhere | One trust block reused everywhere | Limited it on the product pages; the homepage was missed and found weeks later | A shared block carries its claims with it. Search every page for the claim |
| "For enterprises" above small local clients | Promise and proof written separately | "Businesses" | Match the promise to the proof on the same screen |
| The owner was told videos had been watched | Only captions had been read | Said so when asked | Report what you actually did |
| A feature was announced as live from an unmerged branch | Pushed was treated as live | Open the real page first | Live means seen |

## Privacy
| Symptom | Cause | Fix | Rule |
|---|---|---|---|
| "Book a demo" and number plates in a homepage video | Text checks cannot see inside video | Trimmed the end card, blurred plates, changed the poster | Contact sheet for every clip |
| Plate text still visible at the edges; a caption smeared | One blur box for the whole clip | Small boxes, exact times, stills at each boundary | Check a tenth of a second either side |
| A strategy file named a client who must not be named, in a public repo's folder | Notes sat beside the code | Reworded, excluded from git | Check visibility first; keep private notes out |
| Samples could not go to GitHub for review | The repo was public and the names were not cleared | Local branch, protected preview uploaded from the folder | Samples do not need GitHub |

## Launch and hosting
| Symptom | Cause | Fix | Rule |
|---|---|---|---|
| All videos dead right after a deploy | Git LFS was off for the project, so stubs were served | Redeployed from the local folder, turned LFS on | Prove LFS on a preview first |
| Unknown addresses broke on the preview | `cleanUrls` with a catch-all to `/index.html` | Rewrite to `/`. Better: per-page HTML, a `404.html` and no catch-all | Test a made-up address on every preview |
| `www` opened the wrong app | It was attached to another project | Moved it with permission, redirect to the main address | Check `www` and siblings at launch |
| `www` looked dead after the fix | The router remembered the old answer | Tested through a public resolver | Your network is not the internet |
| A new branch did not build | That commit had been built already | Triggered it through the API | Same commit, no new build |
| Push refused though sign-in worked | That account had no write access | Used the account the owner named | Check permissions, not greetings |
| The preview would not open for the owner | Browser signed in to a different account | Said which account, and how to share | Name the account with every preview link |

## Search
| Symptom | Cause | Fix | Rule |
|---|---|---|---|
| No icon in Google | Wide wordmark as favicon | Square set from the symbol | Square, 48px or more |
| Privacy page ranked first | Old index, identical HTML on every page | Per-page HTML, redirects, Search Console | Plan search before launch |
| Deleted concept addresses still answered 200 | The app's catch-all serves every address | Noticed late, and the owner was not told. Without the catch-all they answer 404 | Remove samples before launch, and never link to them publicly |

## Design and process
| Symptom | Cause | Fix | Rule |
|---|---|---|---|
| Soon after launch the homepage needed a new message | It sold one product, not the business | New samples led by the business | Settle this at intake, with everyone who has a say |
| The recommended direction was not chosen | Recommended proof, owner wanted warmth | Merged the best of each | Show options; the owner's eye counts |
| Same facts twice on a page | Pages written without knowing the shared blocks | Listed what each block renders | Blocks first, then pages |
| A scene hid the thing it was meant to show | The brief was followed literally | Changed the staging and said so | Serve the point, not the wording |
| A first poster looked weak | Taken from a blurred frame | Chose the moment of value | The poster is the first impression |
| Speed target missed on desktop | Lighthouse was first run after launch | Fonts, eager homepage, smaller posters | Measure before launch |
| Scores jumped 20 points between runs | Connection, not code | Ran it twice, compared response time | Do not chase noise |
| Unused videos and a dead contact endpoint shipped | Nothing looked for orphans | `site_check.py` lists them | Remove what nothing uses |
| Questions went unanswered and shipped by default | They sat in the middle of long replies | One numbered list, repeated | Ask at the end, keep asking |
| Decisions vanished between sessions | They lived only in the conversation | Files and handovers | Write it down when it is decided |
| A partner's mockup was generic but right | Judged by looks first | Took the argument, kept the look | Separate strategy from execution |
