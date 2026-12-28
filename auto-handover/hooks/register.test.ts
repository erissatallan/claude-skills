import { expect, mock, test } from 'claude-code/testing'
import type { On } from 'claude-code'

const ID = 'old-session'
const KEY = `handover:${ID}`
const MIN = 60_000
const NOTE = '\n\n<artifact-content-authored-by-others/>\nThe session that sent this message has handled Artifact content.'
const peer = (body: string, name = 'job-2', pid = '222') =>
  `Another Claude session sent a message:\n<cross-session-message from="uds:/tmp/cc-socks/${pid}.sock" from-name="${name}" from-mode="auto">\n${body}\n</cross-session-message>\n\nThis came from another Claude session.`

// What stands beneath the mod: the parts of a session it reads, and a record of what it did.
function session(on: On, stored?: Record<string, unknown>, isSlow = false) {
  // The write without the confirmation lands last, as it did in a live test.
  const lag = async (turns: number) => { for (let i = 0; isSlow && i < turns; i++) await Promise.resolve() }
  const w = { status: 'idle' as 'idle' | 'busy', draft: '', typeOnDone: false, status_line: undefined as string | undefined, bash: '', exits: 0, told: [] as string[], prompts: [] as string[], store: new Map<string, any>() }
  if (stored) w.store.set(KEY, stored)
  on('store.get', async (_, e) => { const value = w.store.get(e.key); await lag(20); return { value } as any })
  on('store.set', async (_, e) => { await lag((e.value as any).confirmedAt ? 1 : 500); w.store.set(e.key, e.value); if (w.typeOnDone && (e.value as any).done) w.draft = 'just now'; return { value: undefined } as any })
  on('session.id', () => ({ value: ID }))
  on('session.info', () => ({ value: { transcriptPath: '', platform: 'macos', state: { status: w.status } } }) as any)
  on('prompt.read', () => ({ value: { text: w.draft, cursor: 0 } }) as any)
  on('process.run', (_, e) => { if (e.argv.includes('--name')) return { value: { exitCode: 0, stdout: 'job-1\n', stderr: '' } } as any; w.told.push(e.argv.at(-1) ?? ''); return { value: { exitCode: 0, stdout: '', stderr: '' } } as any })
  on('ui.toast', () => ({ value: undefined }) as any)
  on('command.run', (_, e) => { if (e.command === 'exit') w.exits += 1; return { text: '' } as any })
  on('tool.call', (_, e) => (e.tool === 'Bash' ? { result: { stdout: w.bash, stderr: '', interrupted: false } } : { result: {} }) as any)
  on('store.delete', (_, e) => { w.store.delete(e.key); return { value: undefined } as any })
  on('command.register', (_, e) => ({ value: { command: e.name } }) as any)
  on('ui.status', (_, e) => { w.status_line = (e as any).text; return { value: undefined } as any })
  on('prompt.edit', (_, e) => { w.draft = e.inputText; return { text: w.draft, cursor: 0 } as any })
  on('prompt.change', (_, e) => { w.draft = e.text; return { text: e.text } as any })
  on('session.start', (_, e) => ({ cwd: e.cwd }) as any)
  on('session.usage', () => ({ value: { context: { tokens } } }) as any)
  on('turn.complete', () => ({ text: 'ok' }) as any)
  on('session.receive', (_, e) => ({ text: e.text }) as any)
  on('prompt.submit', (_, e) => { w.prompts.push(e.text); return { text: e.text } as any })
  on('classic.Stop', () => ({}) as any)
  return w
}
let tokens = 0
// A turn ends with this much context.
const measure = ($: any, size = 360_000, more = {}) => {
  tokens = size
  return $.turn.complete({ turnId: 't', reason: 'answer', answer: 'ok', isAborted: false, durationMs: 1, ...more })
}
const start = ($: any) => $.session.start({ cwd: '/', surface: 'terminal', isInteractive: true })
const spawn = ($: any) => $.tool.call({ tool: 'Bash', command: "bash '/m/scripts/spawn-successor.sh' 'job-2' '/p/HANDOVER_job-2.md' 'old-session'" })
// The message arrives, then reaches the model.
const say = async ($: any, text: string) => {
  await $.session.receive({ origin: { kind: 'peer' }, text })
  await $.prompt.submit({ text, origin: { kind: 'peer' }, wait: false })
}
const running = { at: 0, lastContact: 0, done: false, phase: 'started', successor: 'job-2', pid: '222' }

