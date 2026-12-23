"""Run every check the shared setup has; one line each, exit 1 if any fails.

Paths go through ~/.claude, not the repo folder, so a pass proves what a session actually sees
through the links. Full output of each check goes to a log; only a failure's tail is printed.
"""
from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HOME = Path.home() / ".claude"
REPO = Path(__file__).resolve().parent.parent
AUDIT = HOME / "skills" / "asdev-web-audit" / "scripts"


def checks(gate_roots: list[Path]) -> list[tuple[str, list[str], str]]:
    py = sys.executable
    # Found, not listed: a listed suite was once forgotten here and never ran (2026-10-30).
    suites = sorted([*AUDIT.glob("test_*.py"), *(HOME / "hooks").glob("test_*.py")])
    # The owner's dashboard lives in the repo itself, not behind a ~/.claude link.
    suites += sorted((REPO / "dashboard").glob("test_*.py"))
    found = [
        ("web-audit self-test", [py, str(AUDIT / "self_test.py")], ""),
        ("blueprints self-test", [py, str(HOME / "skills" / "asdev-blueprints" / "scripts" / "self_test.py")], ""),
        *[(t.stem, [py, str(t)], r"^\d+/\d+ ok") for t in suites],
        # The app's own engine: the band draws with props an older `claude` on PATH refuses (2026-10-30).
        ("asdev mod tests", [os.environ.get("CLAUDE_CODE_EXECPATH") or "claude", "plugin", "test", str(REPO / "mods" / "asdev")], r"^\s*\d+ pass"),
    ]
    # A mutation whose anchor no longer matches the code is never run, so its guard stands unproven
    # while every suite stays green: 10 had drifted unnoticed by 2026-11-17. Found, not listed.
    specs = sorted(p for p in (AUDIT / "falsify").glob("*") if p.suffix in (".spec", ".json"))
    found += [(f"falsify anchors {s.name}", [py, str(AUDIT / "falsify.py"), "--check", "--cwd", str(REPO),
                                             "--mutations", str(s)], r"^check: \d+/\d+ anchors unique")
              for s in specs]
    setup_tests = REPO / "install" / "test_setup.py"
    if setup_tests.is_file():
        found.append(("setup tests", [py, str(setup_tests)], r"^(Ran \d+ tests?|OK|FAILED).*"))
    for root in gate_roots:
        found.append((f"gate {root}", [py, str(AUDIT / "audit_all.py"), "-q", "--path", str(root)],
                      r"=== audit: .*"))
    return found


def last_line(text: str, pattern: str) -> tuple[str, bool]:
    """The line to show, and whether the summary the pattern asks for was there at all."""
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    if pattern:
        hits = [ln for ln in lines if re.search(pattern, ln)]
        if hits:
            return hits[-1], True
    return (lines[-1] if lines else "(no output)"), not pattern


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--gate", action="append", type=Path, default=[],
                    help="extra folder for the audit gate (repeatable); the default set is always run")
    args = ap.parse_args()

    # Only folders with code the gate reads: it exempts its own scripts, and the release skill has none.
    gate_roots = [HOME / "hooks", HOME / "skills" / "asdev-blueprints", HOME / "skills" / "asdev-conventions",
                  REPO / "dashboard", *args.gate]
    log_dir = Path(tempfile.mkdtemp(prefix="setup-verify-"))
    failed = 0
    for name, argv, pattern in checks(gate_roots):
        start = time.monotonic()
        proc = subprocess.run(argv, capture_output=True, text=True, encoding="utf-8", errors="replace")
        output = proc.stdout + proc.stderr
        log = log_dir / (re.sub(r"[^\w.-]+", "_", name)[:80] + ".log")
        log.write_text(output, encoding="utf-8")
        shown, summarised = last_line(output, pattern)
        # Exit 0 without its summary line is not a pass: a runner that crashed early or ran no
        # cases can still exit 0.
        ok = proc.returncode == 0 and summarised
        failed += not ok
        print(f"{'PASS' if ok else 'FAIL'}  {name}: {shown}{'' if summarised else '  (no summary line)'}  "
              f"({time.monotonic() - start:.1f}s)")
        if not ok:
            for ln in output.splitlines()[-15:]:
                print(f"      {ln}")
    print(f"{'OK' if not failed else 'FAILED'}: {failed} of {len(checks(gate_roots))} checks failed; logs in {log_dir}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
