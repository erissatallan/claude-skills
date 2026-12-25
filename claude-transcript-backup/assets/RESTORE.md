# Restoring Claude Code sessions from this repo (for a Claude session on the new machine)

This repo backs up `~/.claude` from SOURCE_MACHINE (user SOURCE_USER, SOURCE_OS). It holds Claude Code conversation
transcripts so the owner can resume any session elsewhere. A scheduled job on SOURCE_MACHINE pushes it every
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
4. Copy the session: `mkdir -p ~/.claude/projects/<encoded>; cp ~/claude-backup/projects/<old-encoded>/<id>.jsonl ~/.claude/projects/<encoded>/`
   and, if present, `cp -r ~/claude-backup/projects/<old-encoded>/<id> ~/.claude/projects/<encoded>/`.
   Optionally copy `file-history/<id>/` into `~/.claude/file-history/` and the `memory/` folder.
5. Large files are stored as parts named `<file>.part-*`, either beside where the file would be or under
   `split/<same path>`. Join them in name order: `cat <file>.part-* > <file>`. A transcript missing from `projects/`
   is in parts.
6. From the local folder: `claude --resume <id>`.
7. Tell the resumed session it has moved: paths, background jobs, tmux windows and peer sessions from SOURCE_MACHINE
   do not exist here until it re-checks.

## Cautions
- Never run the same session on two machines at once: their histories diverge. Stop it on the source first.
- Do not push from this machine into the repo unless the owner asks; the source machine's job pushes to it.
- Transcripts can include private and client material. Keep the clone private.
