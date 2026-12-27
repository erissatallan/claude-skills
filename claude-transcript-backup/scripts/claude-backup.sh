#!/usr/bin/env bash
# Commit, pull and push Claude Code conversations in $CLAUDE_DIR (whitelist in its .gitignore) to its git remote.
# Usage: claude-backup.sh                 one run (the scheduler, or claude-server-session.sh over ssh)
#        claude-backup.sh --unit-failed   called by the scheduler's failure hook: alert that the job itself died
# Env: CLAUDE_DIR (~/.claude), BACKUP_REPO (owner/name, for alerts via gh), STATE_DIR, ALERT_MB, PART_MB, GH_BIN.
# Size guard: a file over ALERT_MB (40) opens a GitHub issue once; over PART_MB (40) it is committed as parts under
# split/<path>.part-*, which `cat` joins byte-identically, so no file nears GitHub's 100 MB limit.
# Runs unattended: a session changed on both sides keeps this machine's copy in place and saves the other beside it;
# failures are retried by the scheduler, open one issue each, and that issue is closed when the problem is over.
# Each run also pushes the branch `heartbeat`, so a check that runs elsewhere can tell when this machine goes silent.
# Safety: transcripts here are only ever created or appended to. Never rebase, stash, reset or checkout: running
# sessions append to these files. Merges are built outside the working tree and applied as a fast-forward, which git
# refuses if a file it must update has just changed.
set -uo pipefail
umask 077
export PATH=/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin
# A dead connection must not hang the job: the timer starts no new run while one is stuck.
export GIT_SSH_COMMAND="ssh -o BatchMode=yes -o ConnectTimeout=20 -o ServerAliveInterval=15 -o ServerAliveCountMax=4" GIT_TERMINAL_PROMPT=0
CLAUDE_DIR="${CLAUDE_DIR:-$HOME/.claude}"; STATE_DIR="${STATE_DIR:-$HOME/.local/state}"; GH="${GH_BIN:-gh}"
mkdir -p "$STATE_DIR"; STATE="$STATE_DIR/claude-backup-alerted"; touch "$STATE"; REPORTED="$STATE_DIR/claude-backup-reported"
MB=1048576; ALERT_MB="${ALERT_MB:-40}"; PART_MB="${PART_MB:-40}"; big=(); rc=0
now() { date '+%Y-%m-%dT%H:%M:%S%z'; }

# One run at a time: the timer and a run started over ssh can coincide. (macOS has no flock; it runs unlocked.)
if [ -z "${CLAUDE_BACKUP_LOCKED:-}" ] && command -v flock >/dev/null; then
  CLAUDE_BACKUP_LOCKED=1 flock -o -w "${LOCK_WAIT:-600}" -E 75 "$STATE_DIR/claude-backup.lock" bash "$0" "$@"; r=$?
  [ "$r" = 75 ] && echo "== $(now) ERROR another run held the lock too long; gave up"
  exit "$r"
fi
cd "$CLAUDE_DIR" || exit 1
REPO="${BACKUP_REPO:-$(git remote get-url origin | sed -E 's#.*[:/]([^/]+/[^/]+)$#\1#; s#\.git$##')}"

HELP="If this stays open for a day, open Claude Code on that machine and say: fix the backup job, see ~/.claude/RESTORE.md"
known() { cut -f1 "$STATE" | grep -qxF -- "$1"; }
# raise <key> <title> <body>: open an issue once per key. An issue that could not be opened is retried next run.
unsent=""
raise() {
  local url
  known "$1" && return 0
  if command -v "$GH" >/dev/null && url=$("$GH" issue create -R "$REPO" -t "$2" -b "$3" 2>/dev/null); then
    printf '%s\t%s\n' "$1" "$url" >> "$STATE"; echo "alert raised: $2"
  else echo "WARN could not raise alert: $2"; unsent="$unsent; $2"; fi
}
problem() { echo "ERROR $2"; rc=1; raise "problem:$1" "Backup problem on $(hostname -s): $2" "$3 $HELP"; }
# Close the issue of a problem that is over, and forget it so that it alerts again if it comes back.
solved() {
  local url
  known "problem:$1" || return 0
  url=$(awk -F'\t' -v k="problem:$1" '$1==k {print $2}' "$STATE" | tail -1)
  [ -z "$url" ] || "$GH" issue close "$url" -c "Solved by itself; the backup works again." >/dev/null 2>&1 || return 0
  awk -F'\t' -v k="problem:$1" '$1!=k' "$STATE" > "$STATE.new" && cat "$STATE.new" > "$STATE"; rm -f "$STATE.new"; echo "solved: $1"
}

if [ "${1:-}" = --unit-failed ]; then
  if [ -e "$REPORTED" ]; then rm -f "$REPORTED"; exit 0; fi   # that run has already said what is wrong
  problem job-died "the backup job failed to run" "The scheduled job ended with an error before it could report one. Look at its log and at the scheduler's status."
  exit 0
