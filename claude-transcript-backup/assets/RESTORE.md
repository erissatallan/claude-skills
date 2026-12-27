# Restoring Claude Code sessions from this repo (for a Claude session on the new machine)

This repo backs up `~/.claude` from SOURCE_MACHINE (user SOURCE_USER, SOURCE_OS). It holds Claude Code conversation
transcripts so the owner can resume any session elsewhere, and may hold the Claude Code configuration. A scheduled job on SOURCE_MACHINE pushes it every
INTERVAL. It contains no login credentials: log in to Claude Code on the new machine yourself. Text shown as `[REDACTED...]`
was a secret removed from the backup copy; get the value from its real source.

## What is here
- `projects/<encoded-folder>/<session-id>.jsonl`: one transcript per session. `<encoded-folder>` is the folder the
  session was started from, with every character that is not a letter or digit replaced by `-`
  (example: `SOURCE_EXAMPLE_PATH` → `SOURCE_EXAMPLE_ENCODED`). A `<session-id>/` folder beside the jsonl holds its
  subagents and tool results; copy it too.
- `projects/<encoded-folder>/memory/`: auto-memory for that folder (MEMORY.md is the index).
- `history.jsonl` (prompt history), `plans/`, `file-history/` (snapshots for /rewind, by session id), `paste-cache/`.
- To find a session by name: grep transcripts for `"custom-title"`, or read each one's first user message.

## How Claude Code finds a session
`claude --resume <session-id>` (or `claude --resume` for a picker) looks in `~/.claude/projects/<encoded current
working directory>/`. The transcript must sit under the encoded name of the folder you launch `claude` from here.

## Steps
1. Clone to a scratch folder, NOT over `~/.claude` (that would clobber this machine's login and settings):
   `git clone REPO_URL ~/claude-backup`
2. Ask the owner which session(s) to resume and which local folder each should run in (usually a local clone of
   the project the session worked on; clone it first if missing).
3. Encoded name of that folder: run `pwd | sed 's/[^A-Za-z0-9]/-/g'` inside it. If `~/.claude/projects/` already has
   a folder for it, use that exact name.
4. **First check whether the transcript is split** (no `<id>.jsonl`, only `<id>.jsonl.part-*`, beside it or under
   `split/`). Claude Code cannot read parts. Join them, in name order, straight into the destination:
   `mkdir -p ~/.claude/projects/<encoded>; cat <path>/<id>.jsonl.part-* > ~/.claude/projects/<encoded>/<id>.jsonl`.
   The joined file is an ordinary transcript; the session continues in it and nothing else needs merging. Check the
   last line is complete: `tail -n 1 <file> | python3 -c 'import json,sys; json.loads(sys.stdin.read())'`.
   Other files stored as parts (tool results, history) are joined the same way.
5. Otherwise copy the session: `mkdir -p ~/.claude/projects/<encoded>; cp ~/claude-backup/projects/<old-encoded>/<id>.jsonl ~/.claude/projects/<encoded>/`
   and, if present, `cp -r ~/claude-backup/projects/<old-encoded>/<id> ~/.claude/projects/<encoded>/`.
   Optionally copy `file-history/<id>/` into `~/.claude/file-history/` and the `memory/` folder.
   Then, inside the copied `<id>/` folder, join any parts the same way.
6. From the local folder: `claude --resume <id>`.
7. Tell the resumed session it has moved: paths, background jobs, tmux windows and peer sessions from SOURCE_MACHINE
   do not exist here until it re-checks.

## Restoring the environment (if `settings.json` or `skills/` are here)
Ask the owner first, and do not overwrite files this machine already has without showing the difference.
1. Log in to Claude Code. Skills and connectors tied to the claude.ai account come back by themselves.
2. Copy into `~/.claude/`: `CLAUDE.md`, `settings*.json`, `keybindings.json`, `skills/`, `agents*/`, `commands/`,
   `output-styles/`, `rules/`, `hooks/`, `agent-memory/`, `dev-mods/` (those that exist). Then `chmod +x ~/.claude/hooks/*`.
3. Fix absolute paths from the old machine in `settings.json` and hooks (`grep -rn /Users/ /home/` in them).
4. Linked skills and local plugin marketplaces: `extras/links.json` gives each one's repo. Clone it and recreate
   the symlink (`ln -s <clone>/<folder> ~/.claude/<name>`).
5. Plugins: `settings.json` lists marketplaces and enabled plugins; run `/plugin` and install any that are missing.
6. MCP servers: `extras/mcp-servers.json`, secrets removed. Add each with `claude mcp add-json <name> '<json>'`,
   asking the owner for the values. Sign in again to servers that use OAuth.
7. Text shown as `[REDACTED...]` in any restored file must be filled in again.

## Working on this machine's sessions elsewhere, and sending them back
Only for a repo whose source machine runs `claude-backup.sh` (it pulls). A redacted mirror does not: never push to it.
Use `claude-server-session.sh` from the `claude-transcript-backup` skill. It keeps these sessions out of the new
machine's own `~/.claude`:

    git clone REPO_URL ~/claude-servers/<name>/repo
    echo user@host > ~/claude-servers/<name>/ssh-host      # optional
    cd <local project folder> && claude-server-session.sh resume <name> <session-id>

Or, with `assets/continue-server-session.md` installed as a skill, tell Claude "continue <session> from <name>".
The script forks the session (new id), runs Claude with its own config folder (log in there once), and on exit sends the fork
back under the source machine's folder name. `claude-server-session.sh sync <name>` retries a send. On the source
machine, run the backup job (or wait), then `claude --resume <new id>` in the original project folder.

## Fixing the backup job
If an issue on this repo says the job failed: read `~/.local/state/claude-backup.log`, fix the cause, run
`~/.local/bin/claude-backup.sh`, and check `git -C ~/.claude status -sb`. Never rebase, stash, reset or checkout in
`~/.claude`, and never force-push `main`. Files named `*.from-remote-*` are second copies of a session that changed on
two machines; nothing has to be done with them.

## Cautions
- Never run the same session on two machines at once: their histories diverge. Stop it on the source first.
- Do not push from this machine into the repo except through `claude-server-session.sh`.
- Transcripts can include private and client material. Keep the clone private.
