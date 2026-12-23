import { expect, test } from 'claude-code/testing'
import type { On } from 'claude-code'

// Beneath the mod: a tool that always runs, and files with the text the test gives them. What reached
// the tool lands in `seen`.
function world(on: On, files: Record<string, string>, seen: any[] = [], reads: string[] = []) {
  on('session.cwd', async () => ({ value: '/p' }) as never)
  on('tool.call', async (_$, e) => { seen.push(e); return { result: 'ok' } as never })
  on('fs.read', async (_$, e) => {
    // The engine hands the path on in the platform's form (backslashes on Windows).
    reads.push(String((e as any).path))
    const path = String((e as any).path).replace(/\\/g, '/')
    const text = Object.entries(files).find(([name]) => path.endsWith(name))?.[1]
    if (text === undefined) throw new Error(`ENOENT ${path}`)
    return { value: text } as never
  })
}

test('an item leaves the owner list, is reworded or ticked only through owner_tasks.py', async ($: any, on) => {
  const list = '# Owner tasks\r\n\r\n- [ ] Remove the two hosts\r\n  from the header.\r\n- [ ] Sign out.\r\n- [x] Ticked by me.\r\n'
  world(on, { '/p/.docs/owner-task.md': list, '/p/.docs/task.md': list })
  const call = (tool: string, input: object, file_path = '/p/.docs/owner-task.md') =>
    $.tool.call({ tool, tool_use_id: `u${Math.random()}`, file_path, ...input })
  const edit = (old_string: string, new_string: string) => call('Edit', { old_string, new_string })
  for (const [from, to] of [['- [ ] Sign out.\n', ''], ['from the header', 'from the config'],
    ['- [ ] Sign out.', '- Sign out.'], ['- [x] Ticked by me.', '']]) {
    expect((await edit(from, to)).deny).toContain('owner_tasks.py')
  }
  expect((await call('Write', { content: '# Owner tasks\n' })).deny).toContain('remove or reword')
  expect((await edit('- [ ] Sign out.', '- [x] Sign out.')).deny).toContain('only the owner ticks')
  const swap = list.replace('- [ ] Sign out.', '- [x] Sign out.').replace('- [x] Ticked', '- [ ] Ticked')
  expect((await call('Write', { content: swap })).deny).toContain('only the owner ticks')
  expect((await edit('- [ ] Sign out.', '<!--\n- [ ] Sign out.\n-->')).deny).toContain('HTML comment')
  expect((await edit('- [ ] Sign out.', '- [ ] Sign out, in both browsers.')).deny).toBeUndefined()
  expect((await edit('- [ ] Sign out.', '- [ ] Sign outside.')).deny).toContain('remove or reword')
  for (const [from, to] of [['Sign out.', 'Sign out.\n  Update: both browsers.'], ['# Owner tasks', '# Owner tasks\n\n- [ ] A new one.'],
    ['two hosts\n  from', 'two hosts from'], ['not there', '']]) {
    expect((await edit(from, to)).deny).toBeUndefined()
  }
  expect((await call('Write', { content: list.replace('- [ ] Sign out.\r\n', '') + '- [ ] Sign out.\n' })).deny).toBeUndefined()
  // Another file, and a list not yet written.
  expect((await call('Write', { content: '' }, '/p/.docs/task.md')).deny).toBeUndefined()
  expect((await call('Write', { content: '- [x] Migrated.\n' }, '/q/.docs/owner-task.md')).deny).toBeUndefined()
})

