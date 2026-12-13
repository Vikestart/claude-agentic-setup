"""The owner's lists for the dashboard: read every project's `.docs/owner-task.md` into the page's
model, and change one item per click without losing a chat's edit or the owner's click.

Items are owner_tasks.py's (`items`, `block_end`, `state`), never a second reading, so the page, the
gate and the chats agree on what an item is. A click changes only its item, under owner_tasks's lock:
re-read the file, change the item, keep a backup, write a temporary file, check the list still holds
the bytes it read (again before every retry), swap it in, log the click. Each load checks that every
logged click still shows, so a click an editor or a script overwrote is reported, not lost quietly.
"""
from __future__ import annotations

import datetime
import hashlib
import json
import re
import subprocess
import sys
import unicodedata
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
SETUP = HERE.parent
sys.path.insert(0, str(SETUP / "skills" / "asdev-web-audit" / "scripts"))

import owner_tasks as ot  # noqa: E402

HTDOCS = Path("C:/xampp/htdocs")
MAX_BYTES = 1024 * 1024
MAX_TEXT = 2000
BACKUPS = 10
REDO = 3
LOCK_WAIT = 10.0
ACTIONS = ("tick", "untick", "comment", "drop", "undrop", "uncomment")
KEEP_TEXT = "keep it, do not drop it."
FENCE = re.compile(r"^\s*(```|~~~)")
HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
BULLET = re.compile(r"^\s*([-*+]|\d+[.)])\s")
BIDI = set("\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069")
BOM = b"\xef\xbb\xbf"
UNSURE = "\0git could not say what is committed"  # committed_text's answer when it cannot tell

# Tests only: called once the temporary file is written, before the swap.
PAUSE = None


class Refused(Exception):
    """A click that changes nothing. `reload`: the page should re-read the lists (the item moved)."""

    def __init__(self, message: str, status: int = 409, reload: bool = True):
        super().__init__(message)
        self.status, self.reload = status, reload


class Unreadable(Exception):
    """A list the page shows as unreadable and the server never writes."""


# ---------------------------------------------------------------- projects

def linked_worktree(folder: Path) -> bool:
    """`folder` is a linked worktree: its `.git` is a file pointing into a main repo's `.git/worktrees/`.
    Its list is a snapshot; the live one is its main folder's (owner_tasks.Place)."""
    try:
        text = (folder / ".git").read_text(encoding="utf-8", errors="replace")
    except OSError:
        return False
    m = re.match(r"gitdir:\s*(.+?)\s*$", text, re.M)
    return bool(m and re.search(r"[\\/]\.git[\\/]worktrees[\\/][^\\/]+[\\/]?$", m.group(1)))


def htdocs_folders() -> list[Path]:
    """The main checkouts under htdocs (a linked worktree among them is skipped)."""
    if not HTDOCS.is_dir():
        return []
    return sorted(p for p in HTDOCS.iterdir() if p.is_dir() and not linked_worktree(p))


def default_roots() -> list[Path]:
    return [SETUP, *(p for p in htdocs_folders() if (p / ot.REL).is_file())]


def no_list_names() -> list[str]:
    """Main checkouts under htdocs with working docs but no owner list: shown, quietly, as having none."""
    return [p.name for p in htdocs_folders() if (p / ".docs").is_dir() and not (p / ot.REL).is_file()]


class Project:
    def __init__(self, root: Path, pid: str):
        self.root, self.id, self.name = root, pid, root.name
        self.key = str(root.resolve())

    @property
    def shown(self) -> str:
        return f"{self.name}/{ot.REL}"


def list_path(root: Path) -> Path:
    """The list's real path; Unreadable when it leaves its project (a link pointing elsewhere)."""
    path = (root / ot.REL).resolve()
    if not path.is_relative_to(root.resolve()):
        raise Unreadable("the list resolves outside its project")
    return path


def read_raw(root: Path) -> bytes:
    path = list_path(root)
    if not path.is_file():
        raise Unreadable(f"there is no {ot.REL}")
    if path.stat().st_size > MAX_BYTES:
        raise Unreadable("it is over 1 MB")
    data = path.read_bytes()
    if len(data) > MAX_BYTES:
        raise Unreadable("it is over 1 MB")
    try:
        data.decode("utf-8")
    except UnicodeDecodeError:
        raise Unreadable("it is not UTF-8") from None
    return data


