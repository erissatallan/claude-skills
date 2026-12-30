#!/usr/bin/env bash
# Install or update the saver for this user (Linux with tmux and systemd). SCREENS_DIR and EVERY (seconds) can be set.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd); every=${EVERY:-60}; dir=${SCREENS_DIR:-$HOME/.local/state/tmux-screens}
command -v tmux >/dev/null && command -v systemctl >/dev/null || { echo "This needs tmux and systemd."; exit 1; }
install -D -m 755 "$here/save_screens.py" "$HOME/.local/bin/save-screens.py"
u=$HOME/.config/systemd/user; mkdir -p "$u"
printf '[Unit]\nDescription=Save the text shown in the tmux windows\n[Service]\nType=oneshot\nEnvironment="SCREENS_DIR=%s"\nExecStart=/usr/bin/python3 %%h/.local/bin/save-screens.py save\nLogLevelMax=warning\n' "$dir" > "$u/save-screens.service"
printf '[Unit]\nDescription=Save the tmux windows every %s seconds\n[Timer]\nOnActiveSec=5\nOnUnitActiveSec=%s\nAccuracySec=1\n[Install]\nWantedBy=timers.target\n' "$every" "$every" > "$u/save-screens.timer"
systemctl --user daemon-reload; systemctl --user enable -q save-screens.timer; systemctl --user restart save-screens.timer
echo "Saving every $every s to $dir"
[ "$(loginctl show-user "$USER" -p Linger --value 2>/dev/null)" = yes ] || echo "Note: it stops when you log out. An admin can change that: loginctl enable-linger $USER"