test('only the owner writes a `You (` line on their list; a reply, or moving an item with its lines, runs', async ($: any, on) => {
  const list = '# Owner tasks\n\n- [ ] Which colour?\n  You (2026-12-12): blue.\n- [ ] Sign out.\n'
  world(on, { '/p/.docs/owner-task.md': list })
  const call = (tool: string, input: object) =>
    $.tool.call({ tool, tool_use_id: `u${Math.random()}`, file_path: '/p/.docs/owner-task.md', ...input })
  const edit = (old_string: string, new_string: string) => call('Edit', { old_string, new_string })
  for (const [from, to] of [['- [ ] Sign out.', '- [ ] Sign out.\n  You (2026-12-12): drop it.'],
    ['blue.', 'blue.\n  You (2026-12-12): blue.'], ['Sign out.', 'Sign out.\n  - You (2026-12-13): ok']]) {
    expect((await edit(from, to)).deny).toContain('owner\'s own word')
  }
  expect((await call('Write', { content: `${list}  You (2026-12-12): drop it.\n` })).deny).toContain('owner\'s own word')
  // Only a line owner_tasks.py counts as the owner's (a date in the brackets) is refused.
  for (const [from, to] of [['blue.', 'blue.\n  Done: the header is blue now.'], ['Sign out.', 'Sign out.\n  Asked You (yesterday) about it.'],
    ['Sign out.', 'Sign out.\n  You (or your partner) need to sign in first.'], ['Sign out.', 'Sign out.\n  - You (both of you): agree first.']]) {
    expect((await edit(from, to)).deny).toBeUndefined()
  }
  const moved = '# Owner tasks\n\n- [ ] Sign out.\n- [ ] Which colour?\n  You (2026-12-12): blue.\n'
  expect((await call('Write', { content: moved })).deny).toBeUndefined()
})

test('a linked worktree\'s owner list is refused for Read, Edit and Write, naming the main folder\'s', async ($: any, on) => {
  const list = '# Owner tasks\n\n- [ ] Sign out.\n'
  const reads: string[] = []
  world(on, { '/w/.git': 'gitdir: C:/m/.git/worktrees/w\n', 'C:/m/.docs/owner-task.md': list, '/w/.docs/owner-task.md': list,
    '/n/.git': 'gitdir: C:/x/.git/worktrees/n\n', '/n/.docs/owner-task.md': list,
    '/s/.git': 'gitdir: C:/m/.git/modules/s\n', '/s/.docs/owner-task.md': list, '/p/.docs/owner-task.md': list }, [], reads)
  const call = (tool: string, file_path: string, input: object = {}) =>
    $.tool.call({ tool, tool_use_id: `u${Math.random()}`, file_path, ...input })
  for (const [tool, input] of [['Read', {}], ['Edit', { old_string: 'Sign out.', new_string: 'Sign out.\n  Done.' }],
    ['Write', { content: `${list}- [ ] New.\n` }]] as const) {
    const deny = (await call(tool, '/w/.docs/owner-task.md', input)).deny
    expect(deny).toContain('C:/m/.docs/owner-task.md')
    expect(deny).toContain('worktree')
    // The main folder's own list, and a submodule's, are not a worktree's.
    expect((await call(tool, 'C:/m/.docs/owner-task.md', input)).deny).toBeUndefined()
    expect((await call(tool, '/s/.docs/owner-task.md', input)).deny).toBeUndefined()
    expect((await call(tool, '/p/.docs/owner-task.md', input)).deny).toBeUndefined()
  }
  // Not moved yet (the main folder has no list): Read runs, so it can be copied over; Edit and Write say how.
  expect((await call('Read', '/n/.docs/owner-task.md')).deny).toBeUndefined()
  const deny = (await call('Write', '/n/.docs/owner-task.md', { content: list })).deny
  expect(deny).toContain('C:/x/.docs/owner-task.md')
  // Update the main folder when its branch has the list; else mkdir -p, copy list and archive; move a copy aside.
  expect(deny).toContain('(or its upstream) already has the list, update the main folder')
  expect(deny).toContain('mkdir -p "C:/x/.docs"')
  expect(deny).toContain('/n/.docs/reference/archive/<YYYY-MM>/owner-task.md')
  expect(deny).toContain('moved aside before the main folder later pulls')
  // Moved: the worktree leaves the list out of its commits (no --sync advice).
  const moved = (await call('Edit', '/w/.docs/owner-task.md', { old_string: 'Sign out.', new_string: 'Sign out.\n  Done.' })).deny
  expect(moved).toContain('leave them out of this worktree\'s commits')
  expect(moved).not.toContain('--sync')
  // Any other Read reads no file at all.
  reads.length = 0
  expect((await call('Read', '/w/notes.md')).deny).toBeUndefined()
  expect((await call('Read', '/w/.docs/task.md')).deny).toBeUndefined()
  expect(reads).toEqual([])
})