def split_bom(raw: bytes) -> tuple[bytes, str]:
    bom = BOM if raw.startswith(BOM) else b""
    return bom, raw[len(bom):].decode("utf-8")


# ---------------------------------------------------------------- reading

def fence_map(lines: list[str]) -> list[bool]:
    """Per line: inside a fenced code block (the fence lines themselves included)."""
    inside, marker, out = False, "", []
    for ln in lines:
        m = FENCE.match(ln)
        if m and (not inside or m.group(1) == marker):
            out.append(True)
            inside, marker = (False, "") if inside else (True, m.group(1))
            continue
        out.append(inside)
    return out


def words_of(lines: list[str], at: int) -> str:
    """An item's words without the owner's `You` lines: what identifies it across a reply or comment."""
    body = [ln for ln in lines[at + 1:ot.own_end(lines, at)] if not ot.YOU.match(ln)]
    return " ".join(" ".join([ot.ITEM.match(lines[at]).group(3), *body]).split())


def kind_of(title: str) -> str:
    low = title.lower()
    for word, kind in (("jobs", "jobs"), ("questions", "questions"), ("screens", "screens"),
                       ("before going commercial", "later"), ("later", "later")):
        if low.startswith(word):
            return kind
    return "other"


def tally(items: list[dict]) -> dict:
    c = Counter(it["state"] for it in items)
    return {"waiting": c["open"], "agent": c["agent"], "dropped": c["dropped"], "ticked": c["ticked"],
            "total": len(items)}


def trim(lines: list[str]) -> list[str]:
    while lines and not lines[0].strip():
        lines = lines[1:]
    while lines and not lines[-1].strip():
        lines = lines[:-1]
    return lines


def parse(text: str) -> dict:
    """The page's model of one list: sections (`##`), groups (`###` release, `####` area), items."""
    lines = text.splitlines()
    fenced = fence_map(lines)
    found = {i for i, _, _ in ot.items(lines)}
    doc: dict = {"title": "", "intro": [], "sections": []}
    section = group = owner = None
    release = area = None
    flat: list[dict] = []
    parents: list[tuple[dict, int]] = []
    skip_to = 0

    def new_section(title: str) -> dict:
        s = {"title": title, "kind": kind_of(title), "skip": "do not check" in title.lower(),
             "intro": [], "groups": []}
        doc["sections"].append(s)
        return s

    def new_group(rel, ar) -> dict:
        nonlocal section
        if section is None:
            section = new_section("")
        g = {"release": rel, "area": ar, "skip": section["skip"] or "do not check" in f"{rel} {ar}".lower(),
             "intro": [], "items": []}
        section["groups"].append(g)
        return g

    for i, ln in enumerate(lines):
        if i < skip_to:
            continue
        h = None if fenced[i] else HEADING.match(ln)
        if h:
            level, title = len(h.group(1)), h.group(2)
            if level == 1:
                doc["title"] = doc["title"] or title
            elif level == 2:
                section, group, release, area = new_section(title), None, None, None
            elif level == 3:
                release, area = title, None
                group = new_group(release, None)
            else:
                area = title
                group = new_group(release, area)
            owner = None
            continue
        if i in found:
            if group is None:
                group = new_group(None, None)
            item = build(lines, fenced, i)
            item["path"] = [t for t in (section["title"], release, area) if t]
            item["counted"] = section["kind"] != "later" and not group["skip"]
            while parents and i >= parents[-1][1]:
                parents.pop()
            item["level"] = len(parents)
            item["parent"] = parents[-1][0]["n"] if parents else None
            item["n"] = len(flat)
            parents.append((item, ot.block_end(lines, i, ot.depth(ln), False)))
            flat.append(item)
            group["items"].append(item)
            owner, skip_to = item, ot.own_end(lines, i)
            continue
        if owner is not None:
            owner["after"].append(ln)
        elif group is not None:
            group["intro"].append(ln)
        elif section is not None:
            section["intro"].append(ln)
        else:
            doc["intro"].append(ln)

    twins = Counter((tuple(it["path"]), it["words"]) for it in flat)
    seen: Counter = Counter()
    for it in flat:
        k = (tuple(it["path"]), it["words"])
        it["id"] = {"path": it.pop("path"), "words": it.pop("words"), "nth": seen[k], "of": twins[k]}
        seen[k] += 1
        it["after"] = trim(it["after"])
    doc["intro"] = trim(doc["intro"])
    for s in doc["sections"]:
        s["intro"] = trim(s["intro"])
        for g in s["groups"]:
            g["intro"] = trim(g["intro"])
            g["counts"] = tally(g["items"])
        s["counts"] = tally([it for g in s["groups"] for it in g["items"]])
    counted = [it for it in flat if it["counted"]]
    doc["counts"] = {**tally(counted),
                     "later": sum(len(g["items"]) for s in doc["sections"] if s["kind"] == "later" for g in s["groups"])}
    doc["items"] = flat
    return doc


