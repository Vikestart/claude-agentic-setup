"""Fast stdlib regression tests for the asdev-web-audit plumbing."""

from __future__ import annotations

import io
import json
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr
from contextlib import redirect_stdout
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import a11y_audit
import audit_all
import convention_audit
import lint_rules
import security_audit
import unused_css_detector
from _baseline import apply as apply_baseline
from _common import Report, base_parser, find_git, git_changed, set_scope


class AuditPlumbingTests(unittest.TestCase):
    def tearDown(self) -> None:
        set_scope(None, "whole project")

    def test_advisory_findings_do_not_fail_but_unreadable_blocking_files_do(self):
        advisory = Report("advisory", advisory=True)
        advisory.add("x.css", 1, "SOFT", "review this")
        self.assertEqual(advisory.exit_code, 0)

        blocking = Report("blocking")
        blocking.unread("x.php", "permission denied")
        self.assertEqual(blocking.exit_code, 1)

    def test_scope_flags_are_mutually_exclusive(self):
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            base_parser("test").parse_args(["--changed", "--staged"])

    def test_aggregate_fails_closed_when_a_scanner_crashes(self):
        with tempfile.TemporaryDirectory() as root:
            stdout = io.StringIO()
            with (patch.object(audit_all, "TOOLS", [("missing_auditor", True)]),
                  patch.object(sys, "argv", ["audit_all.py", "--path", root, "-q"]),
                  redirect_stdout(stdout), self.assertRaises(SystemExit) as stopped):
                audit_all.main()
            self.assertEqual(stopped.exception.code, 1)
            self.assertIn("aggregate is incomplete", stdout.getvalue())

    def test_quiet_aggregate_emits_one_clean_summary_line(self):
        with tempfile.TemporaryDirectory() as root:
            stdout = io.StringIO()
            with (patch.object(audit_all, "TOOLS", []),
                  patch.object(sys, "argv", ["audit_all.py", "--path", root, "-q"]),
                  redirect_stdout(stdout), self.assertRaises(SystemExit) as stopped):
                audit_all.main()
            self.assertEqual(stopped.exception.code, 0)
            self.assertEqual(1, len(stdout.getvalue().strip().splitlines()))

    def test_a_password_in_a_committed_memory_note_blocks(self):
        with tempfile.TemporaryDirectory() as root:
            for rel, text in ((".docs/brain/server.md", "password = 'hunter2-real-one'\n"),
                              (".docs/brain/rule.md", "The password lives in `.env`, never here.\n"),
                              (".docs/reference/api.md", "password = 'an-example-in-prose'\n")):
                note = Path(root, rel)
                note.parent.mkdir(parents=True, exist_ok=True)
                note.write_text(text, encoding="utf-8")
            report = security_audit.run(SimpleNamespace(path=root))
            self.assertEqual([(".docs/brain/server.md", "HARDCODED_SECRET")],
                             [(i["file"], i["rule"]) for i in report.items])

    def test_unused_css_uses_whole_project_usage_context(self):
        with tempfile.TemporaryDirectory() as root:
            Path(root, "style.css").write_text(".used{color:red;}\n", encoding="utf-8")
            Path(root, "index.html").write_text(
                '<div class="used"></div>\n', encoding="utf-8"
            )
            set_scope({"style.css"}, "fixture")
            report = unused_css_detector.run(SimpleNamespace(path=root))
            self.assertFalse(any(item["rule"] == "UNUSED_CLASS"
                                 for item in report.items))

    def test_high_confidence_conventions_are_scanned(self):
        with tempfile.TemporaryDirectory() as root:
            Path(root, "app.html").write_text(
                '<svg></svg><img src="data:image/png;base64,AAAA">\n',
                encoding="utf-8",
            )
            set_scope({"app.html"}, "fixture")
            report = convention_audit.run(SimpleNamespace(path=root))
            rules = {item["rule"] for item in report.items}
            self.assertEqual({"BASE64_IMAGE"}, rules)

    def test_formatting_is_left_to_the_code_around_it(self):
        with tempfile.TemporaryDirectory() as root:
            Path(root, "style.css").write_text(
                ".a {\n  color: red;\n  margin: 0;\n}\n.b { top: 0; left: 0; }\n.empty i.fa-solid { display: block; }\n",
                encoding="utf-8",
            )
            set_scope({"style.css"}, "fixture")
            report = lint_rules.run(SimpleNamespace(path=root))
            self.assertEqual(["CSS_ICON_BLOCK"], [item["rule"] for item in report.items])

    def test_a_heredoc_opener_is_not_an_html_tag_but_a_bare_html_is(self):
        with tempfile.TemporaryDirectory() as root:
            Path(root, "view.php").write_text(
                "<?php\n$a = <<<HTML\n<div>x</div>\nHTML;\n?>\n<html><body></body></html>\n",
                encoding="utf-8",
            )
            set_scope({"view.php"}, "fixture")
            report = a11y_audit.run(SimpleNamespace(path=root))
            lines = [item["line"] for item in report.items if item["rule"] == "HTML_NO_LANG"]
            self.assertEqual([6], lines)

    def test_configured_lockstep_rule_fires_for_a_half_finished_release(self):
        """The `lockstep` rule kind, exercised through whatever local/ actually configures.

        Skips cleanly when no local overlay is installed — that is the normal state on a machine
        other than the author's, and a shared skill must not fail there.
        """
        rules = [r for r in convention_audit._load_project_rules() if r.get("kind") == "lockstep"]
        if not rules:
            self.skipTest("no local/project-rules.json lockstep rule configured")
        rule = rules[0]
        with tempfile.TemporaryDirectory() as parent:
            root = Path(parent, rule["project"])
            root.mkdir()
            first = rule["paths"][0]
            target = Path(root, first)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text("// changed\n", encoding="utf-8")
            set_scope({first}, "fixture")
            report = convention_audit.run(SimpleNamespace(path=str(root)))
            self.assertTrue(any(item["rule"] == rule["code"] for item in report.items),
                            f"{rule['code']} did not fire when only {first} changed")

    def test_reviewed_baseline_matches_exact_source_context(self):
        with tempfile.TemporaryDirectory() as root:
            line = '$q = $pdo->prepare("SELECT * FROM users WHERE id = ?");'
            Path(root, "app.php").write_text(line + "\n", encoding="utf-8")
            Path(root, ".audit-baseline.json").write_text(json.dumps({
                "entries": [{
                    "scanner": "security_audit",
                    "rule": "SQL_INJECTION",
                    "file": "app.php",
                    "line": 1,
                    "context": line,
                    "reason": "Reviewed fixture",
                }]
            }), encoding="utf-8")
            report = Report("security_audit")
            report.add("app.php", 1, "SQL_INJECTION", "fixture finding")
            accepted, diagnostics = apply_baseline([(report, True)], root)
            self.assertEqual(accepted, 1)
            self.assertFalse(report.items)
            self.assertFalse(diagnostics)

    def test_git_scope_includes_modified_and_untracked_files(self):
        git = find_git()
        if not git:
            self.skipTest("git unavailable")
        with tempfile.TemporaryDirectory() as root:
            commands = [
                ["init", "-q"],
                ["config", "user.email", "audit@example.invalid"],
                ["config", "user.name", "Audit Test"],
            ]
            for args in commands:
                subprocess.run([git, *args], cwd=root, check=True,
                               capture_output=True)
            Path(root, "tracked.js").write_text("const a = 1;\n", encoding="utf-8")
            subprocess.run([git, "add", "tracked.js"], cwd=root, check=True,
                           capture_output=True)
            subprocess.run([git, "commit", "-qm", "fixture"], cwd=root,
                           check=True, capture_output=True)
            Path(root, "tracked.js").write_text("const a = 2;\n", encoding="utf-8")
            Path(root, "new.css").write_text(".x{color:red;}\n", encoding="utf-8")
            self.assertEqual(git_changed(root), {"tracked.js", "new.css"})

    def test_icon_block_exempts_a_drawn_shape_but_still_flags_a_glyph(self):
        """The house style puts a bar's colour on a parent rule, so size alone must exempt."""
        with tempfile.TemporaryDirectory() as tmp:
            css = Path(tmp) / "a.css"
            css.write_text(".chart .bar i{height:100%;display:block;}\n"
                           ".empty i{display:block;font-size:3rem;}\n", encoding="utf-8")
            report = Report("lint_rules")
            lint_rules.lint_css(report, tmp)
            rules = [i for i in report.items if i["rule"] == "CSS_ICON_BLOCK"]
            self.assertEqual(len(rules), 1, f"expected only the glyph to flag, got {rules}")
            self.assertEqual(rules[0]["line"], 2)


