#!/usr/bin/env python3
"""Keep a copy of the text in the tmux windows, so that it survives a power cut or a restart.

save            writes what every window of every tmux session shows, one folder per start of a session. Run by save-screens.timer.
show [SESSION]  prints text that was typed but not sent when the session's last run ended. With --all: the whole screens.
Grey suggestions in Claude's input box are left out: nobody typed them. Local only, readable by the owner only.
"""

import os
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(os.environ.get("SCREENS_DIR") or Path.home() / ".local/state/tmux-screens")
KEEP = 20  # runs kept per session


def tmux(*args: str) -> str:
    r = subprocess.run(["tmux", *args], capture_output=True, text=True, errors="replace")
    return r.stdout if r.returncode == 0 else ""


def plain(screen: str) -> str:
    """Drop colours, and the text that is shown dimmed after the input mark."""
    out = []
    for line in screen.splitlines():
        line = re.sub(r"(❯\s*)\x1b\[2m.*?(\x1b\[0m|$)", r"\1", line)
        out.append(re.sub(r"\x1b\[[0-9;]*m", "", line).rstrip())
    return "\n".join(out).strip("\n") + "\n"


def draft(text: str) -> str:
    """What stands in the input box: from the last ❯ that has a rule above it to the next rule."""
    lines = text.splitlines()
    for i in range(len(lines) - 1, 0, -1):
        if lines[i].startswith("❯") and lines[i - 1].startswith("───"):
            box = []
            for line in lines[i:]:
                if line.startswith("───"):
                    break
                box.append(line)
            return "\n".join(box).lstrip("❯").strip()
    return ""


def sessions() -> dict[str, str]:
    """Running tmux sessions and when each was started."""
    rows = (r.rsplit(" ", 1) for r in tmux("list-sessions", "-F", "#{session_name} #{session_created}").splitlines())
    return {name: time.strftime("%Y-%m-%d_%H%M%S", time.localtime(int(t))) for name, t in rows}


def safe(name: str) -> str:
    return re.sub(r"[^\w.-]", "_", name)


def save_session(session: str, run: str) -> None:
    folder = ROOT / safe(session) / run
    folder.mkdir(parents=True, exist_ok=True)
    form = "#{pane_id} #{window_index}-#{window_name}.#{pane_index}"
    for row in tmux("list-panes", "-s", "-t", f"={session}", "-F", form).splitlines():
        pane, name = row.split(" ", 1)
        text = plain(tmux("capture-pane", "-e", "-p", "-S", "-500", "-t", pane))
        target = folder / (safe(name) + ".txt")
        if not text.strip() or (target.exists() and target.read_text() == text):
            continue
        tmp = target.with_suffix(".tmp")
        with open(tmp, "w") as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        tmp.replace(target)
    for old in sorted(p for p in folder.parent.iterdir() if p.is_dir())[:-KEEP]:
        for f in old.iterdir():
            f.unlink()
        old.rmdir()


def save() -> None:
    ROOT.mkdir(parents=True, exist_ok=True)
    ROOT.chmod(0o700)
    for session, run in sessions().items():
        save_session(session, run)


def show(session: str, everything: bool) -> int:
    now = sessions().get(session, "9999")
    folder = ROOT / safe(session)
    runs = sorted(p for p in folder.iterdir() if p.is_dir() and p.name < now) if folder.exists() else []
    if not runs:
        return 1
    found = False
    for f in sorted(runs[-1].glob("*.txt")):
        text = f.read_text() if everything else draft(f.read_text())
        if text:
            found = True
            print(f"=== {f.stem} (saved {time.strftime('%d %b %H:%M:%S', time.localtime(f.stat().st_mtime))})\n{text}\n")
    return 0 if found else 1


if __name__ == "__main__":
    words = [a for a in sys.argv[1:] if a != "--all"]
    if words == ["save"]:
        save()
    elif words[:1] == ["show"]:
        chosen = words[1:] or (sorted(p.name for p in ROOT.iterdir()) if ROOT.exists() else [])
        sys.exit(min([show(s, "--all" in sys.argv) for s in chosen], default=1))
    else:
        sys.exit("Use: save, show [SESSION] or show [SESSION] --all")
