#!/usr/bin/env bash
# Commit, pull and push Claude Code conversations in $CLAUDE_DIR (whitelist in its .gitignore) to its git remote.
# Usage: claude-backup.sh                 one run (the scheduler, or claude-server-session.sh over ssh)
#        claude-backup.sh --unit-failed   called by the scheduler's failure hook: alert that the job itself died
# Env: CLAUDE_DIR (~/.claude), BACKUP_REPO (owner/name, for alerts via gh), STATE_DIR, ALERT_MB, PART_MB, GH_BIN.
# Size guard: a file over ALERT_MB (40) opens a GitHub issue once; over PART_MB (40) it is committed as parts under
# split/<path>.part-*, which `cat` joins byte-identically, so no file nears GitHub's 100 MB limit.
# Problems (merge refused, fetch or push failed, copies diverged) open one issue each and make the run exit 1.
# Safety: transcripts here are only ever created or appended to. Never rebase, stash, reset or checkout: running
# sessions append to these files. A merge is checked in memory first and refused if anything looks wrong.
set -uo pipefail
umask 077
export PATH=/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin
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

# raise <key> <title> <body>: open an issue once per key. An issue that could not be opened is retried next run.
raise() {
  grep -qxF -- "$1" "$STATE" && return 0
  if command -v "$GH" >/dev/null && "$GH" issue create -R "$REPO" -t "$2" -b "$3" >/dev/null 2>&1; then
    echo "$1" >> "$STATE"; echo "alert raised: $2"
  else echo "WARN could not raise alert: $2"; fi
}
problem() { echo "ERROR $2"; rc=1; raise "problem:$1" "Backup problem on $(hostname -s): $2" "$3"; }
# Forget a problem once it is over, so that it alerts again if it comes back.
solved() {
  grep -qxF -- "problem:$1" "$STATE" || return 0
  grep -vxF -- "problem:$1" "$STATE" > "$STATE.new"; cat "$STATE.new" > "$STATE"; rm -f "$STATE.new"; echo "solved: $1"
}

if [ "${1:-}" = --unit-failed ]; then
  if [ -e "$REPORTED" ]; then rm -f "$REPORTED"; exit 0; fi   # that run has already said what is wrong
  problem job-died "the backup job failed to run" "The scheduled job ended with an error before it could report one. Look at its log and at the scheduler's status."
  exit 0
fi
rm -f "$REPORTED"; echo "== $(now) start"

# is_prefix <a> <b>: b starts with every byte of a.
is_prefix() { head -c "$(wc -c < "$1" | tr -d ' ')" "$2" | cmp -s - "$1"; }

# Large sessions from another machine arrive only as parts. Rebuild those that are missing or behind here. An existing
# transcript is only appended to; if the two copies differ, the incoming one is saved beside it.
rebuild() {
  local first f tmp have side bad=0
  while IFS= read -r first; do
    f="${first#split/}"; f="${f%.part-aa}"
    # Parts last committed by this job were made from the file here: nothing to receive.
    case "$(git log -1 --format=%s -- "split/$f.part-*")" in "Sessions continued on"*) ;; *) continue ;; esac
    mkdir -p "$(dirname "$f")"; tmp=$(mktemp "$STATE_DIR/rebuild.XXXXXX") || { bad=1; continue; }
    if ! cat "split/$f".part-* > "$tmp"; then bad=1
    elif [ ! -e "$f" ]; then
      if cp "$tmp" "$f.incoming" && mv -n "$f.incoming" "$f"; then echo "received: $f"; else bad=1; fi
    elif is_prefix "$tmp" "$f"; then :                      # the copy here is the same or newer
    elif is_prefix "$f" "$tmp"; then
      have=$(wc -c < "$f" | tr -d ' ')
      if tail -c "+$((have + 1))" "$tmp" >> "$f"; then echo "received more of: $f"; else bad=1; fi
    else
      side="$f.from-remote-$(cksum < "$tmp" | cut -d' ' -f1)"
      if [ ! -e "$side" ]; then cp "$tmp" "$side" || bad=1; fi
      problem "diverged:$side" "a session changed on both sides: $(basename "$f")" "\`$f\` was left as it is; the other machine's copy is in \`$side\`."
    fi
    rm -f "$tmp"
  done < <(find split -type f -name '*.part-aa' 2>/dev/null)
  if [ "$bad" = 1 ]; then problem rebuild "could not rebuild a received session" "See the log. It is tried again on the next run."
  else solved rebuild; fi
}

