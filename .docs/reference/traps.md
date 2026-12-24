# Traps — `~/.claude` tooling

Things that cost real time once and would cost it again: what happens, why it fools you, what to do.
Entries about tools that are gone were removed on 2026-12-23 (they are at the tag `before-simplify`).

---

## Measurement

**A transcript repeats `usage` once per content block, not once per reply.**
Summing the records inflates every figure about 3×. → Count each `requestId` once.

---

## Guards and test suites

**`unittest` prints `Ran 1 test` even when the loader failed to import the module.**
That string is not evidence a guard executed. Only an `AssertionError` is.
→ When falsifying, require the *right* failure, not merely a red result. `falsify.py` proves the
suite is GREEN on a clean tree first — otherwise "went red" may only mean it could not run.

---

## Config and permissions

**On Windows, `subprocess` with `shell=True` means cmd.exe, whatever shell the session uses.**
cmd.exe passes single quotes through, so `python -c 'print(1)'` evaluates a string and exits 0 having
done nothing, and `a; b` never runs `b`. → Never `shell=True` for a command an agent wrote; name Git Bash
explicitly. Killing a Windows process also leaves its children running — use `taskkill /T /F`.

**A running chat keeps the rules and the agent list it started with, and gives its agents the old rules.**
→ After changing either, send the running chats a note yourself, and test the change in a fresh chat.

**Effort is set per agent definition, not per call.** A built-in agent type inherits the session's.

**Where a chat compacts:** `get_usage` gives `contextWindow` × `autoCompactsAtPercent`, about 30k below
`autoCompactWindow`. A change to that setting reaches new sessions only. Agents obey it too, and one whose
window is too small for its reads compacts again and again until it dies.

**The agent cap counts Agent-tool spawns only.** `CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS` refuses the
eleventh; agents inside a workflow only queue, and nothing caps a workflow's total.

**The desktop app runs its own Claude Code, not the CLI on PATH.**
`claude --version` said 2.1.252 while the app ran 2.1.280 from
`%APPDATA%\Claude\claude-code\<version>\claude.exe`; a review built on the cached 2.1.252 changelog had
to be redone. → Check behaviour against the newest version in that folder.

---

## Windows and shell

**`fnmatch` is case-insensitive on Windows.**
`*/local/*` therefore also matched Windows' own `AppData/Local/Temp`.
→ Path rules use `fnmatchcase`. A case-only match is reported as a warning, not a violation, so the
real thing still fails loudly while the false one stays quiet.

**An agent definition saved with CRLF disappears from the CLI.**
Python's `write_text` on Windows writes CRLF; `claude -p --agent <name>` then no longer found the
rewritten definitions (2026-10-01), with no error naming the file.
→ Write with `newline=""`, or run `crlf.py --fix --lf agents/*.md` after any scripted rewrite.

**PowerShell does not expand `~` in a native command's arguments.**
→ All documented commands use `$HOME` with forward slashes, which works in both shells.

**Python's stdout is cp1252 here, not UTF-8.**
Printing transcript text containing `−`, `→` or `⚠` raises `UnicodeEncodeError` mid-script, after
side effects have already happened.
→ `sys.stdout.reconfigure(encoding="utf-8", errors="replace")` at the top of any script that prints
file or transcript content.

**Deleting a linked folder recursively deletes the repo's files.**
`~/.claude/agents`, `hooks`, `.docs` and each `skills/asdev-*` are junctions into
`~/.claude/claude-agentic-setup` (since 2026-09-30). PowerShell `Remove-Item -Recurse`, `rm -rf` on the
link, or Python `shutil.rmtree` walk through the junction and delete the shared files themselves.
→ `os.rmdir` (or `cmd /c rmdir`, no `/s`) removes only the link; `install.py --uninstall` turns every
link back into a real folder.

**A hook whose script is missing blocks every tool call.**
`python "<missing script>"` exits 2, and Claude Code reads exit 2 from a `PreToolUse` hook as "block" —
including the shell call you would use to repair it. → The installer swaps `hooks/` under a temporary
link name and puts the original back on any error, and refuses to merge a shared hook whose script
does not exist.

**`python` in Git Bash can be the Microsoft Store stub.**
On a fresh Windows machine the App execution alias answers `python` with a stub that exits 9009, and a
hook that fails that way is a non-blocking error: the credentials guard silently never runs.
→ `install.py` checks `python --version` inside Git Bash before installing, and afterwards runs the
guard exactly as Claude Code would and requires a refusal.

**Inside a git hook, `git.exe` is three folders deeper.**
Git for Windows puts `mingw64/libexec/git-core` first on PATH for hooks, so anything that finds Git's
root from `shutil.which("git")` by a fixed number of `parent` steps works in a terminal and fails in a
hook. It made every apply-on-pull hook stop with "Git Bash was not found"; the fresh-machine rehearsal
caught it. → Walk all `parents` looking for `bin/bash.exe`.

**Paths through a junction have two spellings.**
`Path(__file__).resolve()` follows the junction into the repo, while `os.path.abspath` keeps the
`~/.claude/...` spelling. `security_audit.py` compared the two to exempt its own folder and flagged its own
patterns. → Find `~/.claude` from `Path.home()`, and compare paths with `realpath` on both sides.

**Git commands that touch ignored files delete a person's private files.**
Own agents, own hooks and every skill `local/` overlay live inside the repo folder, kept only by
`.gitignore`. `git clean -x`/`-X` and `git stash --all` remove them, and the install backup holds only
the pre-install originals, not later edits. → Never run those in the setup repo (README, "Never").