def build(lines: list[str], fenced: list[bool], at: int) -> dict:
    m = ot.ITEM.match(lines[at])
    end = ot.own_end(lines, at)
    body = lines[at + 1:end]
    title, k = [m.group(3)], 0
    while k < len(body) and body[k].strip() and not ot.YOU.match(body[k]) and not BULLET.match(body[k]) \
            and not FENCE.match(body[k]):
        title.append(body[k].strip())
        k += 1
    rest = trim(body[k:])
    cut = min((ot.depth(ln) for ln in rest if ln.strip()), default=0)
    rest = [ln[cut:] if ln.strip() else "" for ln in rest]
    notes = [{"line": j, "date": y.group(1), "text": y.group(2), "drop": ot.is_drop(y.group(2))}
             for j, ln in enumerate(rest) if (y := ot.YOU.match(ln))]
    full = ot.block_end(lines, at, ot.depth(lines[at]), False)
    readonly = ""
    if fenced[at]:
        readonly = "this checkbox is inside a code block"
    elif any(fenced[j] and ot.ITEM.match(lines[j]) for j in range(at + 1, full)):
        readonly = "it holds a checkbox inside a code block"
    elif sum(1 for ln in body if FENCE.match(ln)) % 2:
        readonly = "it has a code block that is not closed"
    return {"line": at + 1, "state": ot.state(lines, at), "head": m.group(3), "title": " ".join(title), "body": rest,
            "notes": notes, "after": [], "readonly": readonly, "words": words_of(lines, at)}


# ---------------------------------------------------------------- changing

def clean(text) -> str:
    """The owner's comment as one line: every line break `splitlines` knows becomes a space."""
    if not isinstance(text, str):
        raise Refused("a comment must be text", 400, False)
    one = " ".join(text.splitlines()).strip()
    if not one:
        raise Refused("the comment is empty", 400, False)
    if len(one) > MAX_TEXT:
        raise Refused(f"a comment is at most {MAX_TEXT} characters", 400, False)
    if any(unicodedata.category(c) == "Cc" or c in BIDI for c in one):
        raise Refused("the comment holds a control character", 400, False)
    if "<!--" in one:
        raise Refused("the comment holds `<!--`, which would hide lines", 400, False)
    return one


def find(doc: dict, item: dict) -> dict:
    hits = [it for it in doc["items"] if it["id"]["path"] == item["path"] and it["id"]["words"] == item["words"]]
    if not hits:
        raise Refused("that item is gone or was reworded: the page re-read the list")
    if len(hits) != item["of"]:
        raise Refused("that item now has a different number of identical twins: the page re-read the list")
    return hits[item["nth"]]