# take_in: merge FETCH_HEAD, or say why not in $why and leave every file as it is.
M=(git -c merge.renames=false -c merge.directoryRenames=false)
take_in() {
  local base status f a b ok out
  git merge-base --is-ancestor FETCH_HEAD HEAD && return 0
  base=$(git merge-base HEAD FETCH_HEAD) || { why="the histories have no common commit"; return 1; }
  # Check in memory first: a real conflicting merge would write conflict markers into live transcripts.
  if ! "${M[@]}" merge-tree --write-tree HEAD FETCH_HEAD >/dev/null 2>&1; then
    why="the same file changed here and on the other machine"; return 1
  fi
  # The other machine may add sessions and extend them. Refuse to delete or rewrite what is here.
  while IFS=$'\t' read -r status f; do
    case "$status" in
      D) git cat-file -e "FETCH_HEAD:split/$f.part-aa" 2>/dev/null || { why="it would delete $f"; return 1; } ;;
      M) case "$f" in *.jsonl) ;; *) continue ;; esac
         a=$(mktemp "$STATE_DIR/check.XXXXXX"); b=$(mktemp "$STATE_DIR/check.XXXXXX"); ok=1
         git show "$base:$f" > "$a" && git show "FETCH_HEAD:$f" > "$b" && is_prefix "$a" "$b" || ok=0
         rm -f "$a" "$b"; [ "$ok" = 1 ] || { why="it would rewrite $f"; return 1; } ;;
    esac
  done < <(git -c core.quotePath=false diff --no-renames --name-status "$base" FETCH_HEAD -- projects)
  # git itself refuses here, before touching anything, if a file it must update has changed since the commit above.
  if ! out=$("${M[@]}" merge -q --no-edit FETCH_HEAD 2>&1); then
    echo "$out" | head -5; why="git refused the merge"; return 1
  fi
  echo "merged $(git rev-parse --short FETCH_HEAD)"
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

git add -A . || exit 1
# -f: a running session may have written to it since `git add`. With --cached, only the index changes, never the file.
for f in "${big[@]+"${big[@]}"}"; do git rm -q -f --cached --ignore-unmatch -- "$f" >/dev/null; echo "split: $f"; done
if git diff --cached --quiet; then echo "nothing to commit"
elif git commit -q -m "Backup $(date -u +%Y-%m-%dT%H:%MZ)"; then echo "committed $(git rev-parse --short HEAD)"
else echo "ERROR commit failed"; exit 1; fi

# Take in sessions continued on another machine (claude-server-session.sh), then push. Twice, in case the other
# machine pushes in between.
branch=$(git symbolic-ref --short HEAD) || exit 1
pushed=0; fetched=1
for try in 1 2; do
  if ! err=$(git fetch -q origin "$branch" 2>&1) && ! grep -q "couldn't find remote ref" <<< "$err"; then
    echo "$err" | tail -3; problem fetch "could not fetch from GitHub" "Commits are kept on the machine and pushed when it works again."; fetched=0; break
  fi
  solved fetch
  # An empty new repo has no such branch: nothing to take in.
  if [ -z "$err" ] && ! take_in; then
    problem merge "pull refused: $why" "Nothing was changed on the machine. Its backups go to the branch \`server-pending\` until this is resolved by hand."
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
if [ "$rc" = 0 ]; then solved job-died; else touch "$REPORTED"; fi
git status -sb | head -1
echo "== $(now) finished$([ "$rc" = 0 ] || echo ' WITH ERRORS')"
exit "$rc"
