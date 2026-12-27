---
name: claude-transcript-backup
description: Backs up Claude Code conversation transcripts (~/.claude/projects and related session files) to a private GitHub repo on a schedule, so sessions can be resumed on another machine, and writes the restore guide a Claude session on that other machine follows. Covers finding only the user's own transcripts on a shared machine, keeping credentials and caches out, scanning for leaked secrets, choosing cron, a systemd user timer or launchd, GitHub's 50/100 MB file limits with alerts, Claude Code's 30-day transcript cleanup, and how --resume finds a session by folder. Use it when someone wants to back up, sync, archive, version or move their Claude Code sessions or conversations, push ~/.claude to git, resume a session on another computer, or set up a scheduled job for that, even if they never say "transcript".
---

# Back up Claude Code transcripts to git, on a schedule

Goal: every few hours, commit the user's Claude Code conversations to a **private** repo, so any session can be resumed
on another machine. Ask the user for the repo URL (they create it, private) and the interval (6 h is a good default; 10 minutes, the timer template's value, for a server whose sessions are
continued elsewhere).

## Ground rules
- **Credentials never go in the repo.** On Linux the login token is `~/.claude/.credentials.json`. Use a whitelist
  `.gitignore`, never a blacklist, so new files Claude Code adds later stay out by default.
- **Look before you push.** Transcripts contain everything a session saw, including secrets that were printed. Scan
  before the first push (step 3). Never print a secret while scanning.
- **Only the user's own data.** On a shared machine, back up only the user's own config folder; never read other users' homes.
- **Ask, don't assume** about anything that may belong to an employer or client (skills, plugins, memory with client
  names). The repo owner and visibility are the user's call; record their answer.

## New Linux server that should also be continuable from another machine: checklist
Do steps 1-8 below with `claude-backup.sh` (not the mirror), and make sure of each of these:
- On the server: `git`, `flock`, `gh` logged in (it opens the alert issues), a git user name and email, and an SSH key
  with **write** access to the backup repo that works without a prompt. Get this skill by cloning its repo.
- `.gitignore` from `assets/gitignore` (it needs `split/`, `CLAUDE.md` and `.github/`); branch `main`, pushed once
  with `git push -u origin main`.
- `assets/heartbeat.yml` copied to `~/.claude/.github/workflows/` and committed. `claude-backup.service`,
  `claude-backup.timer` and `claude-backup-alert.service` in `~/.config/systemd/user/`; linger enabled.
- On the other machine: clone the repo to `~/claude-servers/<name>/repo`, write `user@host` to
  `~/claude-servers/<name>/ssh-host`, and check `ssh -o BatchMode=yes user@host true`. The script, skill and 10-minute job
  (see "Continuing a server's session") are installed once and serve every server.
- Prove it with one small session: continue it there, send a message, `/exit`, then open the new session id on the
  server with `claude --resume`. The first resume of each server asks for `/login`.

## Steps
1. **Find the data.** Default config folder is `~/.claude` (or `$CLAUDE_CONFIG_DIR`). Conversations are:
   `projects/<encoded-folder>/<session-id>.jsonl` plus `projects/<encoded-folder>/<session-id>/` (subagents, tool
   results) and `projects/<encoded-folder>/memory/`. Worth keeping too: `history.jsonl` (prompt history), `plans/`,
   `file-history/` (snapshots for /rewind), `paste-cache/` (large pastes). Report sizes (`du -sh`) and the largest files.
   On a shared machine run `ls -ld /home/*` and say plainly whether anything outside the user's home is theirs.
2. **Check for an existing repo.** `git -C ~/.claude remote -v; git -C ~/.claude ls-files | cut -d/ -f1 | sort | uniq -c`.
   If one exists, check whether `.credentials.json` is in its pushed history (`git log --all -- .credentials.json`).
   If it is: tell the user to log out and in again (`/logout`, `/login`) to revoke the token; rewriting history is then
   optional. Reusing the existing repo is fine once the whitelist below is in place.
3. **Scan for secrets without printing them.** For each secret file the user keeps (e.g. a `.secrets/` folder), test
   whether its value appears in transcripts:
   `v=$(head -c 200 FILE | tr -d '\n'); grep -rlF -- "$v" projects history.jsonl paste-cache | wc -l`.
   Also grep for common shapes (`sk-ant-`, `ghp_`, `github_pat_`, `AKIA`, `BEGIN .* PRIVATE KEY`); your own command
   line will match in the current session's transcript, so ignore that hit. Report counts; the user rotates what leaked.
4. **Whitelist `.gitignore`** in `~/.claude` (template in `assets/gitignore`). Then untrack everything else without
   deleting it: `git rm -r --cached <paths>`; commit; push. Ask before including `skills/` or `plugins/`.
