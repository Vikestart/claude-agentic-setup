@@@ skills/asdev-web-audit/scripts/owner_tasks.py
name: words matching several items move one anyway
expect: FAIL words matching several items move nothing
<<<<<<< OLD
    if not want or len(found) != 1:
======= NEW
    if not found:
>>>>>>> END

name: a whole-text match no longer wins
expect: FAIL an item's whole text wins over an item containing it
<<<<<<< OLD
    return exact[:1] or [(i, t) for i, t in found if want in t.lower()]
======= NEW
    return [(i, t) for i, t in found if want in t.lower()]
>>>>>>> END

name: a changed full stop counts as a loss
expect: FAIL a full stop giving way to more words loses nothing
<<<<<<< OLD
    stem = text.rstrip(END_MARKS)
======= NEW
    stem = text + " "
>>>>>>> END

name: a rewording is recorded for an item still listed
expect: FAIL --reworded refuses an item still listed
<<<<<<< OLD
    hits = [] if verdict == "reworded" else pick([(i, t) for i, _, t in items(text.splitlines())], want)
======= NEW
    hits = pick([(i, t) for i, _, t in items(text.splitlines())], want)
>>>>>>> END

name: a parent leaves with its open sub-item
expect: FAIL a parent with an open sub-item stays
<<<<<<< OLD
    if any((m := ITEM.match(ln)) and m.group(2) == " " for ln in block[1:]):
======= NEW
    if False:
>>>>>>> END

name: history is not read
expect: FAIL an item deleted in a commit is missing
<<<<<<< OLD
    for version in committed(place.here):
======= NEW
    for version in []:
>>>>>>> END

@@@ skills/asdev-web-audit/scripts/audit_all.py
name: a lost owner item no longer fails the gate
expect: FAIL and the audit gate fails on it
<<<<<<< OLD
    ("owner_tasks", True),
======= NEW
    ("owner_tasks", False),
>>>>>>> END

@@@ skills/asdev-web-audit/scripts/patch.py
name: patch.py writes the owner list
expect: FAIL patch.py will not write the list
<<<<<<< OLD
    if any(p.name == "owner-task.md" and p.resolve().parent.name == ".docs" for p in out):
======= NEW
    if False:
>>>>>>> END

@@@ skills/asdev-web-audit/scripts/owner_tasks.py
name: the lock locks nothing for --done
expect: FAIL --done waits while another process holds the lock
<<<<<<< OLD
    folder = folder or data_dir()
    folder.mkdir(parents=True, exist_ok=True)
======= NEW
    folder = folder or data_dir()
    yield
    return
>>>>>>> END

name: a worktree's stale copy of the list counts at --check
expect: FAIL --check from a worktree: a loss from the live list fails though the stale copy still has it
<<<<<<< OLD
    if place.unmoved:
        kept += words(place.here / REL)
======= NEW
    if place.linked:
        kept += words(place.here / REL)
>>>>>>> END

name: a not-yet-moved worktree's own list is not counted
expect: FAIL not moved yet: --check counts the worktree's list, so nothing is missing
<<<<<<< OLD
    if place.unmoved:
        kept += words(place.here / REL)
======= NEW
    if False:
        kept += words(place.here / REL)
>>>>>>> END

name: --done from a worktree closes the item on the worktree's copy
expect: FAIL --done from a worktree closes the item on the main folder's list
<<<<<<< OLD
    root = place.live
    path = root / REL
======= NEW
    root = place.here
    path = root / REL
>>>>>>> END

name: --inbox from a worktree reads the worktree's copy
expect: FAIL --inbox from a worktree reads the main folder's list
<<<<<<< OLD
            return inbox(place.live)
======= NEW
            return inbox(place.here)
>>>>>>> END

name: a command runs before the list has moved to the main folder
expect: FAIL not moved yet: --done changes nothing and names both paths
<<<<<<< OLD
        if place.unmoved:
            print(place.move_first())
            return 2
        with lock():
======= NEW
        with lock():
>>>>>>> END

