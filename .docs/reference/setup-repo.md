# The shared setup repo

The global setup lives in the private repo `Vikestart/claude-agentic-setup`, cloned at
`~/.claude/claude-agentic-setup` and co-maintained by the owner and their partner (Windows). How to set up
a machine and the daily routine are in the repo's `README.md`; this file is how it works and why.

## What is shared, and how a session reaches it

| Repo | Seen by sessions as | How |
|---|---|---|
| `CLAUDE.shared.md` | `~/.claude/CLAUDE.md` | a one-line stub, `@claude-agentic-setup/CLAUDE.shared.md` |
| — | `~/.claude/CLAUDE.personal.md` | private; imported at the end of the shared file |
| `agents/`, `hooks/`, `.docs/` | the same names in `~/.claude` | one junction each |
| `skills/asdev-*` | `~/.claude/skills/<name>` | one junction per skill; third-party skills stay real folders |
| `settings/shared-settings.json` | entries in `~/.claude/settings.json` | merged by the installer |
| `githooks/` | — | `core.hooksPath`, set by the installer |
| `mods/<name>` | a plugin in every session | `env.CLAUDE_CODE_PLUGIN_DIRS`; `CLAUDE_CODE_PLUGIN_DIR_WATCH=1` reloads a changed mod |

- **The shared file is not named `CLAUDE.md`,** or a session opened inside the repo would load it twice.
- **Links, not copies:** every edit made through `~/.claude/...` is already a change in the repo. Junctions
  need no admin rights or Developer Mode. The repo is a subfolder, not `~/.claude` itself, so the login
  tokens, memory and transcripts are never inside a git working tree.
- **Private, never committed:** `CLAUDE.personal.md`, `settings.json`, `setup-state.json`, `projects/`,
  `backups/`, `proposals/`, each skill's `local/` and `.sandbox/`. A person's own agents and hooks sit in the
  linked folders, untracked: `.gitignore` admits the three shared agents and the hook files by name.

## The installer (`install/install.py`)

- **Plans before it touches anything:** a folder holding a file the repo lacks, or one that differs, stops
  the run with a list; `--force-backup` moves such files to the backup instead.
- **Swaps safely:** the link is made under a temporary name, the original goes to
  `backups/pre-install-<time>/`, then the link is renamed into place; any failure puts the original back.
- **Adopts** a person's own agents, hooks and skill `local/` files into the linked folders, and removes links
  to repo skills that no longer exist.
- **Settings merge:** a `set` value is written when absent or still equal to what was last applied
  (`setup-state.json`), so a personal override is kept and reported. `add` entries are appended when missing,
  `retire` entries removed.
- **Afterwards** it runs the credentials guard through Git Bash as Claude Code would, and requires a refusal.
- `--check` reports drift; `--uninstall` turns every link into a real copy.

## Changes travel by pull

`post-merge`, `post-rewrite` and `post-checkout` run the installer, so a pull applies the other person's
changes at once. `pre-commit` (`install/precommit.py`) refuses paths outside the shared layout and
credential-shaped text. There is only `main`: pull with `--rebase`, then push.

## Checks

`install/verify.py` runs everything, one line each; a suite that exits 0 without its summary line fails.
`install/test_setup.py` covers the settings merge, pre-commit, the installer in scratch homes, and the size
budgets of the rules, agents and skills.
