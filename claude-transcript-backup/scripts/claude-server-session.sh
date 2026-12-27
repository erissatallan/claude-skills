#!/usr/bin/env bash
# Work on another machine's Claude Code session on this one, kept apart from this machine's ~/.claude.
#
#   claude-server-session.sh resume <name> <session-id>   run from the local folder the session should work in
#   claude-server-session.sh sync   <name>                send what was done here back to that machine
#   claude-server-session.sh open   <name> <session name or id> [folder]   find it and resume it in a new Terminal
#   claude-server-session.sh list   <name> [text]         sessions, newest first
#   claude-server-session.sh retry                        for a scheduler: sync every name, notify if stuck for a day
#
# Setup: git clone <that machine's backup repo> ~/claude-servers/<name>/repo
#        optional: echo user@host > ~/claude-servers/<name>/ssh-host   (makes the server pull right after a sync)
# Layout: repo/ is git only; config/ is the CLAUDE_CONFIG_DIR Claude runs with. Claude never writes into repo/.
# Env: SERVERS_DIR, PART_MB (40), CLAUDE_BIN, SSH_BIN, SERVER_SCRIPT, NET_LIMIT (600 s), LOCK_WAIT (900 s).
set -euo pipefail
self="$(cd "$(dirname "$0")" && pwd -P)/$(basename "$0")"
export PATH="$PATH:/opt/homebrew/bin:/usr/local/bin:$HOME/.local/bin:/usr/bin:/bin"

die() { echo "claude-server-session: $*" >&2; exit 1; }
# A dead connection must never hang a run: the scheduler starts no new one while it does.
SSH_OPTS=(-o BatchMode=yes -o ConnectTimeout=20 -o ServerAliveInterval=15 -o ServerAliveCountMax=4)
export GIT_SSH_COMMAND="ssh ${SSH_OPTS[*]}" GIT_TERMINAL_PROMPT=0
# Hard limit for anything on the network (macOS has no `timeout`). It does not hand the lock (fd 9) to the command.
bounded() { perl -e 'alarm shift; exec @ARGV or exit 127' "${NET_LIMIT:-600}" "$@" 9>&-; }
notify() {
  echo "ALERT $1"
  [ "$(uname)" != Darwin ] || [ -n "${NO_NOTIFY:-}" ] ||
    osascript -e 'on run a' -e 'display notification (item 1 of a) with title "Claude server sessions"' -e 'end run' "$1" >/dev/null 2>&1 || true
}