def edit(text: str, item: dict, action: str, comment, today: str, head=UNSURE) -> tuple[str, dict]:
    """The list's new text with one item changed, and the click's record for the log. `head` is what
    committed_text says: the list's committed and worktree versions, None when there is none, or UNSURE."""
    parts = text.splitlines(keepends=True)
    lines = [(p.splitlines() or [""])[0] for p in parts]
    ends = [p[len(ln):] for p, ln in zip(parts, lines)]
    newline = "\r\n" if "\r\n" in text else "\n"
    target = find(parse(text), item)
    if target["readonly"]:
        raise Refused(f"this item is read-only here: {target['readonly']}", 409, False)
    at = target["line"] - 1
    end = ot.own_end(lines, at)
    yours = [j for j in range(at + 1, end) if ot.YOU.match(lines[j])]

    def insert(words: str) -> None:
        body = [ln for ln in lines[at + 1:end] if ln.strip()]
        shallow = min(body, key=ot.depth) if body else ""
        prefix = shallow[:ot.depth(shallow)] if body else lines[at][:ot.depth(lines[at])] + "  "
        new = f"{prefix}You ({today}): {words}"
        assert new.splitlines() == [new]
        after = ends[end - 1] if ends[end - 1] in ("\n", "\r\n") else newline
        if ends[end - 1] == "":
            ends[end - 1], after = newline, ""
        lines.insert(end, new)
        ends.insert(end, after)

    def uncommitted(j: int) -> bool:
        """Line j of this item can go without the gate missing anything: in every version of the list
        (committed_text), the item this one extends is still extended, word for word or with more
        after, once the line is taken out. Decided from this item's own lines against the one item its
        words extend in each version (as the gate matches them); same-day lines elsewhere in the file
        read alike and say nothing. When it cannot be told for sure (git unsure, a twin, two matches in
        one version, versions that all lack the item), the line counts as committed: adding a line is
        always safe, removing one is not."""
        if head is None:
            return True
        if head == UNSURE or item["of"] != 1:
            return False
        mine = next(t for i, _, t in ot.items(lines) if i == at)
        now = next(t for i, _, t in ot.items(lines[:j] + lines[j + 1:]) if i == at)
        held = False
        for version in head:
            hits = [t for _, _, t in ot.items(version.splitlines()) if ot.extended(t, mine)]
            if len(hits) > 1 or (hits and not ot.extended(hits[0], now)):
                return False
            held = held or bool(hits)
        return held

    def take_out(j: int) -> None:
        """Remove line j; the file's last line keeps having (or lacking) its final line break."""
        if ends[j] == "" and j > 0:
            ends[j - 1] = ""
        del lines[j], ends[j]

    removed = False
    mark = ot.ITEM.match(lines[at])
    state = target["state"]
    last = next((ln.strip() for ln in reversed(lines[at + 1:end]) if ln.strip()), None)
    # A click retried after a lost answer (the server died, or failed after the swap): when its exact
    # line is already the item's last body line, it was written; answer as saved, write nothing.
    if (action == "comment" and last == f"You ({today}): {clean(comment)}") \
            or (action == "drop" and last == f"You ({today}): drop it."):
        return text, record_of(text, item, action, comment, at)
    if action in ("tick", "untick"):
        if (action == "tick") == (mark.group(2) != " "):
            raise Refused(f"that item is already {'ticked' if action == 'tick' else 'unticked'}")
        p = mark.start(2)
        lines[at] = lines[at][:p] + ("x" if action == "tick" else " ") + lines[at][p + 1:]
    elif action == "comment":
        insert(clean(comment))
    elif action == "drop":
        if state in ("dropped", "ticked"):
            raise Refused(f"that item is already {state}")
        insert("drop it.")
    elif action == "undrop":
        if state != "dropped":
            raise Refused("that item is not dropped")
        if uncommitted(yours[-1]):
            take_out(yours[-1])
            removed = True
        else:
            insert(KEEP_TEXT)
    elif action == "uncomment":
        if state != "agent" or ot.is_drop(ot.YOU.match(lines[yours[-1]]).group(2)):
            raise Refused("only your last comment, before the agent replies, can be taken back")
        if not uncommitted(yours[-1]):
            raise Refused("that comment is already committed: add a new comment instead", 409, False)
        take_out(yours[-1])
        removed = True
    new_text = "".join(ln + e for ln, e in zip(lines, ends))
    # A safety net: an added line or a tick never loses an item to the gate. A removal is done only
    # while the line is uncommitted, which the gate allows.
    if not removed:
        old_words = [t for _, _, t in ot.items(text.splitlines())]
        if ot.lost(old_words, [t for _, _, t in ot.items(new_text.splitlines())]):
            raise Refused("the change would lose an item: nothing written", 500, False)
    return new_text, record_of(new_text, item, action, comment, at)


