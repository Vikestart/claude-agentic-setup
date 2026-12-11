"""Tests for third_party_audit.py and the `hosts:` section of .auditignore."""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import _common  # noqa: E402
import audit_all  # noqa: E402
import third_party_audit  # noqa: E402


def scan(files: dict[str, str]) -> list[tuple[str, str]]:
    """(rule, message) for a throwaway project holding `files`."""
    with tempfile.TemporaryDirectory() as root:
        for name, body in files.items():
            Path(root, name).parent.mkdir(parents=True, exist_ok=True)
            Path(root, name).write_text(body, encoding="utf-8")
        _common._TREE_CACHE.clear()
        _common._TEXT_CACHE.clear()
        _common._IGNORE_CACHE.clear()
        report = third_party_audit.run(SimpleNamespace(path=root))
    return [(item["rule"], item["message"]) for item in report.items]


class Forms(unittest.TestCase):
    CASES = {
        "script": ("a.html", '<script src="https://cdn.one.io/x.js"></script>'),
        "protocol relative": ("a.php", '<script src="//cdn.one.io/x"></script>'),
        "stylesheet": ("a.html", '<link href="https://cdn.one.io/c" rel="stylesheet">'),
        "preconnect": ("a.php", '<link rel="preconnect" href="https://cdn.one.io">'),
        "iframe": ("a.html", '<iframe src="https://cdn.one.io/v/1"></iframe>'),
        "image": ("a.html", '<img alt="" src="https://cdn.one.io/p.png">'),
        "object": ("a.html", '<object data="https://cdn.one.io/p.pdf"></object>'),
        "css import": ("a.css", '@import "https://cdn.one.io/c";'),
        "font face": ("a.css", "@font-face { src: url(https://cdn.one.io/f) }"),
        "es import": ("a.js", 'import { a } from "https://cdn.one.io/m";'),
        "bare import": ("a.js", "import 'https://cdn.one.io/m';"),
        "dynamic import": ("a.js", "const m = await import('https://cdn.one.io/m');"),
        "src assignment": ("a.js", "tag.src = 'https://cdn.one.io/api';"),
        "set attribute": ("a.js", "tag.setAttribute('src', 'https://cdn.one.io/api');"),
        "fetch": ("a.js", "fetch(`https://cdn.one.io/v1/${id}`);"),
        "held address": ("a.js", "const API = 'https://cdn.one.io/api.js?v=1';"),
        "beacon": ("a.js", "navigator.sendBeacon('https://cdn.one.io/b', d);"),
        "event source": ("a.js", "new EventSource('https://cdn.one.io/e');"),
        "worker import": ("a.js", "importScripts('https://cdn.one.io/w');"),
        "web socket": ("a.js", 'new WebSocket("wss://cdn.one.io/chat");'),
        "xhr": ("a.js", "xhr.open('GET', 'https://cdn.one.io/api');"),
        "userinfo": ("a.js", 'fetch("https://cdn.paddle.com@cdn.one.io/x");'),
        "second srcset": ("a.html", '<img alt="" srcset="/a.png 1x, https://cdn.one.io/b.png 2x">'),
        "poster": ("a.html", '<video poster="https://cdn.one.io/p.jpg"></video>'),
        "embed": ("a.html", '<embed src="https://cdn.one.io/p">'),
        "preload": ("a.html", '<link rel="preload" href="https://cdn.one.io/p" as="font">'),
        "modulepreload": ("a.html", '<link rel="modulepreload" href="https://cdn.one.io/m">'),
        "icon": ("a.html", '<link rel="icon" href="https://cdn.one.io/i">'),
        "manifest": ("a.html", '<link rel="manifest" href="https://cdn.one.io/m">'),
        "import map": ("a.php", '{"imports": {"lit": "https://cdn.one.io/lit.js"}}'),
    }

    def test_each_form_is_reported_once(self):
        for label, (name, line) in self.CASES.items():
            with self.subTest(label):
                found = scan({name: line + "\n"})
                self.assertEqual(len(found), 1, f"FAIL third-party form {label}: {found}")
                self.assertEqual(found[0][0], "THIRD_PARTY")
                self.assertTrue(found[0][1].endswith("from cdn.one.io"),
                                f"FAIL third-party form {label}: {found}")

    def test_what_sends_nothing_is_left_alone(self):
        quiet = {
            "a.html": '<a href="https://other.io/page">out</a>\n'
                      '<link rel="canonical" href="https://other.io/page">\n'
                      '<meta property="og:image" content="https://other.io/p.png">\n'
                      '<!-- <script src="https://other.io/x.js"></script> -->\n'
                      '<script src="/js/app.js"></script>\n'
                      '<script src="https://<?= $host ?>/x"></script>\n',
            "a.js": "// import 'https://other.io/m';\n"
                    "location.href = 'https://other.io/login';\n"
                    "fetch('/api/me');\n"
                    "fetch('http://localhost/x'); fetch('https://api.example.com/x');\n",
            "a.css": "/* @import 'https://other.io/c'; */\nbody { background: url(/img/a.png) }\n",
        }
        self.assertEqual(scan(quiet), [], "FAIL third-party quiet")

    def test_reserved_names_server_downloads_and_unserved_folders_are_left_alone(self):
        tag = '<script src="https://other.io/x.js"></script>\n'
        self.assertEqual(scan({"a.js": "fetch('https://elsewhere.example/x');\n"}), [],
                         "FAIL third-party reserved name")
        self.assertEqual(scan({"a.php": "<?php $font = 'https://other.io/f.woff2';\n"}), [],
                         "FAIL third-party server download")
        self.assertEqual(scan({"tests/a.html": tag, ".docs/proofs/b.html": tag}), [],
                         "FAIL third-party unserved folder")


