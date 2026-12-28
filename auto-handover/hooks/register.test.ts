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
  const w = { status: 'idle' as 'idle' | 'busy', draft: '', bash: '', exits: 0, told: [] as string[], prompts: [] as string[], store: new Map<string, any>() }
  if (stored) w.store.set(KEY, stored)
  on('store.get', async (_, e) => { const value = w.store.get(e.key); await lag(20); return { value } as any })
  on('store.set', async (_, e) => { await lag((e.value as any).confirmedAt ? 1 : 500); w.store.set(e.key, e.value); return { value: undefined } as any })
  on('session.id', () => ({ value: ID }))
  on('session.info', () => ({ value: { transcriptPath: '', platform: 'macos', state: { status: w.status } } }) as any)
  on('prompt.read', () => ({ value: { text: w.draft, cursor: 0 } }) as any)
  on('process.run', (_, e) => { if (e.argv.includes('--name')) return { value: { exitCode: 0, stdout: 'job-1\n', stderr: '' } } as any; w.told.push(e.argv.at(-1) ?? ''); return { value: { exitCode: 0, stdout: '', stderr: '' } } as any })
  on('ui.toast', () => ({ value: undefined }) as any)
  on('command.run', (_, e) => { if (e.command === 'exit') w.exits += 1; return { text: '' } as any })
  on('tool.call', (_, e) => (e.tool === 'Bash' ? { result: { stdout: w.bash, stderr: '', interrupted: false } } : { result: {} }) as any)
  on('session.start', (_, e) => ({ cwd: e.cwd }) as any)
  on('session.measure', (_, e) => ({ changed: e.changed }) as any)
  on('session.receive', (_, e) => ({ text: e.text }) as any)
  on('prompt.submit', (_, e) => { w.prompts.push(e.text); return { text: e.text } as any })
  on('classic.Stop', () => ({}) as any)
  return w
}
const measure = ($: any, tokens = 320_000) => $.session.measure({ changed: ['context'], context: { tokens }, rateLimits: {}, cost: {} })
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
  await measure($, 299_000); expect(w.prompts.length).toBe(0)
  await measure($); await measure($); await clock.settle(); expect(w.prompts.length).toBe(1)
  expect(w.prompts[0]).toContain('Your session name is job-1')
  w.bash = 'SUCCESSOR STARTED job-2 pid 222\n'; await spawn($)
  expect(w.store.get(KEY).phase).toBe('started'); expect(w.store.get(KEY).pid).toBe('222')
  await clock.advance(5 * MIN); expect(w.exits).toBe(0)
  await say($, peer('What is still in flight?')); await clock.advance(5 * MIN); expect(w.exits).toBe(0)
  await say($, peer('HANDOVER COMPLETE')); await clock.advance(2 * MIN)
  expect(w.exits).toBe(1); expect(w.store.get(KEY).done).toBe(true)
})

test('the note Claude Code adds after a message does not hide the confirmation', async ($, on) => {
  const clock = mock.clock(on), w = session(on, running)
  await start($); await say($, peer('HANDOVER COMPLETE' + NOTE)); await clock.advance(2 * MIN)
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
  await start($); await say($, peer('HANDOVER COMPLETE', 'renamed')); await clock.advance(2 * MIN)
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
  w.draft = ''; await clock.advance(2 * MIN); expect(w.exits).toBe(1)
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
  await clock.advance(2 * MIN); expect(w.exits).toBe(1)
})

test('a short turn between two checks starts the quiet time again', async ($, on) => {
  const clock = mock.clock(on), w = session(on, running)
  await start($); await $.classic.Stop({ stop_hook_active: false, background_tasks: [{ id: 'b', type: 'shell', status: 'running', description: 'deploy' }] } as any)
  await say($, peer('HANDOVER COMPLETE')); await clock.advance(10 * MIN); expect(w.exits).toBe(0)
  await $.classic.Stop({ stop_hook_active: false, background_tasks: [] } as any)
  await clock.advance(29_000); expect(w.exits).toBe(0)
  await clock.advance(31_000); expect(w.exits).toBe(1)
})
