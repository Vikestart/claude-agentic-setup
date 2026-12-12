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