class PatchTests(unittest.TestCase):
    """patch.py — every way the hand-written patch scripts failed must be impossible here."""

    def _run(self, root: Path, spec: str, *extra: str) -> subprocess.CompletedProcess:
        (root / "spec.txt").write_text(spec, encoding="utf-8")
        return subprocess.run([sys.executable, str(Path(__file__).with_name("patch.py")),
                               str(root / "spec.txt"), "--root", str(root), *extra],
                              capture_output=True, text=True, encoding="utf-8")

    def test_crlf_bom_and_backslashes_survive_byte_exactly(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "a.php").write_bytes(b"\xef\xbb\xbf<?php\r\n$p = 'C:\\\\x\\n';\r\n$q = 1;\r\n")
            spec = "@@@ a.php\n<<<<<<< OLD\n$p = 'C:\\\\x\\n';\n$q = 1\n======= NEW\n$p = 'D:\\\\y\\t';\n$q = 2\n>>>>>>> END\n"
            r = self._run(root, spec)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertEqual((root / "a.php").read_bytes(),
                             b"\xef\xbb\xbf<?php\r\n$p = 'D:\\\\y\\t';\r\n$q = 2;\r\n", "CRLF, BOM, backslashes kept")

    def test_one_missing_anchor_writes_no_file_at_all(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "a.txt").write_text("alpha\n", encoding="utf-8")
            (root / "b.txt").write_text("beta\ngamma\n", encoding="utf-8")
            spec = ("@@@ a.txt\n<<<<<<< OLD\nalpha\n======= NEW\nALPHA\n>>>>>>> END\n"
                    "@@@ b.txt\n<<<<<<< OLD\nbeta\ndelta\n======= NEW\nx\n>>>>>>> END\n")
            r = self._run(root, spec)
            self.assertEqual(r.returncode, 1, "a missing anchor must fail")
            self.assertEqual((root / "a.txt").read_text(encoding="utf-8"), "alpha\n", "all or nothing")
            self.assertIn("occurs at line(s) 1", r.stdout, "the miss says where")

    def test_counts_are_exact_and_check_writes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "c.css").write_text("a{color:red}\nb{color:red}\n", encoding="utf-8")
            once = "@@@ c.css\n<<<<<<< OLD\ncolor:red\n======= NEW\ncolor:blue\n>>>>>>> END\n"
            r = self._run(root, once)
            self.assertEqual(r.returncode, 1, "a double anchor must be refused")
            self.assertIn("expected 1x, found 2x", r.stdout)
            twice = once.replace("<<<<<<< OLD\n", "<<<<<<< OLD x2\n")
            self.assertEqual(self._run(root, twice, "--check").returncode, 0)
            self.assertIn("red", (root / "c.css").read_text(encoding="utf-8"), "--check wrote the file")
            self.assertEqual(self._run(root, twice).returncode, 0)
            self.assertEqual((root / "c.css").read_text(encoding="utf-8"), "a{color:blue}\nb{color:blue}\n")

    def test_deleting_whole_lines_leaves_no_empty_line(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "g.txt").write_bytes(b"keep1\r\ndrop1\r\ndrop2\r\nkeep2\r\nxdrop1\r\n")
            spec = "@@@ g.txt\n<<<<<<< OLD\ndrop1\ndrop2\n======= NEW\n>>>>>>> END\n"
            self.assertEqual(self._run(root, spec).returncode, 0)
            self.assertEqual((root / "g.txt").read_bytes(), b"keep1\r\nkeep2\r\nxdrop1\r\n",
                             "whole lines go with their line break")
            mid = "@@@ g.txt\n<<<<<<< OLD\ndrop1\n======= NEW\n>>>>>>> END\n"
            self.assertEqual(self._run(root, mid).returncode, 0)
            self.assertEqual((root / "g.txt").read_bytes(), b"keep1\r\nkeep2\r\nx\r\n",
                             "text ending mid-line keeps the line break")

    def test_a_malformed_spec_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "a.txt").write_text("x\n", encoding="utf-8")
            r = self._run(root, "@@@ a.txt\n<<<<<<< OLD\nx\n>>>>>>> END\n")
            self.assertEqual(r.returncode, 2, "a malformed spec exits 2")
            self.assertIn("has no", r.stderr)


