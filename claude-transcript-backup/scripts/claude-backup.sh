#!/usr/bin/env bash
# Commit, pull and push Claude Code conversations in $CLAUDE_DIR (whitelist in its .gitignore) to its git remote.
# Usage: claude-backup.sh   Env: CLAUDE_DIR (default ~/.claude), BACKUP_REPO (owner/name, for size alerts via gh).
# Size guard: a file over ALERT_MB (40) opens a GitHub issue once; over PART_MB (40) it is committed as parts under
# split/<path>.part-*, which `cat` joins byte-identically, so no file nears GitHub's 100 MB limit.
set -uo pipefail
export PATH=/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin
CLAUDE_DIR="${CLAUDE_DIR:-$HOME/.claude}"
REPO="${BACKUP_REPO:-$(git -C "$CLAUDE_DIR" remote get-url origin | sed -E 's#.*[:/]([^/]+/[^/]+)$#\1#; s#\.git$##')}"
cd "$CLAUDE_DIR" || exit 1
echo "== $(date '+%Y-%m-%dT%H:%M:%S%z') start"
STATE="$HOME/.local/state/claude-backup-alerted"; mkdir -p "$(dirname "$STATE")"; touch "$STATE"
MB=1048576; ALERT_MB="${ALERT_MB:-40}"; PART_MB="${PART_MB:-40}"; big=()
while IFS= read -r f; do
  sz=$(wc -c < "$f" | tr -d ' '); mb=$((sz / MB))
  if [ "$sz" -gt $((PART_MB * MB)) ]; then
    big+=("$f"); d="split/$(dirname "$f")"; base="$d/$(basename "$f").part-"; mkdir -p "$d"
    rm -f "$base"*; split -b "${PART_MB}m" "$f" "$base" || exit 1
  fi
  [ "$sz" -gt $((ALERT_MB * MB)) ] || continue
  grep -qxF "$f" "$STATE" && continue
  if command -v gh >/dev/null && gh issue create -R "$REPO" -t "Backup size alert: $(basename "$f") at ${mb} MB" \
      -b "\`$f\` is ${mb} MB. It is backed up in parts; consider handing the session off." >/dev/null 2>&1; then
    echo "$f" >> "$STATE"; echo "alert raised: $f ${mb} MB"
  else echo "WARN could not raise alert for $f (${mb} MB)"; fi
done < <(find projects history.jsonl plans file-history paste-cache -type f -size +1M 2>/dev/null)
git add -A . || exit 1
for f in "${big[@]+"${big[@]}"}"; do git rm -q --cached --ignore-unmatch -- "$f" >/dev/null; echo "split: $f"; done
if git diff --cached --quiet; then echo "nothing to commit"
else git commit -q -m "Backup $(date -u +%Y-%m-%dT%H:%MZ)" && echo "committed $(git rev-parse --short HEAD)"; fi
# Take in sessions continued on another machine (claude-server-session.sh). A merge, never a rebase or stash: those
# would rewrite transcripts that a running session is appending to. git refuses rather than overwrite a changed file.
branch=$(git symbolic-ref --short HEAD); rc=0
if git fetch -q origin "$branch" 2>/dev/null; then
  before=$(git rev-parse HEAD)
  if git merge -q --no-edit FETCH_HEAD; then
    # Large sessions arrive as parts: rebuild the transcript from them.
    while IFS= read -r part; do
      f="${part#split/}"; f="${f%.part-aa}"; mkdir -p "$(dirname "$f")"; cat "split/$f".part-* > "$f"; echo "received: $f"
    done < <(git log --no-merges --name-only --format= --grep='^Sessions continued on' "$before"..HEAD -- split | grep '\.part-' |
             sed -E 's/\.part-[a-z]+$/.part-aa/' | sort -u)
  else git merge --abort 2>/dev/null; echo "ERROR could not merge origin/$branch; a session changed on both sides"; rc=1; fi
fi
git push -q origin HEAD 2>&1 | grep -v 'remote: warning' || true
git status -sb | head -1
echo "== $(date '+%Y-%m-%dT%H:%M:%S%z') finished"
exit "$rc"
