#!/usr/bin/env bash
# Work on another machine's Claude Code session on this one, kept apart from this machine's ~/.claude.
#
#   claude-server-session.sh resume <name> <session-id>   run from the local folder the session should work in
#   claude-server-session.sh sync   <name>                send what was done here back to that machine
#
# Setup: git clone <that machine's backup repo> ~/claude-servers/<name>/repo
#        optional: echo user@host > ~/claude-servers/<name>/ssh-host   (makes the server pull right after a sync)
# Layout: repo/ is git only; config/ is the CLAUDE_CONFIG_DIR Claude runs with. Claude never writes into repo/.
# Env: SERVERS_DIR, PART_MB (40), CLAUDE_BIN, SSH_BIN, SERVER_SCRIPT.
set -euo pipefail
export PATH="$PATH:/opt/homebrew/bin:/usr/local/bin:$HOME/.local/bin:/usr/bin:/bin"

die() { echo "claude-server-session: $*" >&2; exit 1; }
[ $# -ge 2 ] || die "usage: resume <name> <session-id> | sync <name>"
cmd=$1; base="${SERVERS_DIR:-$HOME/claude-servers}/$2"; repo="$base/repo"; conf="$base/config"; state="$base/state"
[ -d "$repo/.git" ] || die "no clone at $repo"
mkdir -p "$conf/projects" "$state/sent" "$state/origin"; touch "$state/map"; chmod 700 "$base"
# Without this, Claude Code deletes transcripts older than 30 days from config/.
[ -f "$conf/settings.json" ] || echo '{"cleanupPeriodDays": 36500}' > "$conf/settings.json"
PART_MB="${PART_MB:-40}"

sum() { cksum < "$1" | tr ' ' '-'; }

pull() {
  git -C "$repo" pull -q --rebase 2>/dev/null && return 0
  git -C "$repo" rebase --abort >/dev/null 2>&1 || true
  return 1
}

# The repo's copy of projects/<folder>/<file>, whole or in parts, written to $3. Fails if there is none.
fetch_file() {
  if [ -f "$repo/projects/$1/$2" ]; then cp "$repo/projects/$1/$2" "$3"
  elif ls "$repo/split/projects/$1/$2".part-* >/dev/null 2>&1; then cat "$repo/split/projects/$1/$2".part-* > "$3"
  else return 1; fi
}

resume() {
  local id=$1 here mac server="" f tmp fork=""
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
  [ -n "$mapped" ] || printf '%s\t%s\n' "$mac" "$server" >> "$state/map"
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
  CLAUDE_CONFIG_DIR="$conf" "${CLAUDE_BIN:-claude}" --resume "$id" $fork || echo "WARN claude exited with an error"
  sync_back
}

# Copy one file made here into the repo, under the server's folder name, unless the server changed it meanwhile.
send() { # <local file> <server folder> <path inside that folder>
  local src=$1 server=$2 rel=$3 sent="$state/sent/$2/$3" now tmp dir
  now=$(sum "$src")
  [ -f "$sent" ] && [ "$(cat "$sent")" = "$now" ] && return 0
  tmp=$(mktemp)
  if fetch_file "$server" "$rel" "$tmp" && [ "$(sum "$tmp")" != "$now" ] &&
     { [ ! -f "$sent" ] || [ "$(sum "$tmp")" != "$(cat "$sent")" ]; }; then
    echo "WARN not sent, the server has its own changes: $server/$rel (resume it to fork)"; rm -f "$tmp"; return 0
  fi
  rm -f "$tmp"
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
  pull || die "cannot pull $repo; nothing sent. Check the network or resolve it by hand"
  while IFS=$'\t' read -r mac server <&3; do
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
  if ! git -C "$repo" push -q origin HEAD 2>/dev/null; then
    pull && git -C "$repo" push -q origin HEAD || die "push failed; run sync again"
  fi
  echo "synced to GitHub"
  [ -s "$base/ssh-host" ] || return 0
  if "${SSH_BIN:-ssh}" -o BatchMode=yes -o ConnectTimeout=10 "$(cat "$base/ssh-host")" "${SERVER_SCRIPT:-.local/bin/claude-backup.sh}"; then
    echo "server has pulled"
  else echo "server not reached or its job failed; it pulls on its next run"; fi
}

case $cmd in
  resume) [ $# -eq 3 ] || die "usage: resume <name> <session-id>"; resume "$3" ;;
  sync) sync_back ;;
  *) die "unknown command $cmd" ;;
esac
