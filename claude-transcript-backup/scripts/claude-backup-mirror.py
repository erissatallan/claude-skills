#!/usr/bin/env python3
"""Mirror Claude Code conversations into a separate git repo, redacting secrets and splitting large files.

The source folder is only read. Use this instead of claude-backup.sh when secrets must not be pushed.

Env: CLAUDE_DIR (default ~/.claude), BACKUP_DIR (git clone with an origin, required),
     SECRET_GLOBS (os.pathsep-separated globs of secret files whose values get redacted, ** allowed),
     ALERT_MB (default 40), PART_MB (default 40).
"""
import fcntl, glob, hashlib, json, os, re, shutil, subprocess, sys, time

HOME = os.path.expanduser("~")
SRC = os.environ.get("CLAUDE_DIR", os.path.join(HOME, ".claude"))
DST = os.environ.get("BACKUP_DIR") or sys.exit("BACKUP_DIR is not set")
STATE_DIR = os.path.join(HOME, ".local/state/claude-backup")
ALERT = int(os.environ.get("ALERT_MB", "40")) << 20
PART = int(os.environ.get("PART_MB", "40")) << 20
ITEMS = ["projects", "history.jsonl", "plans", "file-history", "paste-cache"]
BATCH = 400 << 20  # commit and push in batches: GitHub refuses a single push over 2 GB

PATTERNS = [
    ("private-key", rb"-----BEGIN [A-Z ]*PRIVATE KEY(?: BLOCK)?-----(?:[^\"]{0,12000}?-----END [A-Z ]*PRIVATE KEY(?: BLOCK)?-----|(?:\\[rn]|[A-Za-z0-9+/=\s])*)"),
    ("anthropic-key", rb"sk-ant-[A-Za-z0-9_\-]{20,}"),
    ("openai-key", rb"sk-(?:proj|svcacct)-[A-Za-z0-9_\-]{20,}|sk-[A-Za-z0-9]{40,}"),
    ("github-token", rb"gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{40,}"),
    ("aws-key-id", rb"(?:AKIA|ASIA)[0-9A-Z]{16}"),
    ("stripe-key", rb"(?:sk|rk)_(?:live|test)_[A-Za-z0-9]{16,}|whsec_[A-Za-z0-9]{24,}"),
    ("slack-token", rb"xox[abposr]-[0-9A-Za-z\-]{10,}|https://hooks\.slack\.com/services/[A-Za-z0-9/]{20,}"),
    ("google-key", rb"AIza[0-9A-Za-z_\-]{35}|GOCSPX-[A-Za-z0-9_\-]{20,}|ya29\.[A-Za-z0-9_\-]{30,}"),
    ("jwt", rb"eyJ[A-Za-z0-9_\-]{8,}\.eyJ[A-Za-z0-9_\-]{8,}\.[A-Za-z0-9_\-]{8,}"),
    ("vendor-token", rb"SG\.[A-Za-z0-9_\-]{22}\.[A-Za-z0-9_\-]{43}|shp(?:at|ss|ca|pa)_[a-fA-F0-9]{32}|npm_[A-Za-z0-9]{36}|hf_[A-Za-z0-9]{34}"),
]
PATTERNS = [(n, re.compile(p)) for n, p in PATTERNS]
URL_PASSWORD = re.compile(rb"(\b[a-z][a-z0-9+.\-]{2,20}://[^\s:/@\"'\\]{1,80}:)(?!REDACTED)([^\s/@\"'\\${}<>*]{6,200})(@)")
ASSIGNMENT = re.compile(  # NAME_TOKEN=value, "apiKey": "value" (also inside escaped JSON)
    rb"((?:API[_\-]?KEY|SECRET|TOKEN|PASSWORD|PASSWD|api[_\-]?key|apiKey|secret|token|password)[A-Za-z_]{0,20}"
    rb"(?:\\?[\"'])?\s{0,3}[:=]\s{0,3}(?:\\?[\"'])?)([A-Za-z0-9_\-+/.=]{16,400})")
SECRET_NAME = re.compile(r"KEY|SECRET|TOKEN|PASSWORD|PASSWD|PWD|CREDENTIAL|DATABASE_URL|WEBHOOK|DSN", re.I)