fi
rm -f "$REPORTED"; echo "== $(now) start"

# Left over from a run that was cut off (power loss, kill). This job is the only git user here and holds the lock.
if [ -e .git/index.lock ] && [ -n "$(find .git/index.lock -mmin +15)" ]; then rm -f .git/index.lock; echo "removed a stale git lock"; fi
[ ! -e .git/MERGE_HEAD ] || git merge --quit
rm -f "$STATE_DIR"/claude-backup-tmp.*

# is_prefix <a> <b>: b starts with every byte of a.
is_prefix() { head -c "$(wc -c < "$1" | tr -d ' ')" "$2" | cmp -s - "$1"; }

# keep_both <file> <other copy>: leave the file as it is and save the other machine's copy beside it.
keep_both() {
  local side; side="$1.from-remote-$(cksum < "$2" | cut -d' ' -f1)"
  if [ ! -e "$side" ]; then mkdir -p "$(dirname "$side")"; cp "$2" "$side" || return 1; fi
  echo "changed on both sides, kept both: $1"
  raise "both:$side" "Changed on two machines, both copies kept: $(basename "$1")" "\`$1\` on $(hostname -s) is as it was. The other machine's copy is in \`$side\`. Nothing has to be done; to combine them, ask Claude Code on that machine."
}

# Large sessions from another machine arrive only as parts. Rebuild those that are missing or behind here. An existing
# transcript is only appended to; if the two copies differ, the incoming one is saved beside it.
rebuild() {
  local first f tmp have side bad=0
  while IFS= read -r first; do
    f="${first#split/}"; f="${f%.part-aa}"
    # Parts last committed by this job were made from the file here: nothing to receive.
    case "$(git log -1 --format=%s -- "split/$f.part-*")" in "Sessions continued on"*) ;; *) continue ;; esac
    mkdir -p "$(dirname "$f")"; tmp=$(mktemp "$STATE_DIR/claude-backup-tmp.XXXXXX") || { bad=1; continue; }
    if ! cat "split/$f".part-* > "$tmp"; then bad=1
    elif [ ! -e "$f" ]; then
      if cp "$tmp" "$f.incoming" && mv -n "$f.incoming" "$f"; then echo "received: $f"; else bad=1; fi
    elif is_prefix "$tmp" "$f"; then :                      # the copy here is the same or newer
    elif is_prefix "$f" "$tmp"; then
      have=$(wc -c < "$f" | tr -d ' ')
      if tail -c "+$((have + 1))" "$tmp" >> "$f"; then echo "received more of: $f"; else bad=1; fi
    else keep_both "$f" "$tmp" || bad=1
    fi
    rm -f "$tmp"
  done < <(find split -type f -name '*.part-aa' 2>/dev/null)
  if [ "$bad" = 1 ]; then problem rebuild "could not rebuild a received session" "See the log. It is tried again on the next run."
  else solved rebuild; fi
}

# content <commit> <file> <out>: a file as stored in a commit, whole or in parts. Fails if it is not there.
content() {
  local parts part
  if git cat-file -e "$1:$2" 2>/dev/null; then git show "$1:$2" > "$3"; return; fi
  parts=$(git ls-tree -r --name-only "$1" -- "split/$(dirname "$2")/" | grep -F -- "split/$2.part-" | sort); : > "$3"
  [ -n "$parts" ] || return 1
  while IFS= read -r part; do git show "$1:$part" >> "$3" || return 1; done <<< "$parts"
}

# take_in: build a merge of FETCH_HEAD file by file, then fast-forward to it. Sets $why if it cannot.
take_in() {
  local base f idx L R B take tree new out
  git merge-base --is-ancestor FETCH_HEAD HEAD && return 0
  why="the merge could not be built"
  base=$(git merge-base HEAD FETCH_HEAD) || { why="the histories have no common commit"; return 1; }
  idx="$STATE_DIR/claude-backup-tmp.index"; L="$STATE_DIR/claude-backup-tmp.L"; R="$STATE_DIR/claude-backup-tmp.R"; B="$STATE_DIR/claude-backup-tmp.B"
  rm -f "$idx"; GIT_INDEX_FILE="$idx" git read-tree HEAD || return 1
  while IFS= read -r f; do
    content FETCH_HEAD "$f" "$R" || { echo "ignored a deletion: $f"; continue; }
    take=0
    if ! content HEAD "$f" "$L"; then take=1
    elif is_prefix "$R" "$L"; then :                        # the copy here is the same or newer
    elif is_prefix "$L" "$R"; then take=1
    else
      case "$f" in *.jsonl) ;; *) content "$base" "$f" "$B" && cmp -s "$B" "$L" && take=1 ;; esac
      [ "$take" = 1 ] || keep_both "$f" "$R" || return 1
    fi
    [ "$take" = 1 ] || continue
    { git ls-files -s -- "$f" "split/$f.part-*" | sed -E 's/^[0-9]+ ([0-9a-f]+) [0-9]/0 \1/'
      git ls-tree -r FETCH_HEAD -- "$f" "split/$(dirname "$f")/" | awk -F'\t' -v f="$f" '$2==f || index($2, "split/" f ".part-")==1' | sed -E 's/^([0-9]+) blob/\1/'
    } | GIT_INDEX_FILE="$idx" git update-index --index-info || return 1
  done < <(git diff --no-renames --name-only "$base" FETCH_HEAD | sed -E 's#^split/(.*)\.part-[a-z]+$#\1#' | sort -u)
  tree=$(GIT_INDEX_FILE="$idx" git write-tree) && new=$(git commit-tree "$tree" -p HEAD -p FETCH_HEAD -m "Merge sessions continued elsewhere") || return 1
  rm -f "$idx" "$L" "$R" "$B"
  out=$(git merge -q --ff-only "$new" 2>&1) || { echo "$out" | head -4; why="a file was being written to"; return 1; }
  echo "merged $(git rev-parse --short FETCH_HEAD)"
}