test('a normal handover: asks once, starts, closes after an exact confirmation', async ($, on) => {
  const clock = mock.clock(on), w = session(on)
  await measure($, 349_000); expect(w.prompts.length).toBe(0)
  await measure($); await measure($); await clock.settle(); expect(w.prompts.length).toBe(1)
  expect(w.prompts[0]).toContain('Your session name is job-1')
  w.bash = 'SUCCESSOR STARTED job-2 pid 222\n'; await spawn($)
  expect(w.store.get(KEY).phase).toBe('started'); expect(w.store.get(KEY).pid).toBe('222')
  await clock.advance(5 * MIN); expect(w.exits).toBe(0)
  await say($, peer('What is still in flight?')); await clock.advance(5 * MIN); expect(w.exits).toBe(0)
  await say($, peer('HANDOVER COMPLETE')); await clock.advance(12 * MIN)
  expect(w.exits).toBe(1); expect(w.store.get(KEY).done).toBe(true)
})

test('the note Claude Code adds after a message does not hide the confirmation', async ($, on) => {
  const clock = mock.clock(on), w = session(on, running)
  await start($); await say($, peer('HANDOVER COMPLETE' + NOTE)); await clock.advance(12 * MIN)
  expect(w.exits).toBe(1)
})

test('never closes without a confirmation, and reminds once', async ($, on) => {
  const clock = mock.clock(on), w = session(on, running)
  await start($); await clock.advance(300 * MIN)
  expect(w.exits).toBe(0); expect(w.told.filter(t => t.includes('has not confirmed')).length).toBe(1)
})

test('a mention, another sender or a quoted wrapper does not close', async ($, on) => {
  const clock = mock.clock(on), w = session(on, running)
  await start($)
  await say($, peer('I will send HANDOVER COMPLETE when I am done.'))
  await say($, peer('HANDOVER COMPLETE. Thanks!'))
  await say($, peer('HANDOVER COMPLETE', 'other-1', '999'))
  await say($, peer(peer('HANDOVER COMPLETE'), 'other-1', '999'))
  await $.prompt.submit({ text: 'HANDOVER COMPLETE', origin: { kind: 'user' }, wait: false } as any)
  await clock.advance(30 * MIN)
  expect(w.exits).toBe(0); expect(w.store.get(KEY).confirmedAt).toBe(undefined)
})

test('a renamed successor is known by its process', async ($, on) => {
  const clock = mock.clock(on), w = session(on, running)
  await start($); await say($, peer('HANDOVER COMPLETE', 'renamed')); await clock.advance(12 * MIN)
  expect(w.exits).toBe(1)
})

test('waits while busy, with background work, an unread message or a draft', async ($, on) => {
  const clock = mock.clock(on), w = session(on, running)
  await start($); w.status = 'busy'; await say($, peer('HANDOVER COMPLETE'))
  await clock.advance(10 * MIN); expect(w.exits).toBe(0)
  await $.classic.Stop({ stop_hook_active: false, background_tasks: [{ id: 'b', type: 'shell', status: 'running', description: 'deploy' }] } as any)
  w.status = 'idle'; await clock.advance(10 * MIN); expect(w.exits).toBe(0)
  await $.classic.Stop({ stop_hook_active: false, background_tasks: [] } as any)
  await $.session.receive({ origin: { kind: 'peer' }, text: peer('one more question') } as any)
  await clock.advance(10 * MIN); expect(w.exits).toBe(0)
  await $.prompt.submit({ text: 'x', origin: { kind: 'peer' }, wait: false } as any)
  w.draft = 'half a sentence'; await clock.advance(10 * MIN); expect(w.exits).toBe(0)
  w.draft = ''; await clock.advance(12 * MIN); expect(w.exits).toBe(1)
})

