import { expect, test } from 'claude-code/testing'
import type { On } from 'claude-code'

// Beneath the mod: a tool that always runs, a small context (no compaction notes), and files whose
// length the test sets.
// A file is a line count, or its exact text. What reached the tool beneath lands in `seen`.
function world(on: On, files: Record<string, number | string>, seen: any[] = [], reads: string[] = []) {
  on('session.usage', async () => ({ value: { startedAt: 0, rateLimits: [], context: { tokens: 1000, window: 1_000_000 } } }) as never)
  on('session.cwd', async () => ({ value: '/p' }) as never)
  on('tool.call', async (_$, e) => { seen.push(e); return { result: 'ok' } as never })
  on('fs.read', async (_$, e) => {
    // The engine hands the path on in the platform's form (C:\p\big.php on Windows).
    reads.push(String((e as any).path))
    const path = String((e as any).path).replace(/\\/g, '/')
    const n = Object.entries(files).find(([name]) => path.endsWith(name))?.[1]
    if (n === undefined) throw new Error(`ENOENT ${path}`)
    return { value: typeof n === 'string' ? n : Array.from({ length: n }, (_, i) => `line ${i}`).join('\n') } as never
  })
}

const bash = ($: any, command: string) =>
  $.tool.call({ tool: 'Bash', tool_use_id: `u${Math.random()}`, command })

test('a shell heredoc holding a backslash is refused, with Write as the way instead; any other runs', async ($: any, on) => {
  world(on, {})
  for (const cmd of ["python - <<'EOF'\nre.compile(r'\\d+')\nEOF", 'cat <<-"END" > f\nC:\\x\\y\nEND', 'git commit -F - << MSG\nm\n\\n\nMSG', "cat <<EOF\nx\\\\y"]) {
    expect((await bash($, cmd)).deny).toContain('Write tool')
  }
  for (const cmd of ["cat <<EOF\nx\nEOF", "python - <<'EOF'\nprint(1)\nEOF", 'cat <<-"END" > f\nx\nEND', 'git commit -F - << MSG\nm\nMSG',
    // A backslash outside the heredoc's own text is not what halves.
    'cat <<EOF > C:\\x\\f.txt\nx\nEOF', "cat <<EOF\nx\nEOF\ngrep 'a\\\\b' f",
    'grep "<<" notes.md', "grep -c '<<EOF' x.sh", 'cat <<< "one line"', 'echo $((1<<3))', 'echo $((1 << n))', 'git commit -F msg.txt',
    // A `<<` in a quote, or an arithmetic shift, opens no heredoc whose later text could hold a backslash.
    "grep -c '<<EOF' f\necho C:\\x", 'echo $((1 << n))\necho C:\\x']) {
    expect((await bash($, cmd)).deny).toBeUndefined()
  }
})