class Mentions(unittest.TestCase):
    def test_a_font_service_in_a_string_is_a_request(self):
        found = scan({"a.js": "link.href = 'https://fonts.googleapis.com/css2?family=Inter';\n"})
        self.assertEqual(found, [("THIRD_PARTY", "font service from fonts.googleapis.com")],
                         "FAIL third-party font service")

    def test_a_link_or_a_sentence_about_a_tracker_is_not_one(self):
        page = ('<p>We never use google-analytics.com or hotjar.com.</p>\n'
                '<a href="https://posthog.com/">PostHog</a> <a href="https://fonts.bunny.net">fonts</a>\n')
        self.assertEqual(scan({"a.html": page}), [], "FAIL third-party mention")
        policy = scan({"a.php": '<?php $csp = "script-src \'self\' *.hotjar.com";\n'})
        self.assertEqual([rule for rule, _ in policy], ["TRACKER_HOST"], "FAIL third-party policy line")


class Allowlist(unittest.TestCase):
    PAGE = ('<script src="https://our.no/a.js"></script>\n'
            '<script src="https://challenges.cloudflare.com/api.js"></script>\n'
            '<script src="https://cdn.paddle.com/paddle.js"></script>\n'
            '<script src="https://evilpaddle.com/x.js"></script>\n'
            '<script src="https://sub.our.no/a.js"></script>\n')
    IGNORE = ("build/\nhosts:\n  our.no                       # own\n\n"
              "  challenges.cloudflare.com\n  *.paddle.com\n*.scratch.*\n")

    def test_listed_hosts_pass_and_look_alikes_do_not(self):
        messages = [m for _, m in scan({"a.html": self.PAGE, ".auditignore": self.IGNORE})]
        self.assertEqual(messages, ["script from evilpaddle.com", "script from sub.our.no"],
                         "FAIL third-party allowlist")

    def test_the_hosts_section_is_not_read_as_path_globs(self):
        with tempfile.TemporaryDirectory() as root:
            Path(root, ".auditignore").write_text(self.IGNORE, encoding="utf-8")
            _common._IGNORE_CACHE.clear()
            dirs, globs = _common.load_ignore_file(root)
            self.assertEqual((dirs, globs), ({"build"}, ["*.scratch.*"]),
                             "FAIL third-party ignore parsing")
            self.assertEqual(_common.load_hosts(root),
                             ["our.no", "challenges.cloudflare.com", "*.paddle.com"])

    def test_an_indented_path_under_hosts_stays_a_path(self):
        with tempfile.TemporaryDirectory() as root:
            Path(root, ".auditignore").write_text("hosts:\n  our.no\n  build2/\n", encoding="utf-8")
            _common._IGNORE_CACHE.clear()
            self.assertEqual(_common.load_ignore_file(root)[0], {"build2"}, "FAIL third-party indented path")
            self.assertEqual(_common.load_hosts(root), ["our.no"])


class Trackers(unittest.TestCase):
    def test_a_tracker_is_reported_even_when_listed_and_in_any_form(self):
        found = scan({
            "a.js": "const h = 'www.googletagmanager.com';\n",
            "b.html": '<script src="https://static.hotjar.com/c/h.js"></script>\n',
            ".auditignore": "hosts:\n  static.hotjar.com\n  hotjar.com\n  www.googletagmanager.com\n"
                            "  googletagmanager.com\n",
        })
        self.assertEqual([rule for rule, _ in found], ["TRACKER_HOST", "TRACKER_HOST"],
                         f"FAIL third-party tracker: {found}")


class Gate(unittest.TestCase):
    def test_it_is_registered_as_advisory(self):
        self.assertIn(("third_party_audit", False), audit_all.TOOLS, "FAIL third-party gate")

    def test_findings_never_fail_the_run(self):
        with tempfile.TemporaryDirectory() as root:
            Path(root, "a.html").write_text(Allowlist.PAGE, encoding="utf-8")
            result = subprocess.run(
                [sys.executable, os.path.join(HERE, "third_party_audit.py"), "--path", root],
                capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("5 finding(s)", result.stdout)


if __name__ == "__main__":
    outcome = unittest.main(exit=False).result
    passed = outcome.testsRun - len(outcome.failures) - len(outcome.errors)
    print(f"{passed}/{outcome.testsRun} ok")  # install/verify.py reads this line
    sys.exit(0 if outcome.wasSuccessful() else 1)