class FalsifyTests(unittest.TestCase):
    """falsify.py — mutations from an unescaped spec, so no script has to build the JSON."""

    GUARD = b"<?php\r\n// note\r\nif ($user->isAdmin()) {\r\n    $path = 'C:\\data';\r\n}\r\n"
    CHECK = ('import sys\nt = open("guard.php", "rb").read()\n'
             'if b"isAdmin()" not in t:\n    print("admin gate missing here")\n    sys.exit(1)\nprint("ok")\n')

    def _run(self, root: Path, name: str, mutations: str, *extra: str) -> subprocess.CompletedProcess:
        (root / "guard.php").write_bytes(self.GUARD)
        (root / "check.py").write_text(self.CHECK, encoding="utf-8")
        (root / name).write_text(mutations, encoding="utf-8")
        return subprocess.run([sys.executable, str(Path(__file__).with_name("falsify.py")),
                               "--suite", f'"{sys.executable}" check.py',
                               "--mutations", str(root / name), "--cwd", str(root), *extra],
                              capture_output=True, text=True, encoding="utf-8")

    def test_spec_blocks_carry_their_own_name_and_expect(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            spec = ("@@@ guard.php\nname: admin gate\nexpect: admin gate missing here\n"
                    "<<<<<<< OLD\nif ($user->isAdmin()) {\n    $path = 'C:\\data';\n"
                    "======= NEW\nif (true) {\n    $path = 'C:\\data';\n>>>>>>> END\n\n"
                    "<<<<<<< OLD\n// note\n======= NEW\n// changed\n>>>>>>> END\n")
            r = self._run(root, "m.txt", spec)
            self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
            self.assertRegex(r.stdout, r"RED +admin gate +for the right reason \('admin gate missing here'\)",
                             "a multi-line LF anchor with a backslash matched the CRLF file")
            self.assertRegex(r.stdout, r"GREEN +mutation 2 +<-- VACUOUS", "an unnamed block inherits nothing")
            self.assertIn("falsified 1/2", r.stdout)
            self.assertEqual((root / "guard.php").read_bytes(), self.GUARD, "restored byte-exactly")

    def test_repeat_count_refused_and_json_still_accepted(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            r = self._run(root, "m.txt", "@@@ guard.php\n<<<<<<< OLD x2\nnote\n======= NEW\n>>>>>>> END\n")
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("must be unique", r.stderr)
            r = self._run(root, "m.json", json.dumps([{"name": "gate", "file": "guard.php",
                                                       "old": "isAdmin()", "new": "isUser()",
                                                       "expect": "admin gate missing here"}]))
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("falsified 1/1", r.stdout)

    def test_a_crlf_anchor_matches_an_lf_checkout(self):
        # Stored mutations carry CRLF; a checkout with LF files skipped them all (2026-12-25).
        with tempfile.TemporaryDirectory() as tmp, \
                patch.object(self, "GUARD", self.GUARD.replace(b"\r\n", b"\n")), \
                patch.object(self, "CHECK", self.CHECK.replace(
                    'if b"isAdmin', 'if b"\\r" in t:\n    print("mixed line endings")\n    sys.exit(1)\nif b"isAdmin')):
            r = self._run(Path(tmp), "m.json", json.dumps([{
                "name": "gate", "file": "guard.php", "expect": "admin gate missing here",
                "old": "if ($user->isAdmin()) {\r\n    $path", "new": "if (true) {\r\n    $path"}]))
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("falsified 1/1", r.stdout)

    TWO = ("@@@ guard.php\nname: admin gate\nexpect: admin gate missing here\n"
           "<<<<<<< OLD\nisAdmin()\n======= NEW\nisUser()\n>>>>>>> END\n"
           "name: dollar\n<<<<<<< OLD\n$\n======= NEW\n>>>>>>> END\n")

    def test_check_reports_each_anchor_without_running_the_suite(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = self._run(Path(tmp), "m.txt", self.TWO, "--check")
            self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
            self.assertRegex(r.stdout, r"ok +admin gate +anchor occurs 1x")
            self.assertRegex(r.stdout, r"BAD +dollar +anchor occurs 2x")
            self.assertIn("check: 1/2 anchors unique", r.stdout)
            self.assertNotIn("PRECONDITION", r.stdout, "--check never runs the suite")

    def test_only_runs_the_named_mutations_and_refuses_unknown_names(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = self._run(Path(tmp), "m.txt", self.TWO, "--only", "admin gate")
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("falsified 1/1", r.stdout)
            self.assertNotIn("dollar", r.stdout)
            r = self._run(Path(tmp), "m.txt", self.TWO, "--only", "admin gate,typo")
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("no mutation called: typo", r.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
