@@@ skills/asdev-web-audit/scripts/doc_caps.py
name: a grown file passes the gate
expect: FAIL an oversized file that grew blocks
<<<<<<< OLD
        if size(now) > size(before):
======= NEW
        if False:
>>>>>>> END

name: an oversized file blocks even when trimmed
expect: FAIL trimming passes, still over or not
<<<<<<< OLD
        if size(now) > size(before):
======= NEW
        if True:
>>>>>>> END

name: line endings count as growth
expect: FAIL a change of line endings is no growth
<<<<<<< OLD
    return len(data.replace(b"\r\n", b"\n"))
======= NEW
    return len(data)
>>>>>>> END

name: a move counts as a new file
expect: FAIL a move, the owner's list and the archive never block
<<<<<<< OLD
        moved = renames(root) if moved is None else moved
======= NEW
        moved = {}
>>>>>>> END

@@@ skills/asdev-web-audit/scripts/audit_all.py
name: growth no longer fails the gate
expect: FAIL and the audit gate fails on it
<<<<<<< OLD
    ("doc_caps", True),
======= NEW
    ("doc_caps", False),
>>>>>>> END

@@@ skills/asdev-web-audit/scripts/doc_hygiene.py
name: a brain note has no cap of its own
expect: FAIL each kind of file has its cap
<<<<<<< OLD
        return BRAIN_KB
======= NEW
        return OTHER_KB
>>>>>>> END

name: stray files are not named
expect: FAIL only a stray file directly in .docs is named
<<<<<<< OLD
        if (name.lower().endswith(".md") and name.lower() not in IN_DOCS
======= NEW
        if (name.lower().endswith(".zz") and name.lower() not in IN_DOCS
>>>>>>> END
