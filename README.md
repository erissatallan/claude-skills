# claude-skills

Personal skills for Claude Code and Claude.ai.

| Skill | What it does |
|---|---|
| [portfolio-project-course](portfolio-project-course/SKILL.md) | Researches and designs a few portfolio projects that prove competence in a target area, verifies every tool, licence and price online, then turns them into a self-paced course with a progress-tracking page. |
| [claude-transcript-backup](claude-transcript-backup/SKILL.md) | Backs up Claude Code conversation transcripts to a private GitHub repo on a schedule (systemd timer, cron or launchd), keeps credentials out, alerts on files near GitHub's size limit, and writes a restore guide so a Claude session on another machine can resume them. |

## Mods (Claude Code)

| Mod | What it does |
|---|---|
| [auto-handover](auto-handover/hooks/register.ts) | At 350k tokens a session writes a handover file, starts its successor and answers its questions. The old session closes only after the successor's exact confirmation and ten quiet minutes, never with work running, a message unread or text in its input box; `/keep-open` keeps it. A failed start is reported and tried again; a second successor is refused. Install: `claude plugin marketplace add ~/claude-skills/auto-handover`, then `claude plugin install auto-handover@auto-handover`. Running sessions pick up a new version with `/reload-plugins`. |

## Install (Claude Code)

```bash
git clone git@github.com:erissatallan/claude-skills.git ~/claude-skills     # get the repo
ln -s ~/claude-skills/portfolio-project-course ~/.claude/skills/            # make a skill visible to Claude Code
ln -s ~/claude-skills/claude-transcript-backup ~/.claude/skills/
```
