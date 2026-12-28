import type { EngineInterface, Register } from 'claude-code'

// The successor sends exactly this, and only this mod acts on it, once it has taken over.
const DONE = 'HANDOVER COMPLETE'
// Kept equal to plugin.json: recorded for each session, so it shows what a session has loaded, not what is on disk.
export const VERSION = '0.4.0'
const TICK = 15_000
// How long the old session must have had nothing to do before it closes.
const SETTLE = 30_000
// prompt.submit origins that are not the person.
const FROM_MACHINE = ['peer', 'peer-send-message', 'plugin', 'task-notification', 'scheduled-trigger']
const RETRY = 10 * 60_000
const MAX_TRIES = 3

type Handover = {
  at: number
  lastContact: number
  done: boolean
  // asked: told to hand over. started: the successor runs. failed: may try again at retryAt. blocked: a person decides.
  // Absent on a handover made before 0.2.0, whose successor is not known.
  phase?: 'asked' | 'started' | 'failed' | 'blocked'
  successor?: string
  pid?: string
  tries?: number
  retryAt?: number
  confirmedAt?: number
  reminded?: boolean
  // The person ran /keep-open.
  keep?: boolean
}

async function key($: EngineInterface) {
  return `handover:${await $.session.id()}`
}

async function load($: EngineInterface) {
  return (await $.store.get(await key($))) as Handover | undefined
}

// One change at a time: a message raises two hooks at once, and the slower one would undo the other's change.
let queue: Promise<unknown> = Promise.resolve()
function change($: EngineInterface, to: (h: Handover | undefined) => Handover | undefined): Promise<void> {
  const mine = queue.then(async () => {
    const h = to(await load($))
    if (h) await $.store.set(await key($), h)
  })
  queue = mine.catch(() => {})
  return mine
}

// The Mac's notification centre or the terminal's own, and the phone where Claude Code may push.
async function tell($: EngineInterface, text: string) {
  $.ui.toast(text)
  const { platform } = await $.session.info()
  if (platform === 'macos') {
    const script = 'on run argv\ndisplay notification (item 1 of argv) with title "Claude Code handover" sound name "Glass"\nend run'
    void $.process.run(['osascript', '-e', script, text]).catch(() => {})
  } else void $.ui.notify(text, { title: 'Claude Code handover' }).catch(() => {})
  void $.tool.call({ tool: 'PushNotification', message: text.slice(0, 200), status: 'proactive' }).catch(() => {})
}

// A message from another session arrives wrapped: <cross-session-message from="uds:/…/123.sock" from-name="Code-2" …>body</…>.
// Claude Code may add its own note about artifacts after the sender's words; that is not part of what was sent.
export function parsePeer(text: string) {
  const open = /<cross-session-message\b([^>]*)>/.exec(text)
  const end = text.lastIndexOf('</cross-session-message>')
  if (!open || end < open.index) return undefined
  const attr = (name: string) => new RegExp(`\\s${name}="([^"]*)"`).exec(open[1] ?? '')?.[1]
  const body = text.slice(open.index + open[0].length, end)
  return {
    name: attr('from-name'),
    pid: /\/(\d+)\.sock$/.exec(attr('from') ?? '')?.[1],
    body: body.replace(/\n\s*<artifact-content-authored-by-others\/>[\s\S]*$/, '').trim(),
  }
}

// The person's own handover prompt, word for word.
const ASK = "This session is almost out of context. Write a markdown file to include all our work, learnings, gotchas, pending items/ deploys/ commits, things we learned from breaking things/ from being wrong, things that are easy to get wrong for a session that doesn’t know what you now know, etc. to give to `[successor-name]` session that I'll create and point to that kickoff markdown document. Also give me the prompt to start off that session. The objective here is to not lose any important context and have that session ideally proceed like it were just you.\n\nAny pending work here, items left unaddressed, etc. that you haven't recorded somewhere `successor-name` can see? I'll be closing this session and almost not coming back to it. If there are such, let me know the ones you recommend handling in this sessions using the remaining context window size, and the ones you recommend handing over to your successor session. You could add those the kickoff document you just wrote, if any—I still haven’t given the prompt to a new session.\n\nBefore I start your successor session, can I safely close this session and not come back to it or is there pending work/ learnings/ items that only leave here that your successor session will not learn off/ catch? If there are, you can put them in the same kickoff document. Be careful to not hit the limit and trigger an auto-compact."

