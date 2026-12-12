@@@ skills/asdev-web-audit/scripts/owner_tasks.py
name: --done no longer waits for the lock
expect: FAIL --done waits while another process holds the lock
<<<<<<< OLD
    folder = folder or data_dir()
    folder.mkdir(parents=True, exist_ok=True)
======= NEW
    folder = folder or data_dir()
    yield
    return
>>>>>>> END

name: --check takes the lock
expect: FAIL --check does not wait for the lock
<<<<<<< OLD
        if args.check:
            gone = missing(root)
======= NEW
        if args.check:
            with lock():
                gone = missing(root)
>>>>>>> END

name: any drop line drops the item, not only the last You line
expect: FAIL --inbox asks to drop only where the last You line is a drop
<<<<<<< OLD
    if yours and is_drop(yours[-1]):
======= NEW
    if any(is_drop(y) for y in yours):
>>>>>>> END