def record_of(new_text: str, item: dict, action: str, comment, at: int) -> dict:
    """The click's record for the log: what the item reads like after it."""
    new_lines = new_text.splitlines()
    return {"item": item, "action": action, "text": comment if action == "comment" else None,
            "after": [t for i, _, t in ot.items(new_lines) if i == at][0],
            "ticked": ot.ITEM.match(new_lines[at]).group(2) != " "}


def committed_text(root: Path):
    """Every version of the list the gate may hold against this folder's live one: each committed
    version on any ref (`git log --all`, which takes in every worktree's HEAD), and each linked
    worktree's working copy (a synced snapshot not yet committed). A list of texts; None when there is
    none (no `.git` in the project or above it, or the list in no commit and no worktree); UNSURE
    whenever git cannot say (an error, a timeout, a worktree copy that cannot be read). The live list
    itself is never counted. Commits not fetched into this repository cannot be seen."""
    if not any((d / ".git").exists() for d in (root.resolve(), *root.resolve().parents)):
        return None

    def git(*args: str, feed: bytes = b""):
        try:
            done = subprocess.run(["git", "-C", str(root), *args], input=feed, capture_output=True, timeout=30)
        except (OSError, subprocess.TimeoutExpired):
            return None
        return done.stdout if done.returncode == 0 else None

    logged = git("log", "--all", "--format=%H", "--", ot.REL)
    trees = git("worktree", "list", "--porcelain")
    top = git("rev-parse", "--show-toplevel")
    prefix = git("rev-parse", "--show-prefix")
    if logged is None or trees is None or top is None or prefix is None:
        return UNSURE
    versions: list[str] = []
    commits = logged.split()
    if commits:
        raw = git("cat-file", "--batch", feed=b"".join(c + b":./" + ot.REL.encode() + b"\n" for c in commits))
        if raw is None:
            return UNSURE
        at = 0
        for _ in commits:
            end = raw.find(b"\n", at)
            if end < 0:
                return UNSURE
            head = raw[at:end].split()
            at = end + 1
            if len(head) == 3 and head[1] == b"blob":
                size = int(head[2])
                versions.append(raw[at:at + size].decode("utf-8-sig", errors="replace"))
                at += size + 1
    here = Path(top.decode("utf-8", errors="replace").strip()).resolve()
    sub = prefix.decode("utf-8", errors="replace").strip()
    for line in trees.splitlines():
        if not line.startswith(b"worktree "):
            continue
        tree = Path(line[len(b"worktree "):].decode("utf-8", errors="replace").strip())
        if tree.resolve() == here:
            continue  # this folder's own list: the live one
        copy = tree / sub / ot.REL
        try:
            versions.append(copy.read_bytes().decode("utf-8-sig", errors="replace"))
        except FileNotFoundError:
            continue
        except OSError:
            return UNSURE
    return versions or None


# ---------------------------------------------------------------- the dashboard

def click_key(root_key: str, item: dict) -> str:
    raw = "\0".join([root_key, "\x1f".join(item["path"]), item["words"]])
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:20]


def valid_item(item) -> bool:
    return (isinstance(item, dict) and set(item) == {"path", "words", "nth", "of"}
            and isinstance(item["path"], list) and all(isinstance(p, str) for p in item["path"])
            and isinstance(item["words"], str) and type(item["nth"]) is int and type(item["of"]) is int
            and 0 <= item["nth"] < item["of"])


