#!/usr/bin/env bash
# Open the successor session in a new terminal window, told to read the handover.
# Usage: spawn-successor.sh <successor-name> <handover-file> <predecessor-session-id>
set -euo pipefail
name=$1; file=$2; pred=$3
[ -f "$file" ] || { echo "no handover file at $file" >&2; exit 1; }

# Same folder, settings folder, model and permission mode as the session handing over. Never more permission.
dir=$PWD; conf=${CLAUDE_CONFIG_DIR:-}
# Sessions continued from a server are only synced from their mapped folder.
if [ -n "$conf" ] && [ -f "$(dirname "$conf")/state/map" ]; then
  mapped=$(awk -F'\t' '{print $3; exit}' "$(dirname "$conf")/state/map")
  case "$PWD/" in "$mapped"/*) dir=$mapped ;; esac
fi
flags=(); pid=$$
while [ "$pid" -gt 1 ]; do
  cmd=$(ps -o command= -p "$pid")
  case $cmd in
    claude\ *|*/claude\ *|claude|*/claude)
      read -ra words <<< "$cmd"
      for ((i = 1; i < ${#words[@]}; i++)); do
        case ${words[i]} in
          --model|--permission-mode) flags+=("${words[i]}" "${words[i+1]}") ;;
          --dangerously-skip-permissions) flags+=("${words[i]}") ;;
        esac
      done
      break ;;
  esac
  pid=$(ps -o ppid= -p "$pid" | tr -d ' ')
done

prompt="You are $name, successor to the session with id $pred. Read $file, all of it, then the files it says to read, and carry on with its pending items without waiting for the person. You have agency: proceed as if you were your predecessor. First ask it anything the file leaves unclear, with SendMessage (find it with ListAgents). It stays open to answer you and makes no changes itself. When you have no more questions, send it exactly: HANDOVER COMPLETE. Then tell the person in a few lines where things stand, and continue."

run=$(mktemp "${TMPDIR:-/tmp}/successor.XXXXXX")
{ echo '#!/bin/bash'
  printf 'cd %q\n' "$dir"
  [ -z "$conf" ] || printf 'export CLAUDE_CONFIG_DIR=%q\n' "$conf"
  printf 'exec %q --name %q' "${CLAUDE_BIN:-claude}" "$name"
  [ ${#flags[@]} -eq 0 ] || printf ' %q' "${flags[@]}"
  printf ' %q\n' "$prompt"
} > "$run"
chmod 700 "$run"
if [ "$(uname)" = Darwin ]; then
  mv "$run" "$run.command"; "${OPEN_BIN:-open}" "$run.command"; echo "successor $name opened in a new Terminal window"
elif command -v tmux >/dev/null; then
  if tmux ls >/dev/null 2>&1; then tmux new-window -d -n "$name" "bash $run"; else tmux new-session -d -s "$name" "bash $run"; fi
  echo "successor $name started in tmux ($name)"
else echo "no way to open a terminal here; start it with: bash $run" >&2; exit 1; fi