function instructions(script: string, tokens: number, sessionId: string, name: string, graceMinutes: number): string {
  return [
    `Context is at ${Math.round(tokens / 1000)}k tokens. Hand this work to a successor session now, without waiting for the person.`,
    '',
    ASK,
    '',
    'This runs automatically, so read the request above like this:',
    `- ${name ? `Your session name is ${name}.` : 'The first line ListAgents prints gives your session name.'} Use it exactly; do not guess it from the folder.`,
    '- [successor-name] is your session name with its number raised by one (Code-1 → Code-2, api-work-2-laptop → api-work-3-laptop). With no number, append -2.',
    '- The markdown file is HANDOVER_<successor-name>.md, in Claude_Memory/ if this project has one, else the current folder. Make it as long as it needs to be. Write it with your tools and check paths, commit hashes and claims against the files and git. Name the sessions you work with and what each expects from you.',
    '- Do not wait for an answer. Do the items you recommend handling here first, while there is room, and record the rest in the file, with anything that would otherwise live only in this session.',
    '- You create the successor yourself; the starting prompt is supplied by the script, so put anything more it should be told at the top of the file.',
    '',
    'Do these in order:',
    `1. Before writing anything, run: bash '${script}' --check '<successor-name>' '<absolute path of the handover file>' '${sessionId}'`,
    '   If it prints SUCCESSOR EXISTS, stop: do not write the file, pick another name or start a session. Say what it found and keep working; the person has been told.',
    '2. Move whatever the successor needs out of this chat and out of temporary folders (scratchpad, /tmp) into lasting files, and name those files in the handover. Quote word for word any answer the person gave only in part, with the question it belongs to. Never copy passwords, tokens or keys: say where they are kept.',
    '3. Write the handover file.',
    `4. Run, in the foreground with a timeout of at least 120 seconds: bash '${script}' '<successor-name>' '<absolute path of the handover file>' '${sessionId}'`,
    '   It waits until the successor is running. If it prints SUCCESSOR NOT STARTED or SUCCESSOR EXISTS, do not start one another way: keep working. The person has been told, and a failed start is tried again later.',
    '5. Send a push notification with the PushNotification tool (load it with ToolSearch if needed): who handed over to whom, and why. Tell the sessions you work with that the successor replaces you, using SendMessage. The successor already knows what to do before it confirms: do not ask it to confirm.',
    `6. Start no new work and change no files: the successor carries on. Answer all its questions, and add to the file if they show a gap. When it sends "${DONE}", this session closes by itself ${graceMinutes} minutes later, once it has nothing left to do.`,
  ].join('\n')
}

let watching = false
let idleSince: number | undefined
let background = 0
// Messages that arrived and have not reached the model, such as ones held for the person's approval.
let unread = 0

// What the person last left in the input box, as their edits told it. $.prompt.read() answers '' while no box is drawn.
let draft = ''
let seenText: string | undefined
let isTouched = false
let touchedAt: number | undefined
let shown: string | undefined

function show($: EngineInterface, text: string | undefined) {
  if (text === shown) return
  shown = text
  $.ui.status(text)
}

function watch($: EngineInterface, quietMs: number, graceMs: number) {
  if (watching) return
  watching = true
  const timer = $.clock.every(TICK, () => void tick($, quietMs, graceMs, () => { watching = false; timer.cancel() }))
}

async function fail($: EngineInterface, h: Handover, why: string) {
  const tries = (h.tries ?? 0) + 1
  const retryAt = (await $.clock.now()) + RETRY
  await change($, c => ({ ...(c ?? h), phase: 'failed', tries, retryAt }))
  await tell($, `No successor started: ${why}. This session stays open${tries < MAX_TRIES ? ' and will try again.' : '; it will not try again by itself.'}`)
}

