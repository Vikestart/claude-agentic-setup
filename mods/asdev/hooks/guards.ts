// What the mod still does to a tool call: it protects the owner's list. It refuses and never rewrites:
// auto mode cannot review a call that a hook changes afterwards.
// A guard that throws is skipped by the engine (fails open).

const AUDIT = '~/.claude/skills/asdev-web-audit/scripts'

type Input = Record<string, unknown>
// The caller's `$.fs.read`: the engine does not let `$` cross an import.
type ReadFile = (path: string) => Promise<string>

// The owner's list: an item leaves only on the owner's word, through owner_tasks.py, and only the
// owner ticks. Its reading of an item is owner_tasks.py's (`items`, `lost`); keep the two alike.
const OWNER_FILE = /(^|[\\/])\.docs[\\/]owner-task\.md$/i
const OWNER_ITEM = /^(\s*)[-*] \[([ xX])\] (.*)$/

type OwnerItem = { ticked: boolean; text: string }

function ownerItems(text: string): OwnerItem[] {
  const lines = text.split(/\r?\n/)
  const depth = (l: string) => l.length - l.trimStart().length
  return lines.flatMap((line, i) => {
    const m = OWNER_ITEM.exec(line)
    if (!m) return []
    const body: string[] = []
    for (const l of lines.slice(i + 1)) {
      if (!l.trim()) continue
      if (depth(l) <= m[1].length || OWNER_ITEM.test(l)) break
      body.push(l)
    }
    return [{ ticked: m[2] !== ' ', text: [m[3], ...body].join(' ').split(/\s+/).filter(Boolean).join(' ') }]
  })
}

// `longer` is `text` with more added after it; the full stop it ended on may have given way.
function extended(text: string, longer: string) {
  const stem = text.replace(/[.!?;:,]+$/, '')
  return longer.startsWith(stem) && (longer.length === stem.length || ' (.!?;:,'.includes(longer[stem.length]))
}

// Pairs each old item with its counterpart: the same words first, then those words with more added,
// an item with the same tick preferred. `added` is what has no old counterpart.
function counterparts(old: OwnerItem[], now: OwnerItem[]) {
  const added = [...now]
  const pairs = old.map(was => ({ was, is: undefined as OwnerItem | undefined }))
  const longestFirst = [...pairs].sort((a, b) => b.was.text.length - a.was.text.length)
  for (const same of [(a: string, b: string) => a === b, extended]) {
    for (const ticks of [true, false]) {
      for (const p of longestFirst) {
        if (p.is) continue
        const at = added.findIndex(n => same(p.was.text, n.text) && (!ticks || n.ticked === p.was.ticked))
        if (at >= 0) p.is = added.splice(at, 1)[0]
      }
    }
  }
  return { pairs, added }
}

const lf = (v: unknown) => String(v ?? '').replace(/\r\n/g, '\n')

// The file's text once the Edit or Write has run; undefined when the Edit matches nothing (the tool
// itself says why).
function edited(tool: string, input: Input, old: string): string | undefined {
  if (tool !== 'Edit') return lf(input.content)
  const from = lf(input.old_string)
  const at = from ? old.indexOf(from) : -1
  if (at < 0) return undefined
  return input.replace_all ? old.split(from).join(lf(input.new_string))
    : old.slice(0, at) + lf(input.new_string) + old.slice(at + from.length)
}

// The main folder of the linked worktree `root` is in, from its `.git` file
// (`gitdir: <main>/.git/worktrees/<name>`); undefined for a main checkout, whose `.git` is a folder
// (the read fails), and for a submodule (`/.git/modules/`).
async function worktreeMain(root: string, readFile: ReadFile): Promise<string | undefined> {
  let text = ''
  try {
    text = await readFile(`${root}.git`)
  } catch {
    return undefined
  }
  let gitdir = /^gitdir:\s*(.+?)\s*$/m.exec(text)?.[1]?.replace(/\\/g, '/')
  if (!gitdir) return undefined
  if (!/^([A-Za-z]:|\/)/.test(gitdir)) gitdir = `${root.replace(/\\/g, '/')}${gitdir}`
  const at = gitdir.search(/\/\.git\/worktrees\/[^/]+\/?$/)
  if (at < 0) return undefined
  // A relative gitdir (worktree.useRelativePaths) is resolved here: `a/b/../c` -> `a/c`.
  const parts: string[] = []
  for (const p of gitdir.slice(0, at).split('/')) {
    if (p === '..' && parts.length > 1) parts.pop()
    else if (p !== '.') parts.push(p)
  }
  return parts.join('/')
}

