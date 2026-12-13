// Enforced rules: each guard refuses what a CLAUDE.shared.md rule
// forbids and says what to do instead, so the rule no longer needs to be read to be kept.
// Main chat and subagents alike. A guard that throws is skipped by the engine (fails open).

const AUDIT = '~/.claude/skills/asdev-web-audit/scripts'
// Measured 2026-10-01: whole reads of 1,000+ line files were among the largest repeated contexts.
// Only the shell's `cat`/`type`/`Get-Content` is checked since 2026-11-29: the Read tool limits its own size.
const BIG_FILE = 1000
const LF_ONLY = /\.(sh|bash|zsh|sql)$/i
// Matched against the program actually run and its arguments (see `program`), never a word in the
// arguments: `pip install pytest`, `code_map.py tests/test_crlf.py` run no suite.
const RUNNER = /^(?:\S*[\\/])?(pytest|py\.test|phpunit|unittest|audit_all\.py|self_test\.py|verify\.py|falsify\.py|test_\w+\.py|\w+_test\.py)(\.exe|\.bat)?(\s|$)|^(npm|yarn|pnpm)(\.cmd)?\s+(run\s+)?test\b|^bun\s+test\b|^node(\.exe)?\s+--test\b|^claude\s+plugin\s+test\b/i
// Collecting, or naming the version or usage, runs no suite.
const NOT_A_RUN = /(^|\s)--(collect-only|co|version|help)\b/
// `tee` too: `runner | tee log` reports tee's exit code. PowerShell's own filters for its tool.
const FILTER = /^\s*(head|tail|grep|egrep|rg|sort|uniq|wc|cut|awk|sed|less|more|tee|Select-Object|select|Select-String|sls|Sort-Object|Measure-Object|Out-String|findstr)\b/i
// Run their next word: `timeout 300 pytest`, `uv run pytest`, `& pytest` (PowerShell's call operator).
const WRAPPER = /^(env|time|nohup|exec|command|sudo|npx|bunx|&)$/
// Shell grammar before a command: `if …; then cmd`, `for …; do cmd`, `! cmd`.
const KEYWORD = /^(if|then|elif|else|do|while|until|!)$/
const RUN_VERB = /^(uv|poetry|pipenv|pdm|hatch)$/
const PYTHON = /^(python[\d.]*|py)(\.exe)?$/i
// A variable followed by an operator is a value being compared or split, not an interpreter run:
// `$deps -match "pytest" | Select-Object` filters a list.
const PS_OPERATOR = /^-[ci]?(eq|ne|gt|ge|lt|le|like|notlike|match|notmatch|contains|notcontains|in|notin|replace|split|join|is|isnot|as|and|or|xor|f)$/i

// The command's text outside quotes, with each quoted stretch blanked to spaces: a `<<` or `|` in a
// quoted argument (a grep pattern, a message) is not the shell's. PowerShell escapes with a
// backtick, so a backslash there is a path character.
function unquoted(cmd: string, ps = false): string {
  let out = ''
  let quote = ''
  const esc = ps ? '`' : '\\'
  for (let i = 0; i < cmd.length; i++) {
    const c = cmd[i]
    if (quote) {
      if (c === esc && quote === '"') { out += '  '; i++; continue }
      if (c === quote) quote = ''
      out += ' '
    } else if (c === esc) {
      out += '  '
      i++
    } else if (c === '"' || c === "'") {
      quote = c
      out += ' '
    } else out += c
  }
  return out
}

// The text of each heredoc in a command: from the line after `<<EOF`, `<<-EOF`, `<< 'EOF'` or
// `<<"EOF"` to the line that is the word alone; not `<<<` (a one-line here-string) nor `$((1 << 3))`.
// The delimiter's quotes are blanked by `unquoted`, so a word or a quote may follow.
export function heredocBodies(cmd: string): string[] {
  // Arithmetic `$((1 << n))` / `(( x << 2 ))` shifts, not a heredoc.
  const plain = unquoted(cmd).replace(/\(\([^)]*\)\)/g, m => ' '.repeat(m.length))
  const bodies: string[] = []
  for (const m of plain.matchAll(/(?<!<)<<(?!<)(-?)/g)) {
    const at = (m.index ?? 0) + m[0].length
    const word = /^\s*['"]?([A-Za-z_]\w*)/.exec(cmd.slice(at))?.[1]
    if (!word) continue
    const nl = cmd.indexOf('\n', at)
    const lines = nl < 0 ? [] : cmd.slice(nl + 1).split('\n')
    const end = lines.findIndex(l => (m[1] ? l.replace(/^\t+/, '') : l).replace(/\r$/, '') === word)
    bodies.push((end < 0 ? lines : lines.slice(0, end)).join('\n'))
  }
  return bodies
}