// Only a confirmed handover ever closes a session, and only once it has nothing left to do.
async function tick($: EngineInterface, quietMs: number, graceMs: number, stop: () => void) {
  const h = await load($)
  if (!h || h.done || h.phase === 'failed' || h.phase === 'blocked') return stop()
  const now = await $.clock.now()
  const isIdle = (await $.session.info()).state?.status === 'idle'
  if (!isIdle) idleSince = undefined
  else idleSince ??= now
  const { text } = await $.prompt.read()
  if (text !== seenText) isTouched = true
  seenText = text
  if (isTouched || touchedAt === undefined) touchedAt = now
  isTouched = false
  const idleMs = idleSince === undefined ? 0 : now - idleSince

  if (h.phase === 'asked') {
    if (idleMs >= RETRY / 2) await fail($, h, 'the session stopped before starting one')
    return
  }
  if (h.confirmedAt !== undefined) {
    if (h.keep) return show($, undefined)
    const hasText = text !== '' || draft !== ''
    const leftMs = Math.max(h.confirmedAt, touchedAt) + graceMs - now
    const isBusy = idleMs < SETTLE || background > 0 || unread > 0
    const when = hasText ? 'once the input box has been empty' : isBusy && leftMs <= 0 ? 'once its work is done' : `in ${Math.max(1, Math.ceil(leftMs / 60_000))} min`
    show($, `Handed over to ${h.successor}. This window closes ${when}${hasText ? ` for ${Math.round(graceMs / 60_000)} min` : ''}. /keep-open keeps it open.`)
    if (!hasText && !isBusy && leftMs <= 0) {
      await change($, c => c && { ...c, done: true })
      // The last look, with nothing between it and the exit.
      const last = (await $.prompt.read()).text
      if (last !== '' || draft !== '' || isTouched) {
        isTouched = true
        await change($, c => c && { ...c, done: false })
        return
      }
      stop()
      await $.command.run({ command: 'exit' })
    } else if (!h.reminded && now - h.confirmedAt >= quietMs) {
      await change($, c => c && { ...c, reminded: true })
      await tell($, `${h.successor} has taken over, but this old session still has work, a message or text in its input box, so it stays open.`)
    }
    return
  }
  if (!h.reminded && now - h.lastContact >= quietMs) {
    await change($, c => c && { ...c, reminded: true })
    await tell($, `${h.successor ?? 'The successor'} has not confirmed the handover after ${Math.round(quietMs / 60_000)} quiet minutes. The old session stays open.`)
  }
}