save() {
  git add -A . || exit 1
  local f
  # -f: a running session may have written to it since `git add`. With --cached, only the index changes, never the file.
  for f in "${big[@]+"${big[@]}"}"; do git rm -q -f --cached --ignore-unmatch -- "$f" >/dev/null; done
  if git diff --cached --quiet; then echo "nothing to commit"
  elif git commit -q -m "Backup $(date -u +%Y-%m-%dT%H:%MZ)"; then echo "committed $(git rev-parse --short HEAD)"
  else echo "ERROR commit failed"; exit 1; fi
}

rebuild   # first, so that a rebuild that failed last time is not overwritten by the split below

while IFS= read -r f; do
  sz=$(wc -c < "$f" | tr -d ' '); mb=$((sz / MB))
  if [ "$sz" -gt $((PART_MB * MB)) ]; then
    big+=("$f"); d="split/$(dirname "$f")"; base="$d/$(basename "$f").part-"; mkdir -p "$d"
    rm -f "$base"*; split -b "${PART_MB}m" "$f" "$base" || exit 1
  fi
  [ "$sz" -gt $((ALERT_MB * MB)) ] || continue
  raise "$f" "Backup size alert: $(basename "$f") at ${mb} MB" "\`$f\` is ${mb} MB. It is backed up in parts; consider handing the session off."
done < <(find projects history.jsonl plans file-history paste-cache -type f -size +1M 2>/dev/null)

save

# Take in sessions continued on another machine (claude-server-session.sh), then push. Again if the other
# machine pushes, or a session writes, in between.
branch=$(git symbolic-ref --short HEAD) || exit 1
pushed=0; fetched=1
for try in 1 2 3; do
  if ! err=$(git fetch -q origin "$branch" 2>&1) && ! grep -q "couldn't find remote ref" <<< "$err"; then
    echo "$err" | tail -3; problem fetch "could not fetch from GitHub" "Commits are kept on the machine and pushed when it works again."; fetched=0; break
  fi
  solved fetch
  # An empty new repo has no such branch: nothing to take in.
  if [ -z "$err" ] && ! take_in; then
    if [ "$try" -lt 3 ]; then echo "retrying: $why"; sleep "${RETRY_WAIT:-10}"; save; continue; fi
    problem merge "pull refused: $why" "No transcript was changed. It is tried again on every run; until it works, backups go to the branch \`server-pending\`."
    if err=$(git push -q origin "HEAD:refs/heads/server-pending" 2>&1); then echo "pushed to server-pending"; pushed=1; solved push
    else echo "$err" | tail -3; fi
    break
  fi
  solved merge
  if err=$(git push -q origin "HEAD:refs/heads/$branch" 2>&1); then pushed=1; solved push; break; fi
  echo "$err" | grep -v 'remote: warning' | tail -3
done
[ "$pushed" = 1 ] || [ "$fetched" = 0 ] || problem push "could not push to GitHub" "Commits are kept on the machine and pushed when it works again."
rebuild
# A commit without files on its own branch, replaced each time. It also carries alerts that could not be opened.
if [ "$fetched" = 1 ]; then
  beat=$(git commit-tree "$(git mktree < /dev/null)" -m "$([ -z "$unsent" ] && echo ok || echo "unsent alerts$unsent")") &&
    git push -q -f origin "$beat:refs/heads/heartbeat" 2>/dev/null || echo "WARN no heartbeat pushed"
fi
if [ "$rc" = 0 ]; then solved job-died; else touch "$REPORTED"; fi
git status -sb | head -1
echo "== $(now) finished$([ "$rc" = 0 ] || echo ' WITH ERRORS')"
exit "$rc"