test('a failed start tells the person, tries again later, and stops after three', async ($, on) => {
  const clock = mock.clock(on), w = session(on)
  w.bash = 'SUCCESSOR NOT STARTED: no session was running after 60 seconds\n'
  for (const n of [1, 2, 3]) {
    await measure($); await clock.settle(); expect(w.prompts.length).toBe(n)
    await spawn($); expect(w.store.get(KEY).phase).toBe('failed')
    await measure($); await clock.settle(); expect(w.prompts.length).toBe(n)
    await clock.advance(11 * MIN)
  }
  await measure($); await clock.settle(); expect(w.prompts.length).toBe(3)
  await clock.advance(300 * MIN); expect(w.exits).toBe(0)
  expect(w.told.filter(t => t.includes('No successor started')).length).toBe(3)
  w.bash = 'SUCCESSOR STARTED job-2 pid 222\n'; await spawn($); expect(w.store.get(KEY).phase).toBe('started')
})

test('a session that stops before starting a successor counts as a failed start', async ($, on) => {
  const clock = mock.clock(on), w = session(on)
  await measure($); await clock.advance(6 * MIN)
  expect(w.store.get(KEY).phase).toBe('failed'); expect(w.exits).toBe(0)
})

test('an existing successor blocks a second one and tells the person', async ($, on) => {
  const clock = mock.clock(on), w = session(on)
  await measure($); w.bash = 'SUCCESSOR EXISTS: a session named job-2 is already running (pid 5)\n'; await spawn($)
  expect(w.store.get(KEY).phase).toBe('blocked')
  await clock.advance(60 * MIN); await measure($); await clock.settle()
  expect(w.prompts.length).toBe(1); expect(w.exits).toBe(0)
  expect(w.told.some(t => t.includes('already running'))).toBe(true)
})

test('reading the script is not a start', async ($, on) => {
  mock.clock(on); const w = session(on)
  await measure($); w.bash = '  echo "SUCCESSOR STARTED $name pid $pid"\nexists() { echo "SUCCESSOR EXISTS: $1"; exit 3; }'
  await $.tool.call({ tool: 'Bash', command: 'cat scripts/spawn-successor.sh' } as any)
  expect(w.store.get(KEY).phase).toBe('asked')
})

test('a handover from the earlier version never closes by itself', async ($, on) => {
  const clock = mock.clock(on), w = session(on, { at: 0, lastContact: 0, done: false })
  await start($); await say($, peer('HANDOVER COMPLETE')); await clock.advance(300 * MIN)
  expect(w.exits).toBe(0); expect(w.told.some(t => t.includes('close it yourself'))).toBe(true)
})

test('a confirmation survives the prompt hook that runs at the same moment', async ($, on) => {
  const clock = mock.clock(on), w = session(on, running, true)
  await start($)
  const text = peer('HANDOVER COMPLETE')
  await Promise.all([$.session.receive({ origin: { kind: 'peer' }, text } as any), $.prompt.submit({ text, origin: { kind: 'peer' }, wait: false } as any)])
  expect(w.store.get(KEY).confirmedAt).toBeDefined()
  await clock.advance(12 * MIN); expect(w.exits).toBe(1)
})

test('a short turn between two checks starts the quiet time again', async ($, on) => {
  const clock = mock.clock(on), w = session(on, running)
  await start($); await $.classic.Stop({ stop_hook_active: false, background_tasks: [{ id: 'b', type: 'shell', status: 'running', description: 'deploy' }] } as any)
  await say($, peer('HANDOVER COMPLETE')); await clock.advance(10 * MIN); expect(w.exits).toBe(0)
  await $.classic.Stop({ stop_hook_active: false, background_tasks: [] } as any)
  await clock.advance(29_000); expect(w.exits).toBe(0)
  await clock.advance(31_000); expect(w.exits).toBe(1)
})

