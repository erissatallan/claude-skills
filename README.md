# claude-skills

Personal skills for Claude Code and Claude.ai.

| Skill | What it does |
|---|---|
| [portfolio-project-course](portfolio-project-course/SKILL.md) | Researches and designs a few portfolio projects that prove competence in a target area, verifies every tool, licence and price online, then turns them into a self-paced course with a progress-tracking page. |
| [business-website](business-website/SKILL.md) | A template process for any business website: asks what the site is for and how it should feel, builds three real homepage samples to choose from, then covers the build, media, SEO, icons, Vercel and Cloudflare, with check scripts and templates. |
| [claude-transcript-backup](claude-transcript-backup/SKILL.md) | Backs up Claude Code conversation transcripts to a private GitHub repo on a schedule (systemd timer, cron or launchd), keeps credentials out, alerts on files near GitHub's size limit, and writes a restore guide so a Claude session on another machine can resume them. |
| [tmux-text-saver](tmux-text-saver/SKILL.md) | Saves the text in all tmux windows once a minute, including text typed into Claude Code but not sent, so it survives a power cut or restart. Linux with systemd. Run `tmux-text-saver/install.sh` once. |

## Mods (Claude Code)

| Mod | What it does |
|---|---|
| [auto-handover](auto-handover/README.md) | Once a turn ends past 350k tokens, the session writes a handover file and starts its successor. The old session closes only after the successor's exact confirmation and ten quiet minutes. Command: `/keep-open`. |

## Install (Claude Code)

```bash
git clone git@github.com:erissatallan/claude-skills.git ~/claude-skills     # get the repo
ln -s ~/claude-skills/portfolio-project-course ~/.claude/skills/            # make a skill visible to Claude Code
ln -s ~/claude-skills/claude-transcript-backup ~/.claude/skills/
ln -s ~/claude-skills/tmux-text-saver ~/.claude/skills/
ln -s ~/claude-skills/business-website ~/.claude/skills/
```