// A suite runner piped into a filter loses the runner's exit code (the pipe reports the filter's),
// so a red run reads green.
export function pipesRunner(cmd: string, ps = false): boolean {
  const plain = unquoted(cmd, ps)
  // Set as a shell option, not merely mentioned (`echo pipefail; …`).
  if (/(^|[;&\s])(set\s+-[a-z]*o\s+pipefail|-o\s+pipefail)\b/.test(plain)) return false
  // `|&` pipes stderr too (bash); `||` is no pipe.
  const pipe = ps ? /(?<!\|)\|(?!\|)/g : /(?<!\|)\|(?!\|)&?/g
  let start = 0
  for (const p of plain.matchAll(pipe)) {
    const at = p.index ?? 0
    // Only the command right before the pipe: in `runner; ls | head` the pipe is not the runner's. A
    // block's `{` starts one too (`if ($?) { runner | …`); a variable's `${` does not.
    const cut = Math.max(...[...plain.slice(start, at).matchAll(/;|&&|\|\||\n|\(|(?<!\$)\{|(?<![<>&])&(?![&>])/g)].map(m => (m.index ?? 0) + m[0].length), 0)
    // The raw text, so a quoted path still names its runner (`python "$HOME/…/verify.py"`).
    const before = cmd.slice(start + cut, at)
    start = at + p[0].length
    const after = plain.slice(start).split(/(?<!\|)\|(?!\|)/)[0]
    if (FILTER.test(after) && RUNNER.test(program(before)) && !NOT_A_RUN.test(before)) return true
  }
  return false
}

// The program a command runs, with its arguments: past variable assignments and wrappers, and an
// interpreter's script or module (`python -m pytest`, `python "$HOME/…/verify.py"`) taken as the
// program; inline code (`python -c "import pytest…"`) is no program name. A variable as the program
// (`& $py -m pytest`) is read as an interpreter, and `cmd /c "…"` as the command it runs. Quotes are
// dropped from each word.
function program(cmd: string): string {
  const words = (cmd.match(/(?:"[^"]*"|'[^']*'|[^\s"'])+/g) ?? []).map(w => w.replace(/["']/g, ''))
  let i = 0
  while (i < words.length) {
    const w = words[i]
    const base = w.replace(/^.*[\\/]/, '')
    if (/^\w+=/.test(w) || WRAPPER.test(base) || KEYWORD.test(w)) i++
    else if (/^cmd(\.exe)?$/i.test(base) && /^\/[ck]$/i.test(words[i + 1] ?? '')) return program(words.slice(i + 2).join(' '))
    else if (w === 'timeout') {
      for (i++; words[i]?.startsWith('-'); i++);
      i++
    } else if (RUN_VERB.test(w) && words[i + 1] === 'run') i += 2
    else if (PYTHON.test(base) || (/^\$[\w:{}]+$/.test(w) && !PS_OPERATOR.test(words[i + 1] ?? ''))) {
      // Options up to the script; `-m` names the module run, `-W`/`-X` take a value.
      for (i++; words[i]?.startsWith('-'); i++) {
        if (words[i] === '-m') { i++; break }
        if (/^-[WX]$/.test(words[i])) i++
      }
      break
    } else break
  }
  return words.slice(i).join(' ')
}

type Input = Record<string, unknown>
// The caller's `$.fs.read`: the engine does not let `$` cross an import.
type ReadFile = (path: string) => Promise<string>
// Each returns the refusal, or nothing when the call may run.
type Check = (input: Input, readFile: ReadFile) => string | undefined | Promise<string | undefined>

// A wait loop in the foreground: the turn sits idle, the owner cannot interject, and repeated polls
// each re-read the whole context (1,432 such waits mined 2026-10-02).
// Bash: a `while`/`until` whose `do … done` body sleeps (not `while read`, a batch over input), or a
// `for` whose body sleeps and breaks (a retry poll). PowerShell: the same over `{ … }` bodies.
// Separate commands that merely name the words (`grep -c until f; grep -c sleep f`) are not loops.
export function waitLoop(cmd: string, ps = false): boolean {
  const plain = unquoted(cmd, ps)
  if (ps) return psWaitLoop(plain)
  const body = String.raw`\bdo\b((?:(?!\bdone\b)[\s\S])*)\bdone\b`
  for (const m of plain.matchAll(new RegExp(String.raw`\b(while|until)\b(?![^;\n]*\bread\b)[^;\n]*[;\n]\s*` + body, 'g'))) {
    if (/\bsleep\b/.test(m[2])) return true
  }
  for (const m of plain.matchAll(new RegExp(String.raw`\bfor\b[^;\n]*[;\n]\s*` + body, 'g'))) {
    if (/\bsleep\b/.test(m[1]) && /\bbreak\b/.test(m[1])) return true
  }
  return false
}

// The text inside the balanced `open … close` group that starts at `at` (after whitespace), and the
// index past it; undefined when none starts there or it never closes.
function group(s: string, at: number, open: string, close: string): [string, number] | undefined {
  while (/\s/.test(s[at] ?? '')) at++
  if (s[at] !== open) return undefined
  for (let i = at, depth = 0; i < s.length; i++) {
    if (s[i] === open) depth++
    else if (s[i] === close && --depth === 0) return [s.slice(at + 1, i), i + 1]
  }
  return undefined
}

// Only a loop statement counts, and only its own body: a `do` inside a path (`C:/x/do.txt`), or a
// sleep in a later script block (`foreach (…) { … break }; Start-Job { Start-Sleep 1 }`), is none.
function psWaitLoop(plain: string): boolean {
  for (const m of plain.matchAll(/(?<=(?:^|[;\n{}(=])\s*(?::\w+\s+)?)(do|while|for|foreach)\b/gi)) {
    const kw = m[1].toLowerCase()
    let at = (m.index ?? 0) + m[0].length
    if (kw !== 'do') {
      const cond = group(plain, at, '(', ')')
      if (!cond) continue
      at = cond[1]
    }
    const body = group(plain, at, '{', '}')
    if (!body || (kw === 'do' && !/^\s*(while|until)\b/i.test(plain.slice(body[1])))) continue
    if (/\b(Start-Sleep|sleep)\b/i.test(body[0]) && (!kw.startsWith('for') || /\bbreak\b/i.test(body[0]))) return true
  }
  return false
}

// `cat <one file>` and nothing else (a `-n`, a stderr redirect allowed): the shell's whole-file
// read, which the Read tool's own size limit would not stop. PowerShell's `Get-Content` and its aliases too.
const CAT = /^\s*(?:cat|type|gc|Get-Content)\s+(?:-(?:n|A|Raw|Path|LiteralPath)\s+)*(?:"([^"]+)"|'([^']+)'|([^\s|;&<>]+))\s*(?:2>(?:&1|\/dev\/null|\$null))?\s*$/i

// Git Bash's `/c/Users/…` is `C:/Users/…` to the file API.
function nativePath(path: string): string {
  return path.replace(/^\/([a-zA-Z])\//, (_, d: string) => `${d.toUpperCase()}:/`)
}

async function tooBig(path: string, readFile: ReadFile): Promise<number | undefined> {
  let lines = 0
  try {
    const text = await readFile(path)
    // A final newline ends the last line; it does not start another.
    lines = text.split('\n').length - (text.endsWith('\n') ? 1 : 0)
  } catch {
    // Missing or unreadable: the tool itself says why.
    return undefined
  }
  return lines > BIG_FILE ? lines : undefined
}

function bigRefusal(path: string, lines: number): string {
  return `Refused: ${path} has ${lines} lines, and a whole read is re-read on every later turn. `
    + `Find what you need with \`python ${AUDIT}/code_map.py <file>\` and show it with `
    + `\`${AUDIT}/code_show.py\`, or Read a line range (offset and limit).`
}

// The Bash and PowerShell tools: the same rules, each in its shell's syntax.
async function shell(input: Input, readFile: ReadFile, ps: boolean) {
  const cmd = String(input.command ?? '')
  if (!input.run_in_background && waitLoop(cmd, ps)) {
    return 'Refused: a wait loop in the foreground. Start the long command with `run_in_background` '
      + 'and end the turn; its completion event wakes you. To watch for a condition, use the Monitor '
      + 'tool with the until-loop.'
  }
  const cat = CAT.exec(cmd)
  const path = cat && nativePath(cat[1] ?? cat[2] ?? cat[3])
  const lines = path ? await tooBig(path, readFile) : undefined
  if (path && lines) return bigRefusal(path, lines)
  // Only a heredoc holding a backslash: a heredoc reaches the shell through the tool call with its
  // backslashes halved (~4,300 patch scripts mined, 2026-09). Any other heredoc runs; the harness's
  // own guidance for PowerShell is a here-string, which has no such fault, so none is checked there.
  if (!ps && heredocBodies(cmd).some(body => body.includes('\\'))) {
    return 'Refused: a shell heredoc holding a backslash, which reaches the shell halved. Multi-line content '
      + 'with one goes through the Write tool (to a file in the scratchpad when it is temporary), then run or '
      + `pass the file: a commit message via \`git commit -F <file>\`, several exact replacements via \`${AUDIT}/patch.py\`.`
  }
  // Bash gets `set -o pipefail;` instead (`failFast`); PowerShell has no such switch.
  if (ps && pipesRunner(cmd, ps)) {
    return 'Refused: a suite runner piped into a filter reports the filter\'s exit code, so a red '
      + `run reads green. Run it through \`python ${AUDIT}/quiet.py -- <cmd>\`, which keeps the exit `
      + 'code, logs the output and prints the summary.'
  }
  return undefined
}

// A suite runner piped into a filter reports the filter's exit code; `set -o pipefail;` keeps the
// runner's, so Bash runs it with the prefix instead of being refused (529 refusals mined 2026-11-27).
export function failFast(tool: string, input: Input): Input | undefined {
  if (tool !== 'Bash' || typeof input.command !== 'string' || !pipesRunner(input.command)) return undefined
  return { ...input, command: `set -o pipefail; ${input.command}` }
}

// The Write tool saves what it is given, so a rewrite of a CRLF file came out LF (probed 2026-10-02;
// Edit keeps them). `crlf.py` ran after edits 1,132 times. Returns the input to write instead.
export async function keepEndings(tool: string, input: Input, readFile: ReadFile): Promise<Input | undefined> {
  // Shell scripts and checksummed SQL must stay LF; a Write there may be the fix.
  if (tool !== 'Write' || typeof input.content !== 'string' || LF_ONLY.test(String(input.file_path ?? ''))) return undefined
  let old = ''
  try {
    old = await readFile(String(input.file_path ?? ''))
  } catch {
    // A new file: nothing to keep.
    return undefined
  }
  const crlf = (old.match(/\r\n/g) ?? []).length
  if (!crlf || crlf * 2 < (old.match(/\n/g) ?? []).length) return undefined
  return { ...input, content: input.content.replace(/\r?\n/g, '\r\n') }
}

function agent(input: Input) {
  const type = String(input.subagent_type ?? '')
  if (input.model === undefined) return undefined
  // Every Agent call, not only the setup's tiers: a `model` on general-purpose picks a model with no
  // effort to match, which the tier table exists to prevent.
  return `Refused: \`model\` on an Agent call overrides the definition's model and effort (here ${type || 'the default agent'}). `
    + 'Spawn it without `model`: pick the tier definition (agents/opus-*, sonnet-*, haiku-*, fable-*) with the model you want.'
}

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

// Document caps (owner, 2026-12-12): a working document over its size cannot grow. The numbers are
// doc_hygiene.py's (test_doc_caps.py holds them equal); doc_caps.py gates what a shell writes.
const CAPS_KB: Record<string, number> = {
  '.docs/implementation_plan.md': 30,
  '.docs/task.md': 15,
  '.docs/roadmap.md': 25,
  '.docs/changelog.md': 25,
  '.docs/handover.md': 10,
  '.docs/backlog.md': 20,
  '.docs/brain/memory.md': 6,
}
const REST_KB = { instructions: 20, memory: 6, brain: 5, reference: 60, other: 30 }
const TRIM = 'so trim it first: move what is done or durable to .docs/reference/, the changelog or the roadmap '
  + '(never delete open work; handover.md is rewritten whole), then add.'
// A brain note is one fact (owner, 2026-12-12: one note had grown into a 626 kB log).
const SPLIT = 'and a brain note holds one fact: split it into a note per subject (a hub can list them), move a '
  + 'whole subject to .docs/reference/, and put where the work stands in .docs/task.md.'

function capKb(path: string): number | undefined {
  const p = path.replace(/\\/g, '/').toLowerCase()
  if (!p.endsWith('.md')) return undefined
  const rel = /(?:^|\/)(\.docs\/.*)$/.exec(p)?.[1]
  if (rel === '.docs/owner-task.md' || rel?.startsWith('.docs/reference/archive/')) return undefined
  if (/(^|\/)(agents|claude)\.md$/.test(p)) return REST_KB.instructions
  if (rel === undefined) return /\/memory\/memory\.md$/.test(p) ? REST_KB.memory : undefined
  if (CAPS_KB[rel] !== undefined) return CAPS_KB[rel]
  if (rel.startsWith('.docs/brain/')) return REST_KB.brain
  return rel.startsWith('.docs/reference/') ? REST_KB.reference : REST_KB.other
}

// Bytes on disk, a CRLF file's line ends included (no TextEncoder is promised to a mod).
function diskBytes(text: string, crlf: boolean) {
  let n = 0
  for (const c of text) {
    const code = c.codePointAt(0) ?? 0
    n += code < 0x80 ? (crlf && code === 10 ? 2 : 1) : code < 0x800 ? 2 : code < 0x10000 ? 3 : 4
  }
  return n
}

async function docCap(tool: string, input: Input, readFile: ReadFile) {
  const path = String(input.file_path ?? '')
  const cap = capKb(path)
  if (cap === undefined) return undefined
  let raw = ''
  try {
    raw = await readFile(path)
  } catch {
    // A new file.
  }
  const old = lf(raw)
  const now = edited(tool, input, old)
  if (now === undefined) return undefined
  const crlf = raw.includes('\r\n')
  const size = diskBytes(now, crlf)
  if (size <= cap * 1024 || size <= diskBytes(old, crlf)) return undefined
  return `Refused: ${path.split(/[\\/]/).pop()} would be ${Math.ceil(size / 1024)} kB, over its ${cap} kB cap, `
    + `and bigger than before. An edit that makes it smaller always passes, ${cap === REST_KB.brain ? SPLIT : TRIM}`
}

const CHECKS: Record<string, Check> = {
  Bash: (input, readFile) => shell(input, readFile, false),
  PowerShell: (input, readFile) => shell(input, readFile, true),
  Agent: agent,
  // Only the owner list's path is ever read further (worktreeList tests it first): every other Read is free.
  Read: (input, readFile) => worktreeList('Read', input, readFile),
  Edit: async (input, readFile) => (await ownerList('Edit', input, readFile)) ?? docCap('Edit', input, readFile),
  Write: async (input, readFile) => (await ownerList('Write', input, readFile)) ?? docCap('Write', input, readFile),
}

// Called from compaction.ts's tool.call hook: the engine takes one unmatched tool.call hook per
// plugin, and hooks with a `{ tool }` matcher passed every test but never fired in the app (live
// check, 2026-10-02).
export async function refusal(tool: string, input: unknown, readFile: ReadFile): Promise<string | undefined> {
  return CHECKS[tool]?.((input ?? {}) as Input, readFile)
}
