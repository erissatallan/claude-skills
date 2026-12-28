import type { EngineInterface, Register } from 'claude-code'

// The successor sends this, and only this mod reads it, once it has no more questions.
const DONE = 'HANDOVER COMPLETE'

type Handover = { at: number; lastContact: number; done: boolean }

async function key($: EngineInterface) {
  return `handover:${await $.session.id()}`
}

async function load($: EngineInterface) {
  return (await $.store.get(await key($))) as Handover | undefined
}

async function save($: EngineInterface, h: Handover) {
  await $.store.set(await key($), h)
}

async function close($: EngineInterface) {
  const h = await load($)
  if (h) await save($, { ...h, done: true })
  $.ui.toast('Handover finished: closing this session.')
  await $.command.run({ command: 'exit' })
}

// Closes a predecessor that nobody has spoken to for quietMs.
function watch($: EngineInterface, quietMs: number) {
  const timer = $.clock.every(Math.min(60_000, quietMs), () => void closeIfQuiet($, quietMs, () => timer.cancel()))
}

async function closeIfQuiet($: EngineInterface, quietMs: number, stop: () => void) {
  const h = await load($)
  if (!h || h.done) return stop()
  if ((await $.clock.now()) - h.lastContact >= quietMs) {
    stop()
    await close($)
  }
}

// Allan's own handover prompt, word for word.
const ASK = "This session is almost out of context. Write a markdown file to include all our work, learnings, gotchas, pending items/ deploys/ commits, things we learned from breaking things/ from being wrong, things that are easy to get wrong for a session that doesn’t know what you now know, etc. to give to `[successor-name]` session that I'll create and point to that kickoff markdown document. Also give me the prompt to start off that session. The objective here is to not lose any important context and have that session ideally proceed like it were just you.\n\nAny pending work here, items left unaddressed, etc. that you haven't recorded somewhere `successor-name` can see? I'll be closing this session and almost not coming back to it. If there are such, let me know the ones you recommend handling in this sessions using the remaining context window size, and the ones you recommend handing over to your successor session. You could add those the kickoff document you just wrote, if any—I still haven’t given the prompt to a new session.\n\nBefore I start your successor session, can I safely close this session and not come back to it or is there pending work/ learnings/ items that only leave here that your successor session will not learn off/ catch? If there are, you can put them in the same kickoff document. Be careful to not hit the limit and trigger an auto-compact."

function instructions(script: string, tokens: number, sessionId: string): string {
  return [
    `Context is at ${Math.round(tokens / 1000)}k tokens. Hand this work to a successor session now, without waiting for the person. Finish only the step in progress first.`,
    '',
    ASK,
    '',
    'This runs automatically, so read the request above like this:',
    '- [successor-name] is your session name with its number raised by one (Code-1 → Code-2, api-work-2-laptop → api-work-3-laptop). With no number, append -2.',
    '- The markdown file is HANDOVER_<successor-name>.md, in Claude_Memory/ if this project has one, else the current folder. Make it as long as it needs to be. Write it with your tools and check paths, commit hashes and claims against the files and git. Name the sessions you work with and what each expects from you.',
    '- Do not wait for an answer. Do the items you recommend handling here first, while there is room, and record the rest in the file, with anything that would otherwise live only in this session.',
    '- You create the successor yourself; the starting prompt is supplied by the script, so put anything more it should be told at the top of the file.',
    '',
    'Then:',
    `1. Run: bash '${script}' '<successor-name>' '<absolute path of the handover file>' '${sessionId}'`,
    '2. Send a push notification with the PushNotification tool (load it with ToolSearch if needed): who handed over to whom, and why. Tell the sessions you work with that the successor replaces you, using SendMessage.',
    `3. Start no new work and change no files: the successor carries on. Answer its questions, and add to the file if they show a gap. When it sends "${DONE}", this session closes by itself.`,
    'If step 1 fails, say so in a push notification and keep working.',
  ].join('\n')
}

export const register: Register = (on, options) => {
  const asked = Number(options['tokens'] ?? 300000)
  const limit = options['allowLow'] === true ? asked : Math.max(asked, 100000)
  const quietMs = Number(options['quietMinutes'] ?? 60) * 60_000

  on('session.start', async ($, e, next) => {
    const done = await next(e)
    const h = await load($)
    if (h && !h.done) watch($, quietMs)
    return done
  })

  on('session.measure', async ($, e, next) => {
    const done = await next(e)
    const tokens = e.context.tokens
    if (!e.changed.includes('context') || tokens === undefined || tokens < limit) return done
    if (await load($)) return done
    const now = await $.clock.now()
    await save($, { at: now, lastContact: now, done: false })
    $.ui.toast(`Context ${Math.round(tokens / 1000)}k: handing over.`)
    void $.process.run(['osascript', '-e', 'display notification "Context limit reached: handing over to a successor" with title "Claude Code" sound name "Glass"']).catch(() => {})
    void $.prompt.submit({ text: instructions(`${$.plugin.root}/scripts/spawn-successor.sh`, tokens, await $.session.id()), wait: false })
    watch($, quietMs)
    return done
  })

  on('session.receive', async ($, e, next) => {
    const got = await next(e)
    const h = await load($)
    if (h && !h.done && e.agentId === undefined) {
      await save($, { ...h, lastContact: await $.clock.now() })
      // A little time for the reply to the successor, if any, to finish.
      if (e.text.includes(DONE)) $.clock.after(30_000, () => void close($))
    }
    return got
  })

  // A person typing here also counts: do not close under their hands.
  on('prompt.submit', async ($, e, next) => {
    const h = await load($)
    if (h && !h.done && e.origin.kind !== 'plugin') await save($, { ...h, lastContact: await $.clock.now() })
    return next(e)
  })
}
