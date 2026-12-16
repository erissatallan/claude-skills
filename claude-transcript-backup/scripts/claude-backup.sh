#!/usr/bin/env bash
# Commit and push Claude Code conversations in $CLAUDE_DIR (whitelist in its .gitignore) to its git remote.
# Usage: claude-backup.sh   Env: CLAUDE_DIR (default ~/.claude), BACKUP_REPO (owner/name, for size alerts via gh).
# Size guard: a file over 50 MB opens a GitHub issue once; over 95 MB it is left out so the push still succeeds.
set -uo pipefail
export PATH=/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin
CLAUDE_DIR="${CLAUDE_DIR:-$HOME/.claude}"
REPO="${BACKUP_REPO:-$(git -C "$CLAUDE_DIR" remote get-url origin | sed -E 's#.*[:/]([^/]+/[^/]+)$#\1#; s#\.git$##')}"
cd "$CLAUDE_DIR" || exit 1
echo "== $(date '+%Y-%m-%dT%H:%M:%S%z') start"
STATE="$HOME/.local/state/claude-backup-alerted"; mkdir -p "$(dirname "$STATE")"; touch "$STATE"
MB=1048576; skip=()
while IFS= read -r f; do
  sz=$(wc -c < "$f" | tr -d ' '); mb=$((sz / MB)); big=0; [ "$sz" -gt $((95 * MB)) ] && big=1
  [ "$big" = 1 ] && skip+=("$f")
  key="$f@$([ "$big" = 1 ] && echo 95 || echo 50)"
  grep -qxF "$key" "$STATE" && continue
  if [ "$big" = 1 ]; then msg="is ${mb} MB and is NO LONGER BACKED UP (GitHub rejects files over 100 MB). Hand off the session, or split the file."
  else msg="is ${mb} MB (GitHub warns above 50 MB, rejects above 100 MB). Hand this session off before it nears 100 MB."; fi
  if command -v gh >/dev/null && gh issue create -R "$REPO" -t "Backup size alert: $(basename "$f") at ${mb} MB" -b "\`$f\` $msg" >/dev/null 2>&1; then
    echo "$key" >> "$STATE"; echo "alert raised: $f ${mb} MB"
  else echo "WARN could not raise alert for $f (${mb} MB)"; fi
done < <(find projects history.jsonl plans file-history paste-cache -type f -size +50M 2>/dev/null)
git add -A . || exit 1
for f in "${skip[@]+"${skip[@]}"}"; do git reset -q -- "$f"; echo "skipped (too large): $f"; done
if git diff --cached --quiet; then echo "nothing to commit"
else git commit -q -m "Backup $(date -u +%Y-%m-%dT%H:%MZ)" && echo "committed $(git rev-parse --short HEAD)"; fi
git push -q origin HEAD 2>&1 | grep -v 'remote: warning' || true
git status -sb | head -1
echo "== $(date '+%Y-%m-%dT%H:%M:%S%z') finished"