def known_secrets():
    """Exact values from the user's own secret files; never printed. Cached in an owner-only local file, because
    a scheduled job may be refused access to the originals (macOS blocks Desktop and Documents for launchd)."""
    cache = os.path.join(STATE_DIR, "known-values.json")
    try:
        with open(cache) as fh:
            values = {v.encode() for v in json.load(fh)}
    except (OSError, ValueError):
        values = set()
    for pattern in filter(None, os.environ.get("SECRET_GLOBS", "").split(os.pathsep)):
        for path in glob.glob(os.path.expanduser(pattern), recursive=True):
            if "node_modules" in path or path.endswith((".example", ".sample", ".template")):
                continue
            try:
                with open(path, errors="ignore") as fh:
                    text = fh.read(200_000)
            except OSError:
                continue
            for line in text.splitlines():
                m = re.match(r"\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*[=:]\s*(.+)", line)
                if m and SECRET_NAME.search(m.group(1)):
                    v = m.group(2).strip().strip("\"',")
                    if len(v) >= 12 and not v.startswith(("$", "<", "process.", "your")):
                        values.add(v.encode())
    with open(os.open(cache, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as fh:
        json.dump([v.decode() for v in values], fh)
    return sorted(values, key=len, reverse=True)


def redact(data, known):
    for v in known:
        if v in data:
            data = data.replace(v, b"[REDACTED:known-secret]")
    for name, rx in PATTERNS:
        data = rx.sub(b"[REDACTED:" + name.encode() + b"]", data)
    data = URL_PASSWORD.sub(rb"\1REDACTED\3", data)

    def assignment(m):
        v = m.group(2)
        if re.search(rb"\d", v) and re.search(rb"[A-Za-z]", v) and not v.startswith((b"process.", b"env.")):
            return m.group(1) + b"[REDACTED:assigned]"
        return m.group(0)

    return ASSIGNMENT.sub(assignment, data)


def git(*args, check=True):
    return subprocess.run(["git", "-C", DST, *args], check=check, capture_output=True, text=True)


def notify(message):
    print("ALERT", message)
    if sys.platform == "darwin":
        subprocess.run(["osascript", "-e", "on run a", "-e", 'display notification (item 1 of a) with title "Claude backup"',
                        "-e", "end run", message], check=False)


def sources():
    for item in ITEMS:
        top = os.path.join(SRC, item)
        if os.path.isfile(top):
            yield item
        for root, _, files in os.walk(top):
            for f in files:
                path = os.path.join(root, f)
                if f != ".DS_Store" and os.path.isfile(path) and not os.path.islink(path):
                    yield os.path.relpath(path, SRC)


def outputs(rel):
    """Mirror paths that currently hold this source file (whole or in parts)."""
    base = os.path.join(DST, rel)
    return ([base] if os.path.isfile(base) else []) + sorted(glob.glob(glob.escape(base) + ".part-*"))


def write(rel, data):
    base = os.path.join(DST, rel)
    os.makedirs(os.path.dirname(base), exist_ok=True)
    if len(data) > PART:
        new = {f"{base}.part-{i:03d}": data[o:o + PART] for i, o in enumerate(range(0, len(data), PART))}
    else:
        new = {base: data}
    for old in outputs(rel):
        if old not in new:
            os.remove(old)
    for path, chunk in new.items():
        with open(path, "wb") as fh:
            fh.write(chunk)


def commit_and_push():
    git("add", "-A")
    if git("diff", "--cached", "--quiet", check=False).returncode:
        git("commit", "-q", "-m", "Backup " + time.strftime("%Y-%m-%dT%H:%MZ", time.gmtime()))
        print("committed", git("rev-parse", "--short", "HEAD").stdout.strip())
    if git("rev-parse", "-q", "--verify", "HEAD", check=False).returncode == 0:
        git("push", "-q", "-u", "origin", "HEAD")


def main():
    os.makedirs(STATE_DIR, mode=0o700, exist_ok=True)
    lock = open(os.path.join(STATE_DIR, "lock"), "w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        return print("another run is in progress")
    print("==", time.strftime("%Y-%m-%dT%H:%M:%S%z"), "start")
    state_file = os.path.join(STATE_DIR, "state.json")
    try:
        with open(state_file) as fh:
            state = json.load(fh)
    except (OSError, ValueError):
        state = {}
    known = known_secrets()
    print("known secret values:", len(known))
    # A change to the redaction rules re-processes every file; a shrinking secret list does not.
    with open(os.path.abspath(__file__), "rb") as fh:
        rules = hashlib.sha256(fh.read()).hexdigest()
    hashes = {hashlib.sha256(v).hexdigest() for v in known}
    if state.get("rules") != rules or hashes - set(state.get("known", [])):
        state["files"] = {}
    state.update(rules=rules, known=sorted(hashes | set(state.get("known", []))))
    seen, alerted = state.setdefault("files", {}), state.setdefault("alerted", [])

    def save():
        with open(state_file + ".tmp", "w") as fh:
            json.dump(state, fh)
        os.replace(state_file + ".tmp", state_file)

    pending = changed = 0
    present = set()
    # Only additions and changes: a transcript deleted locally stays in the backup.
    for rel in sources():
        present.add(rel)
        try:
            st = os.stat(os.path.join(SRC, rel))
            sig = [st.st_size, st.st_mtime_ns]
            if st.st_size > ALERT and rel not in alerted:
                notify(f"{os.path.basename(rel)} is {st.st_size >> 20} MB ({os.path.dirname(rel)[-60:]}). "
                       "Consider handing the session off.")
                alerted.append(rel)
            if seen.get(rel) == sig and outputs(rel):
                continue
            with open(os.path.join(SRC, rel), "rb") as fh:
                data = fh.read()
        except FileNotFoundError:
            continue
        write(rel, redact(data, known))
        seen[rel] = sig
        changed += 1
        pending += len(data)
        if pending > BATCH:
            commit_and_push()
            save()
            pending = 0
    commit_and_push()
    save()
    print(f"files: {len(present)} present, {changed} updated")
    print(git("status", "-sb").stdout.splitlines()[0])
    print("==", time.strftime("%Y-%m-%dT%H:%M:%S%z"), "finished")


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as e:
        notify("backup failed at git " + e.cmd[3] + "; see the log")
        sys.exit(e.stderr)
    except Exception:
        notify("backup failed; see the log")
        raise