export const register: Register = (on, options) => {
  const asked = Number(options['tokens'] ?? 350000)
  const limit = options['allowLow'] === true ? asked : Math.max(asked, 100000)
  const quietMs = Number(options['quietMinutes'] ?? 60) * 60_000
  const graceMs = Number(options['graceMinutes'] ?? 10) * 60_000

  on('session.start', async ($, e, next) => {
    const done = await next(e)
    await $.store.set(`loaded:${await $.session.id()}`, { version: VERSION, at: await $.clock.now() }).catch(() => {})
    await $.command.register({ name: 'keep-open', description: 'Keep this session open after its handover (off: let it close again)', argumentHint: '[off]', immediate: true })
    const h = await load($)
    if (h && !h.done) watch($, quietMs, graceMs)
    return done
  })

  on('session.end', async ($, e, next) => {
    await $.store.delete(`loaded:${await $.session.id()}`).catch(() => {})
    return next(e)
  })

  on('command.run', { command: 'keep-open' }, async ($, e) => {
    const h = await load($)
    if (!h || h.done) return { text: `This session is not being handed over, so nothing will close it. (auto-handover ${VERSION})` }
    const keep = e.args.trim() !== 'off'
    isTouched = true
    await change($, c => c && { ...c, keep })
    show($, undefined)
    if (!keep) watch($, quietMs, graceMs)
    return { text: keep ? 'This session stays open. /keep-open off lets it close again.' : `This session may close again, after ${graceMs / 60_000} quiet minutes.` }
  })

  // Typing, pasting and clearing: each starts the wait again.
  on('prompt.edit', async ($, e, next) => {
    isTouched = true
    const box = await next(e)
    draft = box.text
    return box
  })

  on('prompt.change', async ($, e, next) => {
    isTouched = true
    draft = e.text
    return next(e)
  })

  // Asked only as a turn ends, so never in the middle of work, however far past the limit the turn went.
  // An interrupted or failed turn is not an end: the person is about to say something, or the work goes on.
  on('turn.complete', async ($, e, next) => {
    const done = await next(e)
    if (e.agentId !== undefined || e.reason !== 'answer') return done
    const tokens = (await $.session.usage()).context.tokens
    if (tokens === undefined || tokens < limit) return done
    const h = await load($)
    const now = await $.clock.now()
    const mayRetry = h?.phase === 'failed' && (h.tries ?? 0) < MAX_TRIES && now >= (h.retryAt ?? 0)
    if (h && !mayRetry) return done
    await change($, () => ({ at: now, lastContact: now, done: false, phase: 'asked', tries: h?.tries ?? 0 }))
    idleSince = undefined
    void tell($, `Context ${Math.round(tokens / 1000)}k: handing over to a successor.`)
    const script = `${$.plugin.root}/scripts/spawn-successor.sh`
    const id = await $.session.id()
    const named = await $.process.run(['bash', script, '--name', id]).catch(() => undefined)
    const name = named?.exitCode === 0 ? named.stdout.trim() : ''
    void $.prompt.submit({ text: instructions(script, tokens, id, name, graceMs / 60_000) })
    watch($, quietMs, graceMs)
    return done
  })

  // The script's own last line says what became of the successor.
  on('tool.call', { tool: 'Bash' }, async ($, e, next) => {
    const ran = await next(e)
    if (e.agentId !== undefined || !e.command.includes('spawn-successor.sh')) return ran
    const out = ran.deny !== undefined ? '' : ran.isError ? (ran.text ?? '') : `${ran.result.stdout}\n${ran.result.stderr}`
    const line = /^SUCCESSOR (?:(STARTED) ([A-Za-z0-9][\w .-]*) pid (\d+)|(EXISTS|NOT STARTED): (.+))$/m.exec(out)
    if (!line) return ran
    const now = await $.clock.now()
    const h = (await load($)) ?? { at: now, lastContact: now, done: false }
    if (line[1]) await change($, c => ({ ...(c ?? h), phase: 'started', successor: line[2], pid: line[3], lastContact: now, confirmedAt: undefined, reminded: false }))
    else if (h.phase === 'started') return ran
    else if (line[4] === 'EXISTS') {
      await change($, c => ({ ...(c ?? h), phase: 'blocked' }))
      await tell($, `Handover stopped, nothing started: ${line[5]}. Tell the session what to do.`)
    } else await fail($, h, line[5] ?? 'unknown reason')
    watch($, quietMs, graceMs)
    return ran
  })

  on('session.receive', async ($, e, next) => {
    if (e.agentId !== undefined) return next(e)
    const isPeer = e.origin.kind === 'peer' || e.origin.kind === 'peer-send-message'
    // Counted before it is queued: an idle session reads it at once.
    if (isPeer) unread += 1
    const got = await next(e)
    if (got.consumed !== undefined) {
      if (isPeer) unread = Math.max(0, unread - 1)
      return got
    }
    const h = await load($)
    if (!h || h.done) return got
    const now = await $.clock.now()
    const from = isPeer ? parsePeer(e.text) : undefined
    const isDone = from?.body === DONE
    const isSuccessor = h.phase === 'started' && (from?.name === h.successor || (from?.pid !== undefined && from.pid === h.pid))
    await change($, c => c && { ...c, lastContact: now, ...(isDone && isSuccessor ? { confirmedAt: c.confirmedAt ?? now, reminded: false } : {}) })
    if (isDone && isSuccessor) {
      if (!h.keep && h.confirmedAt === undefined) {
        show($, `Handed over to ${h.successor}. This window closes in ${graceMs / 60_000} min. /keep-open keeps it open.`)
        $.ui.toast(`${h.successor} has taken over. This window closes in ${graceMs / 60_000} minutes; /keep-open keeps it open.`)
      }
      watch($, quietMs, graceMs)
    }
    else if (isDone && h.successor === undefined)
      await tell($, `${from?.name ?? 'A session'} says the handover is complete. This session does not know its successor's name, so close it yourself.`)
    return got
  })

  on('prompt.submit', async ($, e, next) => {
    // A short turn can fall between two ticks: count the quiet time from here.
    idleSince = undefined
    if (e.origin.kind === 'peer' || e.origin.kind === 'peer-send-message') unread = Math.max(0, unread - 1)
    if (!FROM_MACHINE.includes(e.origin.kind)) isTouched = true
    const h = await load($)
    if (h && !h.done && e.origin.kind !== 'plugin') {
      const now = await $.clock.now()
      await change($, c => c && { ...c, lastContact: now })
    }
    return next(e)
  })

  // Raised as each turn ends, with the shells, agents and monitors still running.
  on('classic.Stop', async ($, e, next) => {
    idleSince = undefined
    background = (e.background_tasks ?? []).length
    return next(e)
  })
}
