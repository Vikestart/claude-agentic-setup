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
    for version in committed(root):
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
