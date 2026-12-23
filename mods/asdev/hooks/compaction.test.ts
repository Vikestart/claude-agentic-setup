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
  expect(text).toContain('the working documents your task uses (.docs/task.md)')
  expect(text).not.toContain('implementation_plan')
  expect(text).toContain('Where the summary is newer, the summary wins')
  expect(text).toContain('<<<\nStep 2 is done. What next?\n>>>')
  const plain = await $.classic.SessionStart({ source: 'startup', cwd: '/p' })
  expect(plain.additionalContext ?? []).toEqual([])
})

// No toast, status line or band row while one runs (owner, 2026-12-23); the band redraws once it ends.
test('a compaction shows nothing, and redraws the band when it ends', async ($: any, on) => {
  mock.clock(on)
  const shown: string[] = []
  for (const ev of ['ui.toast', 'ui.status', 'ui.invalidate'] as const) on(ev, async () => { shown.push(ev); return { value: undefined } as never })
  let finish: (() => void) | undefined
  on('session.compact', async (_$, e) => { await new Promise<void>(r => { finish = r }); return { messages: e.messages } as never })
  const done = $.session.compact({ trigger: 'auto', messages: MSGS })
  for (let i = 0; i < 500 && !finish; i++) await tick()
  expect(finish).toBeDefined()
  expect(shown).toEqual([])
  finish!()
  await done
  expect(shown).toEqual(['ui.invalidate'])
})