test('a suite runner piped into a filter runs with pipefail in front; near-misses run as they are', async ($: any, on) => {
  const seen: any[] = []
  world(on, {}, seen)
  const prefixed = async (cmd: string) => {
    const r = await bash($, cmd)
    expect(r.deny).toBeUndefined()
    expect((r.context ?? []).join('\n')).toContain('pipefail')
    return seen.pop().command
  }
  const untouched = async (cmd: string) => {
    expect((await bash($, cmd)).deny).toBeUndefined()
    expect(seen.pop().command).toBe(cmd)
  }
  for (const cmd of ['pytest -q | tail -5', 'python "$HOME/.claude/install/verify.py" 2>&1 | grep FAIL', 'python ~/.claude/skills/asdev-web-audit/scripts/audit_all.py -q | tail -2', 'claude plugin test mods/asdev | grep pass', 'python test_setup.py | head', 'pytest | tee log', 'echo pipefail; pytest | tail', 'python -m pytest |& tail', 'timeout 300 python -m pytest -q | tail -3', 'uv run pytest | grep FAIL', 'cd x && FOO=1 pytest -q | head', 'time pytest -q | tail -1']) {
    expect(await prefixed(cmd)).toBe(`set -o pipefail; ${cmd}`)
  }
  // Inside compound commands, and behind a path-qualified wrapper or a negation.
  for (const cmd of ['for d in a b; do python -m pytest $d | tail -3; done', 'if true; then python -m pytest | tail; fi', 'if false; then :; else pytest | tail; fi', 'cd skills && { python -m pytest | tail; }', '! python -m pytest | tail', '/usr/bin/env python -m pytest | tail', '$PY -m pytest | tail', '${PY} -m pytest | tail']) {
    expect(await prefixed(cmd)).toBe(`set -o pipefail; ${cmd}`)
  }
  for (const cmd of ['pip show pytest | head -3', 'composer show phpunit/phpunit | grep versions', 'vendor/bin/phpunit --version | head -1', 'python falsify.py --help 2>&1 | grep only', 'python -c "import pytest; print(pytest.__version__)" | head -1', 'bash -o pipefail -c "pytest | tail"', 'python ~/.claude/skills/asdev-web-audit/scripts/code_map.py tests/test_crlf.py | head -40', 'pip install pytest | tail -1', 'python -m pytest --collect-only -q | wc -l', 'pytest --co -q | wc -l', 'npm view jest | head', 'echo ${HOME} | head -1', 'for d in a b; do pip show $d | head -2; done', 'if true; then python -m pytest --collect-only -q | wc -l; fi']) {
    await untouched(cmd)
  }
  for (const cmd of ['set -o pipefail; pytest -q | tail -5', 'pytest -q || echo failed', 'git log | head', 'python quiet.py -- pytest -q', 'grep -c x f | head -1', 'pytest -q > log.txt', 'pytest -q; ls -t logs | head -1', 'grep -n budget install/test_setup.py | head', 'cat verify.py | wc -l']) {
    await untouched(cmd)
  }
})

test('a working document over its cap cannot grow; trimming it passes', async ($: any, on) => {
  const big = `${'x'.repeat(63)}\n`.repeat(16 * 11)
  world(on, { '/p/.docs/handover.md': big, '/p/.docs/task.md': 'short\n', '/p/AGENTS.md': `${big}${big}` })
  const write = (file_path: string, kb: number) =>
    $.tool.call({ tool: 'Write', tool_use_id: `u${Math.random()}`, file_path, content: 'y'.repeat(kb * 1024) })
  const edit = (file_path: string, old_string: string, new_string: string) =>
    $.tool.call({ tool: 'Edit', tool_use_id: `u${Math.random()}`, file_path, old_string, new_string })
  expect((await edit('/p/.docs/handover.md', 'xxxx', 'xxxxx')).deny).toContain('10 kB cap')
  expect((await edit('/p/.docs/handover.md', 'xxxx', 'xx')).deny).toBeUndefined()
  expect((await edit('/p/AGENTS.md', 'xxxx', 'xxxxx')).deny).toContain('20 kB cap')
  expect((await write('/p/.docs/task.md', 16)).deny).toContain('15 kB cap')
  expect((await write('/p/.docs/notes.md', 31)).deny).toContain('30 kB cap')
  expect((await write('C:\\p\\.docs\\brain\\MEMORY.md', 7)).deny).toContain('6 kB cap')
  for (const path of ['/p/.docs/brain/a-hub.md', 'C:\\p\\.docs\\brain\\traps\\deep.md']) {
    const { deny } = await write(path, 6)
    expect(deny).toContain('5 kB cap')
    expect(deny).toContain('one fact')
  }
  for (const [path, kb] of [['/p/.docs/brain/a-hub.md', 5], ['/p/.docs/brain/MEMORY.md', 6], ['/p/.docs/task.md', 15],['/p/.docs/reference/big.md', 59], ['/p/.docs/owner-task.md', 40],
    ['/p/.docs/reference/archive/2026-12/old.md', 90], ['/p/src/notes.md', 90], ['/p/.docs/data.json', 90]] as const) {
    expect((await write(path, kb)).deny).toBeUndefined()
  }
})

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

test('the Read tool is not refused, whole or in part: it limits its own size', async ($: any, on) => {
  world(on, { '/p/big.php': 5000 })
  const read = (input: object) => $.tool.call({ tool: 'Read', tool_use_id: `u${Math.random()}`, ...input })
  expect((await read({ file_path: '/p/big.php' })).deny).toBeUndefined()
  expect((await read({ file_path: '/p/big.php', offset: 1, limit: 200 })).deny).toBeUndefined()
})