// The owner's list is ONE live file, the main folder's: a linked worktree's copy is a stale snapshot
// (`owner_tasks.py --sync` refreshes it before a docs commit), so reading or changing it would miss
// the owner's ticks and `You (` lines. Read stays allowed until the main folder has a list, so the
// one-time copy over is still possible.
async function worktreeList(tool: string, input: Input, readFile: ReadFile) {
  const path = String(input.file_path ?? '')
  const m = OWNER_FILE.exec(path)
  if (!m) return undefined
  const main = await worktreeMain(path.slice(0, m.index + m[1].length), readFile)
  if (main === undefined) return undefined
  const live = `${main}/.docs/owner-task.md`
  let moved = true
  try {
    await readFile(live)
  } catch {
    moved = false
  }
  const why = `${path} is a worktree's snapshot of the owner's list; the live list, for every chat and the dashboard, `
    + `is the main folder's: ${live}.`
  if (moved) {
    return `Refused: ${why} ${tool === 'Read' ? 'Read' : 'Edit'} that one instead. The main folder commits the list `
      + 'and its archive; leave them out of this worktree\'s commits.'
  }
  if (tool === 'Read') return undefined
  const docs = live.slice(0, -'/owner-task.md'.length)
  const here = path.slice(0, -'/owner-task.md'.length)
  return `Refused: ${why} The main folder has no list yet. If the main folder's branch (or its upstream) already `
    + 'has the list, update the main folder (pull or merge) instead of copying. Otherwise create its `.docs` '
    + `(\`mkdir -p "${docs}"\`) and copy this file AND this worktree's archive owner-task.md files there `
    + `(\`cp "${path}" "${live}"\`; each \`${here}/reference/archive/<YYYY-MM>/owner-task.md\` to the same path under `
    + `"${docs}"), then Read and edit that one. A copied, untracked list must be moved aside before the main `
    + 'folder later pulls a branch that tracks it (git refuses to overwrite it).'
}

async function ownerList(tool: string, input: Input, readFile: ReadFile) {
  const path = String(input.file_path ?? '')
  if (!OWNER_FILE.test(path)) return undefined
  const there = await worktreeList(tool, input, readFile)
  if (there) return there
  let old = ''
  try {
    old = lf(await readFile(path))
  } catch {
    // A new list: nothing to lose.
    return undefined
  }
  const now = edited(tool, input, old)
  if (now === undefined) return undefined
  const { pairs, added } = counterparts(ownerItems(old), ownerItems(now))
  const script = `python ${AUDIT}/owner_tasks.py --path <project> --done "<words>"`
  const gone = pairs.find(p => !p.is)?.was.text
  if (gone !== undefined) {
    return `Refused: this would remove or reword an item on the owner's list ("${gone.slice(0, 80)}"). It leaves `
      + `only when the owner confirms it done (\`${script}\`) or says to drop it (\`--drop\`). To update it, `
      + 'keep its words and add an indented line after its last line.'
  }
  if (pairs.some(p => p.is?.ticked !== p.was.ticked) || added.some(i => i.ticked)) {
    return `Refused: only the owner ticks or unticks an item on their list. When they say it is done: \`${script}\`.`
  }
  const comments = (t: string) => t.split('<!--').length
  if (comments(now) > comments(old)) {
    return 'Refused: an HTML comment would hide lines on the owner\'s list. Write it as plain text.'
  }
  // A `You (` line is the owner's own word, written only from their dashboard. Each one the edit
  // leaves must already be in the file as often, so moving an item with its lines still passes.
  const had = new Map<string, number>()
  for (const l of ownerLines(old)) had.set(l, (had.get(l) ?? 0) + 1)
  for (const l of ownerLines(now)) {
    const n = had.get(l) ?? 0
    if (n === 0) {
      return 'Refused: a `You (` line on the owner\'s list is the owner\'s own word, written only from their '
        + 'dashboard. Reply on an indented line beneath it, in your own words '
        + `(\`python ${AUDIT}/owner_tasks.py --path <project> --inbox\` says what each one asks).`
    }
    had.set(l, n - 1)
  }
  return undefined
}

// The owner's line exactly as owner_tasks.py's YOU counts it (`You (YYYY-MM-DD): ...`, any indent),
// plus the list-marker forms; "You (or your partner) need to ..." is a chat's ordinary sentence.
const OWNER_YOU = /^\s*(?:[-*+]\s+)?You \(\d{4}-\d{2}-\d{2}\): /
const ownerLines = (text: string) => text.split('\n').filter(l => OWNER_YOU.test(l)).map(l => l.trim())

// Called from compaction.ts's tool.call hook: the engine takes one unmatched tool.call hook per
// plugin, and hooks with a `{ tool }` matcher passed every test but never fired in the app (live
// check, 2026-10-02). Returns why the call is refused, or nothing when it may run.
export async function refusal(tool: string, input: unknown, readFile: ReadFile): Promise<string | undefined> {
  const call = (input ?? {}) as Input
  // Only the owner list's path is ever read further (worktreeList tests it first).
  if (tool === 'Read') return worktreeList(tool, call, readFile)
  if (tool === 'Edit' || tool === 'Write') return ownerList(tool, call, readFile)
  return undefined
}