name: --sync overwrites a worktree list holding items the live one lacks
expect: FAIL --sync refuses, writing nothing, when the worktree's list holds an item the live one lacks
<<<<<<< OLD
    gone = lost(words(place.here / REL), present(place))
    if gone:
======= NEW
    gone = lost(words(place.here / REL), present(place))
    if False:
>>>>>>> END

name: --sync replaces the worktree's archive instead of adding to it
expect: FAIL --sync adds the live archive's new section and keeps the one only the worktree had
<<<<<<< OLD
        body = was.rstrip(b"\r\n") + (newline * 2).encode() if was.strip() else b""
======= NEW
        body = b""
>>>>>>> END

name: --sync writes the live list's line endings over the worktree file's
expect: FAIL --sync copies the live list, keeping the worktree file's CRLF
<<<<<<< OLD
    data = in_endings(source.read_bytes(), target)
======= NEW
    data = source.read_bytes()
>>>>>>> END

name: --sync in the main folder acts as if it were a worktree
expect: FAIL --sync in the main folder does nothing and says so
<<<<<<< OLD
    if not place.linked:
        print("owner_tasks: this is the main folder, whose list is the live one: nothing to sync")
======= NEW
    if False:
        print("owner_tasks: this is the main folder, whose list is the live one: nothing to sync")
>>>>>>> END

name: the archive's history on other refs is not read
expect: FAIL --check from an older worktree counts an item archived on another branch
<<<<<<< OLD
    out = git_out(root, "-c", "core.quotePath=false", "log", "--all", "--format=%x01%H", "--name-only",
======= NEW
    out = git_out(root, "-c", "core.quotePath=false", "log", "--format=%x01%H", "--name-only",
>>>>>>> END

name: archive versions are summed so a copy hides a real loss
expect: FAIL archive versions are not summed: the second copy is still missing
<<<<<<< OLD
            for t, n in Counter(t for _, _, t in items(text.splitlines())).items():
                have[t] = max(have[t], n)
======= NEW
            for t, n in Counter(t for _, _, t in items(text.splitlines())).items():
                have[t] += n
>>>>>>> END

name: --sync's presence test ignores the archive
expect: FAIL --sync from it counts that item too, so it says nothing is missing
<<<<<<< OLD
    gone = lost(words(place.here / REL), present(place))
    if gone:
======= NEW
    gone = lost(words(place.here / REL), words(place.live / REL))
    if gone:
>>>>>>> END

name: --inbox refuses before the list has moved
expect: FAIL not moved yet: --inbox reads this checkout's copy and says so
<<<<<<< OLD
            if place.unmoved:
                print(f"owner_tasks: the main folder has no list yet; reading this checkout's copy, "
======= NEW
            if place.unmoved:
                print(place.move_first())
                return 2
            if False:
                print(f"owner_tasks: the main folder has no list yet; reading this checkout's copy, "
>>>>>>> END

name: the move instruction says only to copy the list
expect: FAIL not moved yet: the move instruction says to update the main folder if its branch has the list
<<<<<<< OLD
                "main folder's branch (or its upstream) already has the list, update the main folder (pull "
                "or merge) instead of copying. Otherwise create its `.docs` (mkdir -p) and copy "
                f"{self.here / REL} AND this checkout's {ARCHIVE_GLOB} files there, keeping their paths. A "
                "copied, untracked list must be moved aside before the main folder later pulls a branch "
                "that tracks it (git refuses to overwrite it). Then run this again.")
======= NEW
                f"main folder has none: copy {self.here / REL} there. Then run this again.")
>>>>>>> END

name: --sync no longer says it is only for a main folder never committed or pulled
expect: FAIL --sync says it is only for a main folder never committed or pulled, and why
<<<<<<< OLD
          f"{added} archive section(s) added. Only for a project whose main folder is never committed or "
          "pulled: elsewhere leave the list and archive out of worktree commits (the main folder commits "
          "them), or a later merge or pull into a main folder with uncommitted list changes aborts")
======= NEW
          f"{added} archive section(s) added")
>>>>>>> END