# Every configured server. A failure is retried on the next call; after a day of failing, say so once a day.
if [ "${1:-}" = retry ]; then
  for d in "${SERVERS_DIR:-$HOME/claude-servers}"/*/; do
    [ -d "$d/repo/.git" ] || continue
    name=$(basename "$d"); since="$d/state/failing-since"; told="$d/state/told"
    if QUIET_SERVER=1 bash "$0" sync "$name"; then rm -f "$since" "$told"; continue; fi
    [ -f "$since" ] || date +%s > "$since"
    if [ $(($(date +%s) - $(cat "$since"))) -ge 86400 ] && [ -z "$(find "$told" -mmin -1440 2>/dev/null)" ]; then
      notify "Work for $name has not been sent for a day. Open Claude Code and say: fix the $name session sync."; touch "$told"
    fi
  done
  exit 0
fi
[ $# -ge 2 ] || die "usage: resume <name> <session-id> | sync <name> | open <name> <session> [folder] | list <name> | retry"
cmd=$1; base="${SERVERS_DIR:-$HOME/claude-servers}/$2"; repo="$base/repo"; conf="$base/config"; state="$base/state"
[ -d "$repo/.git" ] || die "no clone at $repo"
mkdir -p "$conf/projects" "$state/sent" "$state/origin"; touch "$state/map"; chmod 700 "$base"
# Without this, Claude Code deletes transcripts older than 30 days from config/.
[ -f "$conf/settings.json" ] || echo '{"cleanupPeriodDays": 36500}' > "$conf/settings.json"
PART_MB="${PART_MB:-40}"

sum() { cksum < "$1" | tr ' ' '-'; }

# One git user of repo/ at a time: the scheduled sync, the sync on exit and `open` can overlap. A kernel lock on fd 9:
# it goes away with the process that holds it, so a killed run leaves nothing to clear.
lock() {
  exec 9>> "$state/lock"
  perl -MFcntl=:flock -e 'open(F, ">&=", 9) or exit 1; for (0 .. $ARGV[0]) { exit 0 if flock(F, LOCK_EX | LOCK_NB); sleep 1 } exit 1' "${LOCK_WAIT:-900}" ||
    die "another sync has held $state/lock for too long"
}
unlock() { exec 9>&-; }

# Run the server's backup job now, so that it commits its newest lines or takes in ours.
server_job() {
  [ -s "$base/ssh-host" ] || return 0
  local r=0
  bounded "${SSH_BIN:-ssh}" "${SSH_OPTS[@]}" "$(cat "$base/ssh-host")" "${SERVER_SCRIPT:-.local/bin/claude-backup.sh}" > "$state/server-job.log" 2>&1 || r=$?
  case $r in
    0) echo "server is up to date" ;;
    255|142) echo "server not reached; it pulls on its next run" ;;
    *) echo "WARN server reported a problem (exit $r), see $state/server-job.log" ;;
  esac
}

# The server falls back to the branch server-pending when it cannot merge: it may hold newer copies than main.
pending() { git -C "$repo" rev-parse -q --verify origin/server-pending >/dev/null && [ -n "$(git -C "$repo" rev-list -n 1 HEAD..origin/server-pending)" ]; }

pull() {
  bounded git -C "$repo" fetch -q --prune origin 2>/dev/null || return 1
  bounded git -C "$repo" pull -q --rebase 2>/dev/null && return 0
  git -C "$repo" rebase --abort >/dev/null 2>&1 || true
  return 1
}

# The repo's copy of projects/<folder>/<file>, whole or in parts, written to $3. Fails if there is none.
fetch_file() {
  main_file "$@" || return 1
  pending || return 0
  local alt; alt=$(mktemp)
  # Take the server-pending copy only if it continues the one on main.
  if git -C "$repo" show "origin/server-pending:projects/$1/$2" > "$alt" 2>/dev/null &&
     [ "$(wc -c < "$alt")" -gt "$(wc -c < "$3")" ] && head -c "$(wc -c < "$3" | tr -d ' ')" "$alt" | cmp -s - "$3"; then
    cp "$alt" "$3"; echo "NOTE using the newer copy of $2 from server-pending (the server could not merge)"
  fi
  rm -f "$alt"
}
main_file() {
  if [ -f "$repo/projects/$1/$2" ]; then cp "$repo/projects/$1/$2" "$3"
  elif ls "$repo/split/projects/$1/$2".part-* >/dev/null 2>&1; then cat "$repo/split/projects/$1/$2".part-* > "$3"
  else return 1; fi
}

resume() {
  local id=$1 here mac server="" f tmp fork=""
  server_job
  lock
  pull || echo "WARN could not pull; using the copy already here"
  here=$(pwd -P); mac=$(printf '%s' "$here" | sed 's/[^A-Za-z0-9]/-/g')
  for f in "$repo"/projects/*/"$id".jsonl "$repo"/split/projects/*/"$id".jsonl.part-aa; do
    [ -f "$f" ] && server=$(basename "$(dirname "$f")")
  done
  # A session started here may not have been synced yet.
  [ -n "$server" ] || server=$(awk -F'\t' -v m="$mac" '$1==m {print $2}' "$state/map")
  [ -n "$server" ] || die "session $id is not in $repo"
  local mapped; mapped=$(awk -F'\t' -v m="$mac" '$1==m {print $2}' "$state/map")
  [ -z "$mapped" ] || [ "$mapped" = "$server" ] || die "this folder already holds sessions from $mapped; use another folder"
  [ -n "$mapped" ] || printf '%s\t%s\t%s\n' "$mac" "$server" "$here" >> "$state/map"
  mkdir -p "$conf/projects/$mac" "$state/sent/$server"
  local mine="$conf/projects/$mac/$id.jsonl" sent="$state/sent/$server/$id.jsonl"
  tmp=$(mktemp)
  if [ -f "$sent" ] || { [ -f "$mine" ] && [ ! -f "$state/origin/$id" ]; }; then
    # Started here. Take the server's newer version only if this copy has not moved since it was sent.
    if fetch_file "$server" "$id.jsonl" "$tmp" && [ -f "$sent" ] && [ "$(sum "$tmp")" != "$(cat "$sent")" ]; then
      if [ ! -f "$mine" ] || [ "$(sum "$mine")" = "$(cat "$sent")" ]; then cp "$tmp" "$mine"; sum "$mine" > "$sent"
      else echo "WARN $id changed both here and on the server; forking the local copy"; fork=--fork-session; fi
    fi
  else
    # The server's own session: bring in its latest copy and fork, so its file is never overwritten.
    fetch_file "$server" "$id.jsonl" "$mine" || die "cannot read $id"
    : > "$state/origin/$id"; fork=--fork-session
    if [ -d "$repo/projects/$server/$id" ]; then cp -R "$repo/projects/$server/$id" "$conf/projects/$mac/"; fi
  fi
  rm -f "$tmp"
  # The server's own instructions, if its backup has them. Its copy wins: edit it on the server.
  [ ! -f "$repo/CLAUDE.md" ] || cp "$repo/CLAUDE.md" "$conf/CLAUDE.md"
  # The project's memory notes come along, refreshed each time. A note edited here is left alone and not sent back.
  if [ -d "$repo/projects/$server/memory" ]; then
    local note from to seen
    while IFS= read -r note <&3; do
      from="$repo/projects/$server/memory/$note"; to="$conf/projects/$mac/memory/$note"; seen="$state/memory/$mac/$note"
      [ ! -f "$to" ] || { [ -f "$seen" ] && [ "$(sum "$to")" = "$(cat "$seen")" ]; } || continue
      mkdir -p "$(dirname "$to")" "$(dirname "$seen")"; cp "$from" "$to"; sum "$to" > "$seen"
    done 3< <(cd "$repo/projects/$server/memory" && find . -type f)
  fi
  unlock
  CLAUDE_CONFIG_DIR="$conf" "${CLAUDE_BIN:-claude}" --resume "$id" $fork || echo "WARN claude exited with an error"
  sync_back
}

# Copy one file made here into the repo, under the server's folder name, unless the server changed it meanwhile.
send() { # <local file> <server folder> <path inside that folder>
  local src=$1 server=$2 rel=$3 sent="$state/sent/$2/$3" now tmp dir
  # Work from a snapshot: an open session keeps writing. A transcript is cut after its last complete line.
  cp "$src" "$state/snapshot"; src="$state/snapshot"
  case $rel in *.jsonl) perl -0777 -e 'open(F, "+<", $ARGV[0]) or exit 1; binmode F; $d = <F>; truncate(F, rindex($d, "\n") + 1) or exit 1' "$src"; [ -s "$src" ] || return 0 ;; esac
  now=$(sum "$src")
  [ -f "$sent" ] && [ "$(cat "$sent")" = "$now" ] && return 0
  tmp=$(mktemp)
  if fetch_file "$server" "$rel" "$tmp" && [ "$(sum "$tmp")" != "$now" ] &&
     { [ ! -f "$sent" ] || [ "$(sum "$tmp")" != "$(cat "$sent")" ]; }; then
    echo "WARN not sent, the server has its own changes: $server/$rel (resume it to fork)"; rm -f "$tmp"
    [ -f "$sent.warned" ] || { mkdir -p "$(dirname "$sent")"; : > "$sent.warned"; notify "A session changed both here and on the server. Both are kept: continue it again to fork the copy on this Mac."; }
    return 0
  fi
  case $rel in *.jsonl)
    if fetch_file "$server" "$rel" "$tmp" && [ "$(wc -c < "$src")" -le "$(wc -c < "$tmp")" ]; then rm -f "$tmp"; return 0; fi ;;
  esac
  rm -f "$tmp" "$sent.warned"
  dir=$(dirname "projects/$server/$rel"); mkdir -p "$repo/$dir" "$(dirname "$sent")"
  if [ "$(wc -c < "$src")" -gt $((PART_MB * 1048576)) ]; then
    mkdir -p "$repo/split/$dir"; rm -f "$repo/split/projects/$server/$rel".part-*
    split -b "${PART_MB}m" "$src" "$repo/split/projects/$server/$rel.part-"
    git -C "$repo" rm -q --cached --ignore-unmatch -- "projects/$server/$rel" >/dev/null; rm -f "$repo/projects/$server/$rel"
    git -C "$repo" add -f -A -- "split/$dir"
  else
    cp "$src" "$repo/projects/$server/$rel"; git -C "$repo" add -f -- "projects/$server/$rel"
  fi
  echo "$now" > "$sent"
}

sync_back() {
  local mac server f id rel
  # Have the server commit its newest lines first. The scheduled sync does this only after a failed attempt.
  [ -n "${QUIET_SERVER:-}" ] && [ ! -f "$state/failing-since" ] || server_job
  lock
  pull || die "cannot pull $repo; nothing sent. Check the network or resolve it by hand"
  while IFS=$'\t' read -r mac server _ <&3; do
    for f in "$conf/projects/$mac"/*.jsonl; do
      [ -f "$f" ] || continue
      id=$(basename "$f" .jsonl)
      [ -f "$state/origin/$id" ] && continue
      send "$f" "$server" "$id.jsonl"
      [ -d "$conf/projects/$mac/$id" ] || continue
      while IFS= read -r rel <&4; do send "$conf/projects/$mac/$rel" "$server" "$rel"
      done 4< <(cd "$conf/projects/$mac" && find "$id" -type f)
    done
  done 3< "$state/map"
  git -C "$repo" diff --cached --quiet || git -C "$repo" commit -q -m "Sessions continued on $(hostname -s)"
  if ! bounded git -C "$repo" push -q origin HEAD 2>/dev/null; then
    pull && bounded git -C "$repo" push -q origin HEAD || die "push failed; run sync again"
  fi
  echo "synced to GitHub"
  unlock
  # The scheduled retry only calls the server when there is something it has not taken in yet.
  local head; head=$(git -C "$repo" rev-parse HEAD)
  [ -z "${QUIET_SERVER:-}" ] || [ "$(cat "$state/told-server" 2>/dev/null)" != "$head" ] || return 0
  server_job
  ! grep -q ' finished$' "$state/server-job.log" 2>/dev/null || git -C "$repo" rev-parse HEAD > "$state/told-server"
}

# id, title, server folder, last message date; newest first. Looks at the backup and at what was continued here.
sessions() {
  python3 -I - "$repo" "$conf" "$state/map" "${1:-}" <<'PY'
import glob, json, os, re, sys
repo, conf, mapfile, text = sys.argv[1:5]
folders = dict(l.rstrip("\n").split("\t")[:2] for l in open(mapfile) if "\t" in l)
found = {}
def add(path, folder, sid):
    title, last = None, ""
    for line in open(path, errors="replace"):
        if '"customTitle"' in line:
            try: title = json.loads(line).get("customTitle") or title
            except ValueError: pass
        for stamp in re.findall(r'"timestamp":"([0-9T:.-]+)', line):
            last = max(last, stamp)
    old = found.get(sid)
    if not old or last >= old[2]:
        found[sid] = (title or (old[0] if old else "(unnamed)"), folder, last)
for p in glob.glob(repo + "/projects/*/*.jsonl") + glob.glob(repo + "/split/projects/*/*.jsonl.part-*"):
    add(p, os.path.basename(os.path.dirname(p)), os.path.basename(p).split(".jsonl")[0])
for p in glob.glob(conf + "/projects/*/*.jsonl"):
    mac = os.path.basename(os.path.dirname(p))
    if mac in folders: add(p, folders[mac], os.path.basename(p)[:-6])
