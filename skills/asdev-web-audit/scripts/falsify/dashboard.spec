@@@ dashboard/lists.py
name: a click works from the bytes the page loaded, not a fresh read
expect: FAIL a click re-reads the list
<<<<<<< OLD
                        raw = read_raw(p.root)
                        path = list_path(p.root)
======= NEW
                        raw = self.seen[p.key]
                        path = list_path(p.root)
>>>>>>> END

name: the swap no longer checks the list still holds the bytes it read
expect: FAIL a write during the pause survives
<<<<<<< OLD
                        ot.swap(tmp, path, unchanged=lambda: path.read_bytes() == raw)
======= NEW
                        ot.swap(tmp, path)
>>>>>>> END

name: an overwritten click is no longer reported
expect: FAIL overwriting the file after a click raises the report
<<<<<<< OLD
            if any(ot.extended(e["after"], t) and
======= NEW
            if True or any(ot.extended(e["after"], t) and
>>>>>>> END

@@@ skills/asdev-web-audit/scripts/owner_tasks.py
name: a retried swap no longer checks the bytes again
expect: FAIL a retried swap checks the bytes again
<<<<<<< OLD
    while True:
        if unchanged is not None and not unchanged():
            raise ChangedError(f"{path} changed while it was being written")
        try:
======= NEW
    if unchanged is not None and not unchanged():
        raise ChangedError(f"{path} changed while it was being written")
    while True:
        try:
>>>>>>> END

name: the lock locks nothing
expect: FAIL a click waits while another process holds the lock
<<<<<<< OLD
    folder = folder or data_dir()
    folder.mkdir(parents=True, exist_ok=True)
======= NEW
    folder = folder or data_dir()
    yield
    return
>>>>>>> END

@@@ dashboard/server.py
name: any Host is served
expect: FAIL a wrong Host is refused
<<<<<<< OLD
        return self.headers.get("Host", "") in (f"127.0.0.1:{port}", f"localhost:{port}")
======= NEW
        return True
>>>>>>> END

name: any Origin may write
expect: FAIL a write without Origin is refused
<<<<<<< OLD
        return self.headers.get("Origin", "") == f"http://{self.headers.get('Host', '')}"
======= NEW
        return True
>>>>>>> END

name: no token is needed
expect: FAIL a read without the token is refused
<<<<<<< OLD
    def token_ok(self) -> bool:
======= NEW
    def token_ok(self) -> bool:
        return True
>>>>>>> END

name: an unexpected failure is left unanswered
expect: FAIL an unexpected failure is not reported as nothing changed
<<<<<<< OLD
        except Exception as exc:  # noqa: BLE001 - whether the list changed is unknown: say so
======= NEW
        except LookupError as exc:
>>>>>>> END

name: the message box never shows
expect: FAIL with --alert, a held port is also said in a message box
<<<<<<< OLD
        if args.alert:
            alert(why)
======= NEW
        pass
>>>>>>> END

@@@ dashboard/lists.py
name: an undo counts same-day lines across the whole file
expect: FAIL a committed drop is kept when another item has the same uncommitted line
<<<<<<< OLD
        mine = next(t for i, _, t in ot.items(lines) if i == at)
======= NEW
        return sum(ln.strip() == lines[j].strip() for ln in lines) > sum(ln.strip() == lines[j].strip() for ln in head.splitlines())
>>>>>>> END

name: an undo removes a line when git cannot tell
expect: FAIL when git cannot tell what is committed, undo adds a line
<<<<<<< OLD
        if head == UNSURE or item["of"] != 1:
======= NEW
        if head == UNSURE:
            return True
        if item["of"] != 1:
>>>>>>> END

name: a twinned item's line counts as uncommitted
expect: FAIL an item with an identical twin cannot be told for sure
<<<<<<< OLD
        if head == UNSURE or item["of"] != 1:
======= NEW
        if head == UNSURE:
>>>>>>> END

name: a retried comment or drop is written again
expect: FAIL a comment retried after a lost answer answers saved and is not written twice
<<<<<<< OLD
    if (action == "comment" and last == f"You ({today}): {clean(comment)}") \
======= NEW
    if False and (action == "comment" and last == f"You ({today}): {clean(comment)}") \
>>>>>>> END

name: a click log failure after the swap reads as nothing changed
expect: FAIL the click log failing after the swap answers saved, with a warning
<<<<<<< OLD
                    except OSError as exc:
                        warning = (
======= NEW
                    except ValueError as exc:
                        warning = (
>>>>>>> END

name: a Dismiss is appended without the lock
expect: FAIL a Dismiss that comes in while prune rewrites the log is kept
<<<<<<< OLD
                with ot.lock(wait=LOCK_WAIT, folder=self.data):
                    self.log({"key": key, "root": e.get("root"), "dismiss": True})
======= NEW
                if True:
                    self.log({"key": key, "root": e.get("root"), "dismiss": True})
>>>>>>> END
