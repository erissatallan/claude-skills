---
name: continue-server-session
description: Continue a Claude Code session that lives on one of the user's servers, on this machine, and keep the send-back working. Use whenever the user says "continue <session> from <server>", "resume <session> from <machine>", "pick up <session> from the server", "what sessions are on <server>", or "fix the <server> session sync".
---

# Continue a server's session here

Servers are folders in `~/claude-servers/` (match the machine name the user says against the folder names, ignoring punctuation).

- **Continue:** run `~/.local/bin/claude-server-session.sh open <server> "<session name>"`. It opens a new Terminal
  window with the session; do not try to resume it inside this conversation. Tell the user which session opened, in
  which folder, and any NOTE or WARN line. The first time, that window asks them to log in (`/login`).
  Closing the session (`/exit`) sends the work back.
- **Not found or unclear:** `~/.local/bin/claude-server-session.sh list <server> "<text>"` and ask which one.
- **Project code:** if the session needs the project's files and its folder is empty, offer to clone the project into
  it, or pass the folder as a third argument to `open`.
- **Fix the sync:** run `~/.local/bin/claude-server-session.sh sync <server>`, read the error, fix it. Log of the scheduled
  retry: `~/.local/state/claude-server-sync.log`. Never force-push or rewrite `main` of a backup repo.
