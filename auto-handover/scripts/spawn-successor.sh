#!/usr/bin/env bash
# Open the successor session in a new terminal window, told to read the handover, and wait until it is really running.
# Usage: spawn-successor.sh --check <successor-name> <handover-file> <predecessor-session-id>   before writing the file
#        spawn-successor.sh <successor-name> <handover-file> <predecessor-session-id>
# The mod reads the last line: SUCCESSOR STARTED <name> pid <pid> | SUCCESSOR EXISTS: <why> | SUCCESSOR NOT STARTED: <why>
set -euo pipefail
exists() { echo "SUCCESSOR EXISTS: $1"; exit 3; }
failed() { echo "SUCCESSOR NOT STARTED: $1"; exit 1; }

# --name <session-id>: print that session's name.
if [ "${1:-}" = --name ]; then
  for f in "${CLAUDE_CONFIG_DIR:-$HOME/.claude}"/sessions/[0-9]*.json; do
    grep -qF "\"sessionId\":\"$2\"" "$f" 2>/dev/null && { sed -E 's/.*"name":"([^"]*)".*/\1/' "$f"; exit 0; }
  done
  exit 1
fi

check=; [ "${1:-}" != --check ] || { check=1; shift; }
[ $# -ge 3 ] || failed "usage: spawn-successor.sh [--check] <successor-name> <handover-file> <predecessor-session-id>"
name=$1; file=$2; pred=$3
[[ $name =~ ^[A-Za-z0-9][A-Za-z0-9\ ._-]*$ ]] || failed "use only letters, digits, spaces, dots, _ and - in the name"
conf=${CLAUDE_CONFIG_DIR:-}; home=${conf:-$HOME/.claude}

# The pid of a live session with this name. Claude Code keeps one <pid>.json for each running session.
running() {
  local f pid
  for f in "$home"/sessions/[0-9]*.json; do
    pid=$(basename "$f" .json)
    if grep -qF "\"name\":\"$name\"" "$f" 2>/dev/null && ps -o command= -p "$pid" 2>/dev/null | grep -q claude; then
      echo "$pid"; return
    fi
  done
}

# Which session holds the name: lets the same one try again after a failed start, and stops any other.
claim=$home/auto-handover/$name
owner=$(cat "$claim" 2>/dev/null || true)
pid=$(running)
[ -z "$pid" ] || exists "a session named $name is already running (pid $pid)"
if [ -n "$check" ]; then
  if [ -e "$file" ] && [ "$owner" != "$pred" ]; then exists "$file is already there, from another handover"; fi
  mkdir -p "$(dirname "$claim")"; echo "$pred" > "$claim"
  echo "OK: $name is free"; exit 0
fi
if [ -n "$owner" ] && [ "$owner" != "$pred" ]; then exists "$name was taken by the session with id $owner"; fi
[ -f "$file" ] || failed "no handover file at $file"

# Same folder, settings folder, model and permission mode as the session handing over. Never more permission.
dir=$PWD
# Sessions continued from a server are only synced from their mapped folder.
if [ -n "$conf" ] && [ -f "$(dirname "$conf")/state/map" ]; then
  mapped=$(awk -F'\t' '{print $3; exit}' "$(dirname "$conf")/state/map")
  case "$PWD/" in "$mapped"/*) dir=$mapped ;; esac
fi
flags=(); up=$$
while [ "$up" -gt 1 ]; do
  cmd=$(ps -o command= -p "$up")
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
  up=$(ps -o ppid= -p "$up" | tr -d ' ')
done

transcript=$(find "$home/projects" -maxdepth 2 -name "$pred.jsonl" 2>/dev/null | sed -n 1p)
prompt="You are $name, successor to the session with id $pred. Read $file, all of it, then the files it says to read, and carry on with its pending items without waiting for the person. You have agency: proceed as if you were your predecessor.

Keep your context small: read large files, logs and transcripts through a subagent or a script that returns only what you need, never whole.

Your predecessor stays open to answer you (find it with ListAgents, write with SendMessage) and makes no changes itself. Do these in order:
1. Ask it what arrived after the file was written, what is still in flight, and what exists only in its chat, together with anything the file leaves unclear. Wait for the answer.
2. Finish one real task from the pending items. If they all wait for the person, do the most useful check that changes nothing, and say that is what you did. Never skip an approval to get this done.
3. Have a subagent compare your predecessor's transcript (${transcript:-not found: ask your predecessor for its path}) with the handover file and this project's memory. It is large: the subagent should pull out the messages with a script. Save what is missing in the handover file or the memory, never passwords or keys.
4. Report in a few lines what you finished, what the comparison found and what waits for the person: to this project's orchestrator session if ListAgents shows one other than you and your predecessor, otherwise to the person here.
5. Only then send your predecessor a message that is exactly: HANDOVER COMPLETE
Nothing else may be in that message. It closes the old session, so do not send it while you still need answers. Then continue the work."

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
  mv "$run" "$run.command"; run=$run.command
  "${OPEN_BIN:-open}" "$run" || { rm -f "$run"; failed "could not open a Terminal window"; }
elif command -v tmux >/dev/null; then
  if tmux ls >/dev/null 2>&1; then tmux new-window -d -n "$name" "bash $run"; else tmux new-session -d -s "$name" "bash $run"; fi ||
    { rm -f "$run"; failed "tmux could not open a window"; }
else rm -f "$run"; failed "no Terminal or tmux here to open a session in"; fi

# An opened window proves nothing: wait for the session itself.
for ((i = 0; i < ${SUCCESSOR_WAIT:-60}; i++)); do
  pid=$(running)
  if [ -n "$pid" ]; then rm -f "$run"; echo "SUCCESSOR STARTED $name pid $pid"; exit 0; fi
  sleep 1
done
rm -f "$run"
failed "a window was opened, but no session named $name was running after ${SUCCESSOR_WAIT:-60} seconds"
