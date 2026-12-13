# Notes for running chats, 2026-12-13

## All project chats

```
Setup change (2026-12-13): a repository now has ONE live owner list, .docs/owner-task.md in the MAIN folder.
- In a linked worktree: owner_tasks.py and the gate already use the main folder's list. Read and edit that file;
  your worktree's own copy is refused.
- Commit the list and its archive from the main folder, like any doc. Leave them out of worktree commits: a
  worktree commit of the list makes git refuse the merge into a main folder with unsaved dashboard clicks.
- Only if this project's main folder is never committed or pulled: run owner_tasks.py --path <worktree> --sync
  just before the docs commit.
```

## Nebulingo only

```
From the setup chat: your list is missing from the dashboard because the main folder does not have it. The setup
side is fixed; this one step is yours, once.
1. Put .docs/owner-task.md into C:\xampp\htdocs\nebulingo\.docs\. Updating the main folder to origin/staging
   would bring it. If that is not possible now (uncommitted and untracked files are in the way), copy the file
   from nebulingo-wt\wt_839\.docs\ (the same text as origin/staging today) and move that copy aside before the
   main folder is ever pulled, or git will refuse the pull.
2. From then on the main folder's file is the only live one. Because that folder is not committed, run
   owner_tasks.py --path <worktree> --sync just before a docs commit.
3. Check: owner_tasks.py --path C:\xampp\htdocs\nebulingo --check says nothing is missing, and the dashboard
   lists Nebulingo after a page reload.
```
