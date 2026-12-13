@@@ mods/asdev/hooks/guards.ts
name: a chat may write a You line
expect: (fail) only the owner writes a `You (` line
<<<<<<< OLD
    if (n === 0) {
======= NEW
    if (false) {
>>>>>>> END

name: a copied You line counts as already there
expect: (fail) only the owner writes a `You (` line
<<<<<<< OLD
    had.set(l, n - 1)
======= NEW
    had.set(l, n)
>>>>>>> END

name: any line starting You ( counts as the owner's
expect: (fail) only the owner writes a `You (` line
<<<<<<< OLD
const OWNER_YOU = /^\s*(?:[-*+]\s+)?You \(\d{4}-\d{2}-\d{2}\): /
======= NEW
const OWNER_YOU = /^\s*(?:[-*+]\s+)?You \(/
>>>>>>> END

name: Read of a worktree's owner list is not checked
expect: (fail) a linked worktree's owner list is refused for Read, Edit and Write
<<<<<<< OLD
  Read: (input, readFile) => worktreeList('Read', input, readFile),
======= NEW
>>>>>>> END

name: a worktree's owner list may be edited
expect: (fail) a linked worktree's owner list is refused for Read, Edit and Write
<<<<<<< OLD
  const there = await worktreeList(tool, input, readFile)
======= NEW
  const there = undefined
>>>>>>> END

name: Read is refused before the list has moved so it cannot be copied over
expect: (fail) a linked worktree's owner list is refused for Read, Edit and Write
<<<<<<< OLD
  if (tool === 'Read') return undefined
======= NEW
>>>>>>> END

name: a submodule counts as a linked worktree
expect: (fail) a linked worktree's owner list is refused for Read, Edit and Write
<<<<<<< OLD
  const at = gitdir.search(/\/\.git\/worktrees\/[^/]+\/?$/)
======= NEW
  const at = gitdir.search(/\/\.git\/(?:worktrees|modules)\/[^/]+\/?$/)
>>>>>>> END

name: every Read looks for a .git file first
expect: (fail) a linked worktree's owner list is refused for Read, Edit and Write
<<<<<<< OLD
  const path = String(input.file_path ?? '')
  const m = OWNER_FILE.exec(path)
  if (!m) return undefined
  const main = await worktreeMain(path.slice(0, m.index + m[1].length), readFile)
======= NEW
  const path = String(input.file_path ?? '')
  await readFile(`${path.replace(/[^\\/]*$/, '')}.git`).catch(() => '')
  const m = OWNER_FILE.exec(path)
  if (!m) return undefined
  const main = await worktreeMain(path.slice(0, m.index + m[1].length), readFile)
>>>>>>> END

name: the move refusal says only to copy the list
expect: (fail) a linked worktree's owner list is refused for Read, Edit and Write
<<<<<<< OLD
  return `Refused: ${why} The main folder has no list yet. If the main folder's branch (or its upstream) already `
    + 'has the list, update the main folder (pull or merge) instead of copying. Otherwise create its `.docs` '
    + `(\`mkdir -p "${docs}"\`) and copy this file AND this worktree's archive owner-task.md files there `
======= NEW
  return `Refused: ${why} The main folder has no list yet: copy this file there once `
    + `(\`mkdir -p "${docs}"\`) and copy this file there `
>>>>>>> END

name: a moved worktree list's refusal still advises --sync before a commit
expect: (fail) a linked worktree's owner list is refused for Read, Edit and Write
<<<<<<< OLD
    return `Refused: ${why} ${tool === 'Read' ? 'Read' : 'Edit'} that one instead. The main folder commits the list `
      + 'and its archive; leave them out of this worktree\'s commits.'
======= NEW
    return `Refused: ${why} ${tool === 'Read' ? 'Read' : 'Edit'} that one instead (\`--sync\` refreshes the snapshot `
      + 'just before a docs commit).'
>>>>>>> END
