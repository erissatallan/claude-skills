---
name: tmux-text-saver
description: Saves the text in all tmux windows once a minute, including text typed into Claude Code but not sent, so it survives a power cut or restart. Use when someone asks to recover unsent text, to see what a tmux window showed before a restart, or to install, change or remove the saver on a Linux machine.
---

# tmux text saver

A small job for Linux machines where Claude Code sessions run in tmux. Conversations are saved by Claude Code itself; this keeps what is only on the screen, above all text that was typed and not sent.

## How it works
- tmux keeps the contents of each window in memory. `tmux capture-pane` prints it. Nothing records keystrokes, and nothing outside tmux is seen.
- A systemd user timer runs `save_screens.py save` every 60 seconds. Files are written only when a window changed. In a full-screen program only the visible part can be saved.
- Unsent text is what stands in Claude's input box. Grey suggestions there are left out, because nobody typed them.
- Folder: `~/.local/state/tmux-screens/<session>/<start of the session>/<window>.txt`, readable by the owner only. The last 20 runs of each session are kept.
- Cost, measured on a Linux server with 10 windows: about 0.1 s of one processor core and 12 MB of memory per run, nothing in between.

## Use
| Command | What it does |
|---|---|
| `~/.local/bin/save-screens.py show main` | Text that was typed but not sent when the last run of session `main` ended |
| `~/.local/bin/save-screens.py show main --all` | The whole windows of that run |
| `EVERY=60 SCREENS_DIR=/path ./install.sh` | Install, update, or change how often it runs. Both settings are optional |
| `systemctl --user disable --now save-screens.timer` | Turn it off |

If the folder was changed at install, set `SCREENS_DIR` for `show` too.

## Know this
- Up to one interval of typing can be lost.
- `show` looks at the run **before** the one that is running now. For a window closed in the current run, read its file in the newest folder.
- The windows can show private things. Keep the folder out of git and out of backups that others can read.
- Not for macOS as it is: it needs systemd.
- It is separate from auto-handover on purpose: one feature each, so that one can be turned off without the other.