test('an Agent call passing model is refused, whatever its type; one without model runs', async ($: any, on) => {
  world(on, {})
  const spawn = (input: object) => $.tool.call({ tool: 'Agent', tool_use_id: `u${Math.random()}`, prompt: 'x', description: 'x', ...input })
  expect((await spawn({ subagent_type: 'opus-medium-executor', model: 'sonnet' })).deny).toContain('without `model`')
  expect((await spawn({ subagent_type: 'sonnet-medium-executor', model: 'opus' })).deny).toBeDefined()
  expect((await spawn({ subagent_type: 'sonnet-medium-executor', model: 'sonnet' })).deny).toBeDefined()
  expect((await spawn({ subagent_type: 'opus-medium-executor' })).deny).toBeUndefined()
  expect((await spawn({ subagent_type: 'general-purpose', model: 'sonnet' })).deny).toContain('without `model`')
  expect((await spawn({ model: 'haiku' })).deny).toContain('the default agent')
  expect((await spawn({ subagent_type: 'general-purpose' })).deny).toBeUndefined()
})

test('a foreground wait loop is refused, with run_in_background and Monitor instead; others run', async ($: any, on) => {
  world(on, {})
  for (const cmd of ['until [ -f done ]; do sleep 5; done', 'while ! grep -q ok log; do sleep 10; done; tail log', 'timeout 300 bash -c "until curl -s x; do sleep 2; done"'.replace(/"/g, ''), 'for i in $(seq 30); do curl -s localhost:8080 && break; sleep 2; done']) {
    expect((await bash($, cmd)).deny).toContain('run_in_background')
  }
  const bg = await $.tool.call({ tool: 'Bash', tool_use_id: 'b', command: 'until [ -f done ]; do sleep 5; done', run_in_background: true })
  expect(bg.deny).toBeUndefined()
  for (const cmd of ['grep -c "until x sleep" notes.md', 'while read l; do echo $l; done < f', 'sleep 1', 'grep -c until a.ts; grep -c sleep a.ts', 'rg -n while.*sleep src/', 'while IFS= read -r u; do curl -s $u; sleep 1; done < urls.txt', 'for f in *.php; do php -l $f; sleep 1; done']) {
    expect((await bash($, cmd)).deny).toBeUndefined()
  }
})

test('cat of a whole file over 1,000 lines is refused, a relative path too; small files and pipes run', async ($: any, on) => {
  // `C:/d/huge.php` is found only once `/c/d/…` is read as drive C (unconverted it is `C:\c\d\…`).
  // The two `*.txt` files end with a newline, as real files do: 1,000 lines is not 1,001.
  const lines = (n: number) => Array.from({ length: n }, (_, i) => `line ${i}\n`).join('')
  world(on, { '/p/big.php': 1001, '/p/small.php': 1000, 'C:/d/huge.php': 1001, '/p/full.txt': lines(1000), '/p/over.txt': lines(1001) })
  expect((await bash($, 'cat C:/p/big.php')).deny).toContain('1001 lines')
  expect((await bash($, 'cat /c/d/huge.php')).deny).toContain('1001 lines')
  expect((await bash($, 'cat "big.php"')).deny).toContain('code_map.py')
  for (const cmd of ['cat -n big.php', 'cat big.php 2>/dev/null']) {
    expect((await bash($, cmd)).deny).toContain('1001 lines')
  }
  expect((await bash($, 'cat over.txt')).deny).toContain('1001 lines')
  for (const cmd of ['cat small.php', 'cat full.txt', 'cat big.php | head -50', 'cat missing.php', 'cat a.php b.php']) {
    expect((await bash($, cmd)).deny).toBeUndefined()
  }
})

test('a Write over a CRLF file keeps CRLF; LF files, new files and Edit are left alone', async ($: any, on) => {
  const seen: any[] = []
  world(on, { '/p/win.php': 'a\r\nb\r\n', '/p/unix.php': 'a\nb\n', '/p/run.sh': 'a\r\nb\r\n' }, seen)
  const write = (file_path: string) => $.tool.call({ tool: 'Write', tool_use_id: `w${Math.random()}`, file_path, content: 'x\ny\r\nz\n' })
  // Said, so a Write meant to turn the file LF is not taken as done.
  expect(((await write('/p/win.php')).context ?? []).join('\n')).toContain('crlf.py --fix --lf')
  expect(seen.pop().content).toBe('x\r\ny\r\nz\r\n')
  expect((await write('/p/unix.php')).context ?? []).toEqual([])
  expect(seen.pop().content).toBe('x\ny\r\nz\n')
  await write('/p/new.php')
  expect(seen.pop().content).toBe('x\ny\r\nz\n')
  // A shell script must stay LF: a Write there may be the fix.
  await write('/p/run.sh')
  expect(seen.pop().content).toBe('x\ny\r\nz\n')
})

test('the PowerShell tool gets the same rules: wait loop, piped runner, whole Get-Content; here-strings run', async ($: any, on) => {
  world(on, { '/p/big.php': 1001 })
  const ps = (command: string) => $.tool.call({ tool: 'PowerShell', tool_use_id: `p${Math.random()}`, command })
  for (const cmd of ['while (-not (Test-Path x)) { Start-Sleep 5 }', 'do { Start-Sleep 5 } while (-not (Test-Path x))', 'do { $r = gh run view; Start-Sleep 5 } until ($r -match "done")', 'for ($i = 0; $i -lt 30; $i++) { if (Test-Path x) { break }; Start-Sleep 2 }', 'foreach ($u in $urls) {\n  if (iwr $u) { break }\n  Start-Sleep 2\n}', 'Write-Host x; while ($true) { if (Test-Path x) { break }; Start-Sleep 1 }', '$r = while ($true) { Start-Sleep 1 }', '$r=do { Start-Sleep 1 } until (Test-Path x)']) {
    expect((await ps(cmd)).deny).toContain('run_in_background')
  }
  // The tool's own instructions give the single-quoted here-string for a commit message; a Windows path's backslash is literal in it.
  for (const cmd of ["git commit -m @'\nmsg\n'@", '$m = @"\nmsg\n"@', "Set-Content C:\\p\\f (@'\nx\\y\n'@)"]) {
    expect((await ps(cmd)).deny).toBeUndefined()
  }
  // `A; if ($?) { B }` is the chaining this tool's own instructions give.
  for (const cmd of ['pytest | Select-Object -Last 5', 'python -m pip list; if ($?) { python -m pytest | Select-Object -Last 5 }', 'cmd /c "python -m pytest" | Select-Object -Last 5', '& $py -m pytest | Select-Object -Last 5']) {
    expect((await ps(cmd)).deny).toContain('quiet.py')
  }
  expect((await ps('Get-Content big.php')).deny).toContain('1001 lines')
  for (const cmd of ['Get-Content big.php -TotalCount 50', 'Start-Sleep 2', 'git log | Select-Object -First 3', 'Select-String -Path C:\\p\\test_setup.py -Pattern x | Select-Object -First 3', 'foreach ($f in $files) { php -l $f; Start-Sleep 1 }', 'Get-Content C:/x/do.txt -Tail 5; Start-Job { Start-Sleep 1 }', 'foreach ($x in $y) { if ($x) { break } }; Get-Date; Invoke-Command { Start-Sleep 1 }', 'Get-ChildItem C:/while/x; Start-Sleep 1', 'git config user.email "user@"\ngit log -1', 'Write-Host "mail me @"\nWrite-Host b', 'Write-Output user@"\nline two"', 'Write-Output while ($x) { Start-Sleep 1 }', "Write-Host 'a#b @'\nWrite-Host c", 'Write-Host a#b@"\nx"', 'if ($?) { git log | Select-Object -First 3 }', 'cmd /c "dir" | Select-Object -First 3', '& $py -m pip list | Select-Object -First 3', '$deps = Get-Content requirements.txt; $deps -match "pytest" | Select-Object -First 3', '$log -notmatch "test_guard.py" | Select-Object -Last 3']) {
    expect((await ps(cmd)).deny).toBeUndefined()
  }
})