rows = sorted(((v[2], sid, v[0], v[1]) for sid, v in found.items()), reverse=True)
t = text.lower()
exact = [r for r in rows if t in (r[1].lower(), r[2].lower())]
for last, sid, title, folder in exact or [r for r in rows if t in r[2].lower()]:
    print(sid, title, folder, last[:10], sep="\t")
PY
}

# Find a session by name or id and resume it in a new Terminal window, in the folder for its project.
open_session() {
  local row id title server dir d suffix best="" script
  server_job
  lock
  pull || echo "WARN could not pull; using the copy already here"
  unlock
  row=$(sessions "$1" | head -1); [ -n "$row" ] || die "no session matches '$1'; try: list $(basename "$base")"
  IFS=$'\t' read -r id title server _ <<< "$row"
  dir=${2:-}
  # The folder used before for this project; else the work/ folder whose name ends the server's folder name.
  [ -n "$dir" ] || dir=$(awk -F'\t' -v s="$server" '$2==s {print $3; exit}' "$state/map")
  if [ -z "$dir" ] || [ ! -d "$dir" ]; then
    for d in "$base"/work/*/; do
      [ -d "$d" ] || continue
      suffix=$(basename "$d")
      case "$server" in *-"$suffix") [ ${#suffix} -le ${#best} ] || { best=$suffix; dir=${d%/}; } ;; esac
    done
    [ -n "$best" ] || dir="$base/work/${server#-}"
    mkdir -p "$dir"
  fi
  script="$state/open.command"
  { echo '#!/bin/bash'; printf 'cd %q && exec %q %q resume %q %q\n' "$dir" bash "$self" "$(basename "$base")" "$id"; } > "$script"
  chmod 700 "$script"
  echo "opening '$title' ($id) in $dir"
  "${OPEN_BIN:-open}" "$script"
}

case $cmd in
  resume) [ $# -eq 3 ] || die "usage: resume <name> <session-id>"; resume "$3" ;;
  sync) sync_back ;;
  open) [ $# -ge 3 ] || die "usage: open <name> <session name or id> [folder]"; open_session "$3" "${4:-}" ;;
  list) lock; pull || echo "WARN could not pull; using the copy already here"; unlock; sessions "${3:-}" ;;
  *) die "unknown command $cmd" ;;
esac