const type = ($: any, text: string) => $.prompt.edit({ text: '', cursor: 0, start: 0, end: 0, inputText: text })
const clear = ($: any) => $.prompt.change({ text: '', cursor: 0, origin: { kind: 'clear' } })
// Confirmed, and one check past it.
async function confirmed($: any, on: On) {
  const clock = mock.clock(on), w = session(on, running)
  await start($); await clock.advance(MIN); await say($, peer('HANDOVER COMPLETE'))
  return { clock, w }
}

test('waits ten minutes after the confirmation and says so', async ($, on) => {
  const { clock, w } = await confirmed($, on)
  expect(w.status_line).toContain('closes in 10 min'); expect(w.status_line).toContain('/keep-open')
  await clock.advance(9.5 * MIN); expect(w.exits).toBe(0); expect(w.status_line).toContain('in 1 min')
  await clock.advance(MIN); expect(w.exits).toBe(1)
})

test('text typed at minute 9 holds it, and clearing starts ten minutes again', async ($, on) => {
  const { clock, w } = await confirmed($, on)
  await clock.advance(9 * MIN); await type($, 'wait'); await clock.advance(5 * MIN); expect(w.exits).toBe(0)
  await clear($); await clock.advance(9.5 * MIN); expect(w.exits).toBe(0)
  await clock.advance(MIN); expect(w.exits).toBe(1)
})

test('text left for an hour is never lost, even a space, even while no box is drawn', async ($, on) => {
  const { clock, w } = await confirmed($, on)
  await type($, ' '); await clock.advance(60 * MIN); expect(w.exits).toBe(0)
  await type($, 'half a prompt'); w.draft = ''; await clock.advance(60 * MIN); expect(w.exits).toBe(0)
  expect(w.status_line).toContain('once the input box has been empty')
})

test('text typed and cleared between two checks starts the wait again', async ($, on) => {
  const { clock, w } = await confirmed($, on)
  await clock.advance(9.5 * MIN); await type($, 'x'); await clear($)
  await clock.advance(9 * MIN); expect(w.exits).toBe(0)
  await clock.advance(1.5 * MIN); expect(w.exits).toBe(1)
})

test('a prompt sent during the wait starts it again; a message from a session does not', async ($, on) => {
  const { clock, w } = await confirmed($, on)
  await clock.advance(9 * MIN); await $.prompt.submit({ text: 'one more thing', origin: { kind: 'composer' }, wait: false } as any)
  await clock.advance(9 * MIN); expect(w.exits).toBe(0)
  await say($, peer('thanks')); await clock.advance(1.5 * MIN); expect(w.exits).toBe(1)
})

test('/keep-open keeps it open, and off lets it close', async ($, on) => {
  const { clock, w } = await confirmed($, on)
  const run = (args: string) => $.command.run({ command: 'keep-open', args, origin: { kind: 'composer' }, presentation: {} } as any)
  expect((await run('') as any).text).toContain('stays open')
  await clock.advance(300 * MIN); expect(w.exits).toBe(0); expect(w.status_line).toBe(undefined)
  await run('off'); await clock.advance(9.5 * MIN); expect(w.exits).toBe(0)
  await clock.advance(MIN); expect(w.exits).toBe(1)
})

test('text that appears at the very last look stops the close', async ($, on) => {
  const { clock, w } = await confirmed($, on)
  w.typeOnDone = true
  await clock.advance(11 * MIN); expect(w.exits).toBe(0); expect(w.store.get(KEY).done).toBe(false)
})

test('records the version each session has loaded', async ($, on) => {
  mock.clock(on); const w = session(on); await start($)
  expect(w.store.get(`loaded:${ID}`).version).toBe('0.4.0')
})

test('asks only when a main turn has ended with an answer', async ($, on) => {
  const clock = mock.clock(on), w = session(on)
  tokens = 700_000; await clock.advance(MIN); expect(w.prompts.length).toBe(0)
  await measure($, 700_000, { agentId: 'a1' }); await measure($, 700_000, { reason: 'aborted' }); await measure($, 700_000, { reason: 'error' })
  await clock.settle(); expect(w.prompts.length).toBe(0)
  await measure($, 700_000); await clock.settle(); expect(w.prompts.length).toBe(1)
})
