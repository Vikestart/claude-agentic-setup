import { expect, mock, test } from 'claude-code/testing'
import type { On } from 'claude-code'

// The test's hooks stand for the engine beneath the mod.
function world(on: On) {
  const compacted: (string | undefined)[] = []
  on('turn.complete', async () => ({ text: '' }) as never)
  for (const ev of ['ui.toast', 'ui.status', 'ui.invalidate'] as const) on(ev, async () => ({ value: undefined }) as never)
  on('session.compact', async (_$, e) => { compacted.push(e.instructions); return { messages: e.messages } as never })
  on('classic.SessionStart', async () => ({}) as never)
  return { compacted }
}

const MSGS = [{ role: 'user', text: 'hello', toolUses: [] }] as never
const turn = (answer: string) => ({ answer, durationMs: 1, isAborted: false, turnId: 't', reason: 'answer' }) as never
const tick = () => new Promise(r => setTimeout(r, 0))

test('instructions added only when none are given, the subagent kind to subagents', async ($: any, on) => {
  mock.clock(on)
  const w = world(on)
  await $.session.compact({ trigger: 'auto', messages: MSGS })
  await $.session.compact({ trigger: 'manual', instructions: 'mine', messages: MSGS })
  await $.session.compact({ trigger: 'auto', agentId: 'agent-1', messages: MSGS })
  expect(w.compacted[0]).toContain('Keep: the current phase')
  expect(w.compacted[1]).toBe('mine')
  expect(w.compacted[2]).toContain('This is a subagent')
})

test('after a compaction: names the docs and restores the last reply verbatim', async ($: any, on) => {
  mock.clock(on)
  world(on)
  on('fs.exists', async (_$, e) => (String((e as any).path ?? e).replace(/\\/g, '/').endsWith('.docs/task.md') ? { value: true } : { value: false }) as never)
  on('process.run', async () => ({ value: { exitCode: 0, stdout: '[]', stderr: '' } }) as never)
  await $.turn.complete(turn('Step 2 is done. What next?'))
  const r = await $.classic.SessionStart({ source: 'compact', cwd: '/p' })
  const text = (r.additionalContext ?? []).join('\n')
  expect(text).toContain('re-read .docs/task.md')
  expect(text).not.toContain('implementation_plan')
  expect(text).toContain('<<<\nStep 2 is done. What next?\n>>>')
  const plain = await $.classic.SessionStart({ source: 'startup', cwd: '/p' })
  expect(plain.additionalContext ?? []).toEqual([])
})

// A reload mid-compaction leaves the old ticker's status line behind; the next load clears it, or
// picks the count back up while the compaction is still running.
test('a reload clears a frozen compaction status, or resumes a running one', async ($: any, on) => {
  const clock = mock.clock(on, { now: 10_000_000 })
  for (const ev of ['ui.toast', 'ui.invalidate'] as const) on(ev, async () => ({ value: undefined }) as never)
  on('session.start', async (_$, e: any) => ({ cwd: e.cwd }) as never)
  const status: (string | undefined)[] = []
  on('ui.status', async (_$, e: any) => { status.push(e.text); return { value: undefined } as never })
  on('prompt.submit', async (_$, e) => ({ text: e.text }) as never)
  let finish = () => {}
  on('session.compact', async (_$, e) => { await new Promise<void>(r => { finish = r }); return { messages: e.messages } as never })
  const start = () => $.session.start({ cwd: 'x', surface: null, isInteractive: true })

  // No compaction: whatever an earlier load left is cleared.
  await start()
  expect(status).toEqual([undefined])

  // A compaction still running: the count carries on through the reload.
  const done = $.session.compact({ trigger: 'auto', messages: [{ role: 'user', text: 'hi', toolUses: [] }] })
  await clock.advance(2000)
  status.length = 0
  await start()
  await clock.advance(1000)
  expect(status.length).toBeGreaterThan(0)
  expect(status.every(s => s?.includes('Compacting'))).toBe(true)

  // Once it ends the line clears as before.
  finish()
  await done
  await clock.advance(1000)
  expect(status.at(-1)).toBeUndefined()
})

// A compaction whose end is never seen (a reload lost the wait) stops counting after 10 minutes.
test('a compaction never seen to end stops counting after 10 minutes', async ($: any, on) => {
  // The test's own clock, which jumps: mock.clock resolves every 1 s tick on the way, and those 600 took
  // 3.8 s of the 5 s test budget, so the setup's side-by-side checks timed it out (2026-11-17).
  let now = 10_000_000
  const held: (() => void)[] = []
  on('clock.now', async () => ({ value: now }) as never)
  on('clock.sleep', async () => { await new Promise<void>(r => held.push(r)); return { value: undefined } as never })
  const until = async (ok: () => boolean) => { for (let i = 0; i < 500 && !ok(); i++) await tick() }
  const jump = async (ms: number) => { await until(() => held.length > 0); now += ms; held.splice(0).forEach(r => r()) }
  for (const ev of ['ui.toast', 'ui.invalidate'] as const) on(ev, async () => ({ value: undefined }) as never)
  const status: (string | undefined)[] = []
  on('ui.status', async (_$, e: any) => { status.push(e.text); return { value: undefined } as never })
  let finish = () => {}
  on('session.compact', async (_$, e) => { await new Promise<void>(r => { finish = r }); return { messages: e.messages } as never })
  const done = $.session.compact({ trigger: 'auto', messages: MSGS })
  await jump(9 * 60_000)
  await until(() => status.length >= 2)
  expect(status.at(-1)).toBe('Compacting… 540 s')
  await jump(60_000 + 1000)
  await until(() => status.length >= 3)
  expect(status).toEqual(['Compacting… 0 s', 'Compacting… 540 s', undefined])
  finish()
  await done
})