**Test browsers fill the disk through Temp.**
A headless Edge or Chrome with a fresh profile downloads extension packages and models at every start, and a killed one
leaves them in `%TEMP%`: `scoped_dir*` folders and `<guid>.tmp` files that begin with `Cr24`. One night of test runs left
12.7 GB and 3 GB free (2026-12-24). `--disable-component-update --disable-background-networking` helps in Chrome, not in Edge.
→ Start the browser with TEMP and TMP set to a folder inside its own profile, and delete the profile afterwards in a retry
loop, because Windows holds the files for a moment. `pagefile.sys` also grows (to 18 GB that day) when memory runs short, and
shrinks only at a restart.

**Never archive with PowerShell `Compress-Archive`.**
It silently omits every dot-path — `.git/`, `.docs/`, `.env.example`, `.htaccess` all vanish with no
error while the entry count still looks plausible (62 of 183 files).
→ Archive with Python's `zipfile` walking `rglob('*')`, and prove the copy before deleting any
original: on-disk count against `namelist()`, then SHA-256 each entry against its source.

**`~/.claude/.credentials.json` holds the Claude login tokens, and a recursive grep prints them.**
On 2026-09-28 `grep -rn … .` run from `~/.claude` dumped the whole file into a session transcript.
A `Read(~/.claude/.credentials.json)` deny rule in `settings.json` covers the Read, Grep and Glob
tools, but it does not reach Bash or PowerShell unless the sandbox is on, and it is not on here. The `PreToolUse` hook
`~/.claude/hooks/guard_credentials.py` covers the shells: it refuses a command that names the file,
reads it through a wildcard, or searches the home folder or `~/.claude` recursively (grep -r, rg/ag
with `--hidden`, findstr /s, find or Get-ChildItem -Recurse feeding a reader).
→ Search a subfolder (`~/.claude/skills`, `.docs`) or add `--exclude=.credentials.json`. A shell
command cannot even MENTION the file name, heredocs included — write such text with the Edit tool.
The hook stops accidents, not a determined command; the sandbox's `credentials.files` deny is the
airtight option.

---

## Text surgery

**`str.replace("", x)` inserts `x` between every character.**
A missing `-1` guard on `find()` grew `CLAUDE.md` from 21 KB to 4.5 MB. It was recovered only by
splitting on the inserted text.
→ Use the Edit tool for text surgery. When scripting a replacement, assert the anchor is found and
unique before writing anything.

**Read and write in binary when preserving line endings matters.**
Text-mode round-tripping converts CRLF to LF silently. A byte-level `replace` on `open(p,'rb')`
preserves the file exactly.

---

## Skills

**A skill's identity is its folder name, not the `name:` line in `SKILL.md`.**
Renaming one therefore moves its folder, and every path into it moves too.

---

## Mods (probe 2026-10-02, app engine 2.1.286)

- **Mods see subagents.** `tool.call` fires for an agent's calls with `agentId`, and a note returned
  in the result's `context` reaches that agent ("tool.call hook additional context: …").
- **Context size per loop:** hook `turn.step` (an `async function*`, `yield* next(e)`); its result's
  `usage` gives input + cache read + cache write = that loop's context, keyed by `agentId`
  (absent = main chat). No transcript reading needed.
- **Validator rules that bite:** a `turn.step` hook must be an async generator; `$` may only be
  passed to a function declared at the top of the module; a `types` contract exports nothing else.
- **Mods load when the turn ends**, not mid-turn: a test needs one more turn.
- **The `claude` on PATH can be older than the app's engine** (2026-10-30: PATH 2.1.287, the app
  2.1.309 at `$CLAUDE_CODE_EXECPATH`). The older one refuses the band's Text props (`tabular`,
  `size`, `weight`), so its `plugin test` failed 25 band tests that pass on the app's engine, and in
  the app such a refusal means the engine draws its own band instead. 2.1.309 also wants a
  `prompt.submit` hook to return `{ text }` or `{ drop }`. Test mods with the app's engine;
  `install/verify.py` does.
- **The desktop app may not hot-reload `mods/asdev`** even with `CLAUDE_CODE_PLUGIN_DIR_WATCH=1`:
  on 2026-10-03 the A5 band rewrite left no reload line and the old band stayed until an app
  restart. On 2026-10-04 it did reload without one, mid-compaction, and froze the status line until
  compaction.ts learnt to clear it on load. Reloading is not reliable: after changing a shipped mod,
  tell the owner a restart is the sure way to see it.
- **A crash can zero the mod's store file** (`~/.claude/plugins/store/asdev_inline-*.json`, 2026-11-27:
  1,263 NUL bytes after a blue screen). The engine then throws on every `$.store` read and write
  and never repairs it. The mod goes through `hooks/store.ts`, so the band stays up with the
  session's own figures, but the kept ones (Today, Month, limits before the first reply) stay blank
  until the file is renamed aside; the engine starts a new one.
- **Compacting from a mod in the app:** `$.session.compact` is refused (SDK host: "not available in
  a headless … session"). `$.command.run({ command: 'compact', args })`, called un-awaited from
  `turn.complete`, works: `/compact <args>` starts at once (0.1 s after the turn) and takes ~40 s,
  with no sign of it in the app until it finishes; a message sent meanwhile waits for it. The app's
  own "Compacting conversation…" line never shows for it. A mod could show it (`$.ui.status`, `$.ui.toast`, an
  AbovePrompt row); ours did until the owner had that removed (2026-12-23).
  `session.compact` fires with trigger `manual` and the args as instructions. A `classic.SessionStart` hook with `source: 'compact'` adds
  `additionalContext` that reaches the model after the summary. `turn.complete`'s text is `e.answer`.
- **A mod hook that changes a call's input blinds auto mode.** Auto mode reviews the call before the hook
  runs, so it refuses the changed one ("a hook changed this call's input after auto mode reviewed it").
  Seen 2026-12-23 on Writes over CRLF skill files, changed by `keepEndings`.