5. **Install the job script** (chmod 700) in `~/.local/bin/`, run it once by hand, then through the scheduler, and read
   the log. Pick one:
   - `scripts/claude-backup.sh`: `~/.claude` is itself the repo. Stages the whitelist, commits only when something
     changed, pulls sessions continued elsewhere, pushes. A file over 40 MB is committed as parts under `split/` and raises a GitHub issue once (needs `gh`
     logged in as an account that can open issues there).
   - `scripts/claude-backup-mirror.py` (needs python3): use when secrets must be **redacted**. It only reads
     `~/.claude`, writes a redacted copy into a separate clone (`BACKUP_DIR`, mode 700; needs the disk space twice),
     splits large files, and alerts with a macOS notification. Set `SECRET_GLOBS` to the user's secret files
     (e.g. `~/work/**/.env*`) so their exact values are removed too. On macOS launchd cannot read
     Desktop or Documents: run once by hand (this fills the value cache), check the scheduled run logs the same
     `known secret values` count, and run by hand again after adding secrets. The mirror also backs up the
     configuration (CLAUDE.md, settings, own skills, agents, hooks, plugin lists, MCP servers without secrets);
     symlinked skills are recorded with their repo, not copied. Steps 4 and 8 change: no
     whitelist is needed (the mirror holds only conversation data), and `RESTORE.md` goes in the clone.
6. **Schedule it** (pick what the machine has; check with `which crontab`, `systemctl --user is-system-running`):
   - Linux with systemd: user timer, units in `assets/`. `systemctl --user daemon-reload && systemctl --user enable --now claude-backup.timer`.
     Then `loginctl enable-linger $USER` so it runs while logged out and after reboots (a user can often do this for
     their own account; if refused, the admin runs it once). `Persistent=true` catches up missed runs. Install
     `assets/claude-backup-alert.service` there too: the backup service calls it when a run fails.
   - cron: `0 */6 * * * $HOME/.local/bin/claude-backup.sh >> $HOME/.local/state/claude-backup.log 2>&1`.
   - macOS: a launchd agent (use `StartCalendarInterval`, which runs a missed job on wake; `StartInterval` skips it), `assets/com.user.claude-backup.plist` in `~/Library/LaunchAgents/`, then
     `launchctl load ~/Library/LaunchAgents/com.user.claude-backup.plist`.
   The script runs with a bare environment: use full paths, and make sure the SSH key works without an agent prompt
   (`ssh -T git@github.com` from a non-interactive shell).
7. **Stop Claude Code deleting old transcripts.** It removes local transcripts older than `cleanupPeriodDays`
   (default 30) from `~/.claude/projects`. Set `"cleanupPeriodDays": 36500` in `~/.claude/settings.json` (ask first).
   Deleted ones remain in git history: `git log --diff-filter=D --name-only -- projects`.
8. **Write `RESTORE.md`** at the repo root from `assets/RESTORE.md`, filling in the source machine name and paths, and
   whitelist it. It is addressed to a Claude session on the new machine, so it must stand alone.

## Size: plain git or LFS, and large files
Transcripts only grow by appending, and git stores appended lines as small deltas, so plain git is cheap. Git LFS
stores a full copy of a file on every change: a 50 MB transcript pushed 4 times a day uses about 200 MB of LFS quota
a day. Use plain git.

GitHub warns above 50 MB and rejects above 100 MB. **Never skip a large file.** Both scripts split anything over 40 MB
into fixed 40 MB parts (`split -b 40m`); earlier parts never change as the file grows, and `cat <file>.part-*` rejoins
them byte-identically. Alert at 40 MB, long before the limit, so the user can hand the session off. A first push of
several GB must go in batches: GitHub refuses one push over 2 GB.

## How resume works (put this in RESTORE.md)
`claude --resume <id>` looks in `~/.claude/projects/<encoded cwd>/`, where the encoded name is the launch folder with
every character that is not a letter or digit replaced by `-` (`/home/a/proj` → `-home-a-proj`). On a new machine,
copy `<id>.jsonl` (and its `<id>/` folder) under the encoded name of the local folder you will launch from, then run
`claude --resume <id>` there. Never run one session on two machines at once; their histories diverge.

## Continuing a server's session on another machine
On the other machine, `scripts/claude-server-session.sh` (setup in its header). The user should not have to type
commands: install the script to `~/.local/bin/`, `assets/continue-server-session.md` to
`~/.claude/skills/continue-server-session/SKILL.md`, and on macOS `assets/com.user.claude-server-sync.plist` to
`~/Library/LaunchAgents/` (replace USER), which sends the sessions (open ones too, complete lines only) every 10 minutes and notifies after a day without
success. A session still open here does not see messages added on the server: close it before going on there. GitHub is the only
transport; `ssh` only runs the server's job, before pulling and after pushing. It does not send back
`history.jsonl`, memory or file-history. The server's `CLAUDE.md` comes along if its `.gitignore` allows it. Never point it at a redacted mirror repo.

## What the server job does unattended
`claude-backup.sh` builds merges outside the working tree and applies them as a fast-forward, so live transcripts are
never rewritten. A session changed on both sides keeps the server's file and saves the other as
`<file>.from-remote-<checksum>`. Failures exit non-zero and open one GitHub issue that closes itself. If a merge cannot
be applied, backups go to the branch `server-pending`. Each run pushes a `heartbeat` branch; put
`assets/heartbeat.yml` in the backup repo's `.github/workflows/` to be told when the machine goes silent. On Linux
install `assets/claude-backup-alert.service` beside the timer units. Keep the commit subject
`Sessions continued on <host>`: the server uses it to recognise incoming parts.

## Report to the user
What is backed up and what is excluded, the secret-scan counts, the schedule and next run time, the log path, the
alert rule, linger status, the cleanup setting, any file already split, and, if redacting, that redaction is
best-effort (patterns and known values), not proof that no secret was pushed.
