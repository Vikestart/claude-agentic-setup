---
name: asdev-release
description: Take finished work through staging to production — sync `main` and `staging`, merge, check each environment, roll back. Use before merging into `staging` or `main`, before any deploy, and when the owner says a PR was merged.
---

# Releasing

The goal: production runs exactly what was checked on staging, and your report tells the owner the
true state of each environment.

**Know the project first.** Its `AGENTS.md` (and `asdev-conventions/local/projects.md`, if it exists)
says which branch deploys, what fires it, what the deploy runs besides pulling code, and where the
running version shows. If nothing says so, ask: a wrong guess here deploys.

**Before merging**
- Bump the version where the project has one, together with any cache key that follows it. A
  minimum-version floor above the current version locks clients in an update loop.
- A migration that the deploy runs must only add, and must be safe to run twice; new code runs on the
  old schema until it has finished. Anything that changes or deletes existing data needs a backup and
  the owner's yes, and never goes in the deploy hook.
- What only the owner can do (server secrets, webhooks, cron, DNS) goes in `.docs/owner-task.md` now,
  not after a failure.
- Look through `git diff main...staging` for secrets and debug output.

**Sync.** Leave work that is not yours untouched. Fetch, fast-forward both branches, merge `main` into
`staging`. If they have diverged or conflict, stop and report; no force-push, no new branch.

**Staging.** Push, then check staging itself: the running version is the new one (a cached page can
show the old build) and the changed flows work. On a shared host a bare command can read the
production environment file, so name the staging environment explicitly. Use the project's release
proof script if it has one.

**Production.** Merge `staging` into `main` and push. Read the version on the live site: a webhook can
answer 200 for a deploy that never ran. Check changed flows without writing data, and confirm that
migrations applied.

**If production is wrong.** Code: revert on `staging`, check, merge to `main`. Data: restoring a backup
is the owner's decision, so stop and report. A deploy that did not fire or half-applied: the same.

**When the owner says a PR was merged:** `git fetch origin main:main` first.

An approved release runs through without asking again. Stop only for something the approval did not
cover: a product decision, missing access, or a risk to data or security.

End with the state of local, staging and production, how you verified each, and what waits on the owner.
