@@@ skills/asdev-web-audit/scripts/owner_tasks.py
name: words matching several items move one anyway
expect: FAIL words matching several items move nothing
<<<<<<< OLD
    if not want or len(found) != 1:
======= NEW
    if not found:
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
