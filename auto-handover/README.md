# auto-handover

A Claude Code mod. When a session's context is nearly used up, it hands its work to a fresh session instead of being compacted.

1. A turn ends with the context past 350k tokens. The session is never asked in the middle of a turn, however long that turn is.
2. It writes `HANDOVER_<successor>.md` and starts its successor in a new Terminal window (macOS) or tmux (Linux).
3. The successor questions the old session, finishes one task, compares the old transcript with the handover file, reports, and sends exactly `HANDOVER COMPLETE`.
4. The old window shows when it will close, and closes after ten quiet minutes. It never closes without that message, or with work running, a message unread or text in its input box. Typing, clearing the box or sending a prompt starts the ten minutes again.

If the successor does not start, you are told and it is tried again, three times at most, at least ten minutes apart. If a session or a handover file with the successor's name already exists, nothing is started and you are told.

## Commands

| Command | What it does |
|---|---|
| `/keep-open` | During a handover: keeps this old session open. At any other time it changes nothing and shows the loaded version. |
| `/keep-open off` | Lets it close again, after ten quiet minutes. |

## Install

```bash
claude plugin marketplace add ~/claude-skills/auto-handover
claude plugin install auto-handover@auto-handover
```

Open sessions pick up a new version with `/reload-plugins`; new sessions have it from the start. For another settings folder, run both commands with `CLAUDE_CONFIG_DIR` set to it.

## Check that it is loaded

Type `/keep-open` in a session that is not handing over. It should reply:

```
This session is not being handed over, so nothing will close it. (auto-handover 0.4.0)
```

- **An older number:** run `/reload-plugins`.
- **No such command:** the mod is not loaded. Run `/reload-plugins`; if that does not help, close the session and reopen it with `claude --resume`, so it runs your current Claude Code version.

During a handover the command keeps the session open and its reply has no version; `/keep-open off` undoes that.

## Settings

In `settings.json`, under `pluginConfigs` → `auto-handover@auto-handover` → `options`:

| Setting | Default | |
|---|---|---|
| `tokens` | 350000 | Hand over at the end of the turn that passes this. Under 100000 needs `allowLow`. |
| `graceMinutes` | 10 | Quiet minutes between the confirmation and closing. |
| `quietMinutes` | 60 | Reminds you once if the successor has not confirmed by then. |
| `allowLow` | false | For tests only: a low limit makes each successor hand over at once. |

It needs a model with a 1M context window: a 200k model is compacted long before 350k. Automatic compaction still applies near the end of the window; set `"autoCompactEnabled": false` to turn it off.

## Test

`claude plugin test .` runs the automated tests.
