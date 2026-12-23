import { atom, read, update } from 'claude-code'
import type { EngineInterface as Engine, Register } from 'claude-code'
import { brainReminder, brainStart } from './brain'
import { refusal } from './guards'
import { fromStore, toStore } from './store'

// The app compacts by itself; this says what a summary must keep and afterwards hands back what
// summaries tend to lose. The notes that made a chat compact at a break of its own choosing, and every
// sign that one is running, went on 2026-12-23 (owner).

// Final messages measured 2026-10-01: median ~700 characters, longest 3,260.
const REPLY_CAP = 6000
const DOCS = ['implementation_plan.md', 'task.md', 'roadmap.md']

const INSTRUCTIONS = 'Keep: the current phase and task, decisions with their reasons, open questions, and any '
  + 'uncommitted (`.docs/brain/` notes included), unpushed or undeployed state. Drop: tool output, file contents (they are on disk) '
  + 'and resolved dead ends.'
const AGENT_INSTRUCTIONS = 'This is a subagent. Keep verbatim: the brief you were given (the task, '
  + 'the files you own, the checks to run, what to report). Keep: the steps done and the files '
  + 'changed, findings with file paths and lines, and the exact next step. Drop: tool output and '
  + 'file contents (they are on disk).'

const lastReply = atom({ plugin: 'asdev', key: 'lastReply' } as const, '')
const cacheAt = atom({ plugin: 'asdev', key: 'cacheAt' } as const, 0)
// The main chat's prompt cache lasts an hour from the last reply (the 1-hour TTL; a session in usage
// overage drops to 5 minutes, which the engine does not report). Past it, the next message writes the
// whole context to the cache again at the full write price.
export const CACHE_TTL = 3600_000
// The session state does not outlive the app, but the server's cache does: each chat's last reply is
// also kept in the store under its session id, so the band's timer survives a restart (owner, 2026-10-30).
export const CACHE_STORE = 'cacheAts'
export const asTimes = (v: unknown): Record<string, number> =>
  v && typeof v === 'object' && !Array.isArray(v) ? v as Record<string, number> : {}

async function afterCompact($: Engine, cwd: string): Promise<string> {
  const present: string[] = []
  for (const name of DOCS) {
    if (await $.fs.exists(`${cwd}/.docs/${name}`)) present.push(`.docs/${name}`)
  }
  // Sessions started at the htdocs root work in a project one level down, whose docs are unknown here.
  let text = 'Context was just compacted. Before continuing, re-read the working documents your task uses ('
    + (present.length ? present.join(', ') : 'implementation_plan.md and task.md in the .docs/ of the project you are in, if it has them')
    + '): where they and the summary disagree, the files win.'
  // The summary paraphrases or drops the last reply, and it is usually what the owner is answering.
  const reply = await read($, lastReply)
  if (reply) {
    // Kept when a turn ends, and most compactions come in the middle of one (seen 2026-12-23).
    text += '\n\nThe message that ended your last finished turn, verbatim — the owner may be replying to it. '
      + `Where the summary is newer, the summary wins:\n<<<\n${reply}\n>>>`
  }
  const brain = await brainReminder($)
  return brain ? `${text}\n\n${brain}` : text
}

export const register: Register = on => {
  on('tool.call', async ($, e, next) => {
    // The guards run here: the engine takes one unmatched tool.call hook per plugin. The tool's
    // arguments sit on `e` itself, beside `tool` (there is no `e.input`; reading it let every call
    // through, live check 2026-10-02). A relative path is the session's; `$.fs` needs it whole.
    const readFile = async (path: string) =>
      $.fs.read(/^([A-Za-z]:|[\\/])/.test(path) ? path : `${await $.session.cwd()}/${path}`)
    const why = await refusal(e.tool, e, readFile)
    return why ? { deny: why } : next(e)
  })

  // A main-thread reply refreshes its prompt cache; band.tsx counts down from here.
  on('turn.step', async function* ($, e, next) {
    const r = yield* next(e)
    if (e.agentId || !r.usage) return r
    const t = await $.clock.now()
    await update($, cacheAt, () => t)
    const id = await $.session.id().catch(() => '')
    if (id) {
      // Only the entries still inside the hour, so the map never grows past the chats in use.
      const kept = Object.entries(asTimes(await fromStore($, CACHE_STORE))).filter(([, at]) => t - at < CACHE_TTL)
      await toStore($, CACHE_STORE, { ...Object.fromEntries(kept), [id]: t })
    }
    return r
  })

  on('turn.complete', async ($, e, next) => {
    const r = await next(e)
    if (e.agentId || e.isAborted || !e.answer.trim()) return r
    const reply = e.answer.length > REPLY_CAP ? `${e.answer.slice(0, REPLY_CAP)}\n[… cut at ${REPLY_CAP} characters]` : e.answer
    await update($, lastReply, () => reply)
    return r
  })

  on('session.compact', async ($, e, next) => {
    if (e.agentId) return next(e.instructions ? e : { ...e, instructions: AGENT_INSTRUCTIONS })
    try {
      return await next(e.instructions ? e : { ...e, instructions: INSTRUCTIONS })
    } finally {
      // The band shows the new context size at once, not at its next minute's redraw.
      $.ui.invalidate('ui.render')
    }
  })

  on('classic.SessionStart', async ($, e, next) => {
    const r = await next(e)
    try {
      const text = e.source === 'compact' ? await afterCompact($, e.cwd) : await brainStart($, e.cwd, e.source)
      return text ? { ...r, additionalContext: [...(r.additionalContext ?? []), text] } : r
    } catch {
      // A broken notice or brain set-up must never break the session start.
      return r
    }
  })
}