class Dashboard:
    def __init__(self, roots: list[Path] | None = None, data: Path | None = None):
        self.override = [Path(r) for r in roots] if roots else None
        self.data = Path(data) if data else ot.data_dir()
        self.seen: dict[str, bytes] = {}

    # -- projects
    def configured(self) -> list[Path] | None:
        """The roots given or set in config.json; None when the default roots apply."""
        if self.override:
            return self.override
        config = self.data / "config.json"
        if config.is_file():
            roots = json.loads(config.read_text(encoding="utf-8")).get("roots")
            if isinstance(roots, list) and all(isinstance(r, str) for r in roots):
                return [Path(r) for r in roots]
        return None

    def roots(self) -> list[Path]:
        roots = self.configured()
        return default_roots() if roots is None else roots

    def no_list(self) -> list[str]:
        """htdocs projects with no list, named only when the rail lists htdocs itself."""
        return no_list_names() if self.configured() is None else []

    def projects(self) -> list[Project]:
        out, used = [], Counter()
        for root in self.roots():
            slug = re.sub(r"[^a-z0-9]+", "-", root.name.lower()).strip("-") or "project"
            used[slug] += 1
            out.append(Project(root, slug if used[slug] == 1 else f"{slug}-{used[slug]}"))
        return out

    def project(self, pid) -> Project:
        hit = next((p for p in self.projects() if p.id == pid), None)
        if hit is None:
            raise Refused("no such project", 404, True)
        return hit

    # -- reading
    def read_project(self, p: Project) -> tuple[dict, list[str] | None]:
        base = {"id": p.id, "name": p.name, "path": p.shown}
        try:
            raw = read_raw(p.root)
        except (Unreadable, OSError) as exc:
            return {**base, "ok": False, "error": str(exc)}, None
        self.seen[p.key] = raw
        text = split_bom(raw)[1]
        return {**base, "ok": True, "error": "", "version": hashlib.sha256(raw).hexdigest()[:16],
                **parse(text)}, text.splitlines()

    def model(self) -> dict:
        projects, lines = [], {}
        for p in self.projects():
            doc, ls = self.read_project(p)
            projects.append(doc)
            if ls is not None:
                lines[p.key] = ls
        totals = Counter()
        for doc in projects:
            totals.update({k: v for k, v in doc.get("counts", {}).items()})
        return {"read_at": datetime.datetime.now().isoformat(timespec="seconds"), "projects": projects,
                "counts": dict(totals), "reports": self.check_log(lines), "no_list": self.no_list()}

    # -- clicks
    def act(self, pid, item, action, text=None) -> dict:
        if action not in ACTIONS:
            raise Refused("unknown action", 400, False)
        if not valid_item(item):
            raise Refused("malformed item", 400, False)
        p = self.project(pid)
        today = datetime.date.today().isoformat()
        warning = ""
        try:
            with ot.lock(wait=LOCK_WAIT, folder=self.data):
                for _ in range(REDO):
                    try:
                        raw = read_raw(p.root)
                        path = list_path(p.root)
                    except Unreadable as exc:
                        raise Refused(f"can't write {p.shown}: {exc}", 409, True) from None
                    bom, text_now = split_bom(raw)
                    head = committed_text(p.root) if action in ("undrop", "uncomment") else UNSURE
                    new_text, record = edit(text_now, item, action, text, today, head)
                    if new_text != text_now:
                        self.backup(p, raw)
                        tmp = path.with_name(path.name + ".tmp")
                        tmp.write_bytes(bom + new_text.encode("utf-8"))
                        try:
                            if PAUSE is not None:
                                PAUSE()
                            ot.swap(tmp, path, unchanged=lambda: path.read_bytes() == raw)
                        except ot.ChangedError:
                            continue
                        finally:
                            tmp.unlink(missing_ok=True)
                    # The list holds the click from here on: nothing below may say "nothing changed".
                    try:
                        self.log({"root": p.key, "project": p.name, "key": click_key(p.key, item), **record})
                    except OSError as exc:
                        warning = (f"saved in {p.shown}, but the click log could not be written ({exc}), "
                                   "so a later overwrite of this click would not be reported")
                    break
                else:
                    raise Refused("the list kept changing while it was being written: try again", 503, False)
        except TimeoutError as exc:
            raise Refused(f"{exc}: try again", 503, False) from None
        doc, _ = self.read_project(p)
        return {"ok": True, "project": doc, **({"warning": warning} if warning else {})}

    def backup(self, p: Project, raw: bytes) -> None:
        folder = self.data / "backups" / f"{p.name}-{hashlib.sha256(p.key.encode()).hexdigest()[:8]}"
        folder.mkdir(parents=True, exist_ok=True)
        stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S-%f")
        (folder / f"{stamp}.bak").write_bytes(raw)
        for old in sorted(folder.glob("*.bak"))[:-BACKUPS]:
            old.unlink(missing_ok=True)

    def log(self, entry: dict) -> None:
        """Append one entry. Callers hold the lock: prune rewrites the whole log under it."""
        self.data.mkdir(parents=True, exist_ok=True)
        entry = {"time": datetime.datetime.now().isoformat(timespec="seconds"), **entry}
        with open(self.data / "clicks.jsonl", "a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry, ensure_ascii=False) + "\n")

    def entries(self) -> list[dict]:
        path = self.data / "clicks.jsonl"
        if not path.is_file():
            return []
        out = []
        for ln in path.read_text(encoding="utf-8", errors="replace").splitlines():
            try:
                e = json.loads(ln)
            except ValueError:
                continue
            if isinstance(e, dict) and isinstance(e.get("key"), str):
                out.append(e)
        return out

    def check_log(self, lines: dict[str, list[str]]) -> list[dict]:
        """The latest click per item must show in its list (its words, or more after them; a tick
        as a tick), or the item in the archive. One that does not is reported."""
        latest: dict[str, dict] = {}
        for e in self.entries():
            latest[e["key"]] = e
        reports, done = [], {}
        for key, e in latest.items():
            if e.get("dismiss"):
                done[key] = e
                continue
            now = lines.get(e.get("root"))
            if now is None or not isinstance(e.get("after"), str):
                continue
            ticks = e.get("action") in ("tick", "untick")
            if any(ot.extended(e["after"], t) and (not ticks or ticked == e.get("ticked"))
                   for _, ticked, t in ot.items(now)):
                continue
            archived = []
            for path in Path(e["root"]).glob(".docs/reference/archive/*/owner-task.md"):
                archived += ot.words(path)
            if any(ot.extended(e["after"], t) for t in archived):
                done[key] = e
                continue
            pid = next((p.id for p in self.projects() if p.key == e["root"]), None)
            reports.append({"key": key, "project": pid, "project_name": e.get("project"), "time": e.get("time"),
                            "action": e.get("action"), "words": e["item"]["words"][:300], "text": e.get("text")})
        if done:
            self.prune(done)
        return reports

    def prune(self, decided: dict[str, dict]) -> None:
        """Drop the entries of items whose latest entry was found archived or dismissed. Under the
        lock, which every append also holds, and re-read there: a key whose latest entry is no longer
        the one decided on (a click came in meanwhile) is kept whole."""
        try:
            with ot.lock(wait=2.0, folder=self.data):
                entries = self.entries()
                latest = {e["key"]: e for e in entries}
                gone = {k for k, e in decided.items() if latest.get(k) == e}
                keep = [e for e in entries if e["key"] not in gone]
                body = "".join(json.dumps(e, ensure_ascii=False) + "\n" for e in keep)
                ot.atomic_write(self.data / "clicks.jsonl", body.encode("utf-8"))
        except TimeoutError:
            pass  # pruned on a later load

    def resolve_report(self, key, what) -> dict:
        if what not in ("restore", "dismiss") or not isinstance(key, str):
            raise Refused("malformed report action", 400, False)
        e = next((e for e in reversed(self.entries()) if e["key"] == key), None)
        if e is None or e.get("dismiss"):
            raise Refused("that report is gone", 404, True)
        if what == "dismiss":
            # Under the lock, like prune's rewrite of the log: an append between prune's read and its
            # swap would be lost, and the report would come back.
            try:
                with ot.lock(wait=LOCK_WAIT, folder=self.data):
                    self.log({"key": key, "root": e.get("root"), "dismiss": True})
            except TimeoutError as exc:
                raise Refused(f"{exc}: try again", 503, False) from None
            return {"ok": True}
        pid = next((p.id for p in self.projects() if p.key == e.get("root")), None)
        if pid is None:
            raise Refused("that project is no longer listed", 409, True)
        return self.act(pid, e["item"], e["action"], e.get("text"))
