"""Flag requests a browser would send to another host (advisory).

The rule it serves is asdev-blueprints' `privacy.third-party`: no browser request to another host
before consent, except what an action the user asked for needs. Hosts the project accepts, its own
included, are listed in its committed `.auditignore`:

    hosts:
      example-project.no           # our own
      challenges.cloudflare.com    # captcha on the sign-up form
      *.paddle.com                 # checkout

A name matches itself only; `*.name` matches its subdomains. Session-replay and tracker hosts are
reported even when listed: `privacy.analytics` forbids them.

Limits: one line at a time. A URL built at run time, split over lines or stored in a database is
not seen, and stays review work; so is a script address PHP keeps in a variable (a quoted address
there is as often a server-side download). `tests/` and `.docs/` are not served, so not read.

Run from a project root. See _common.py for shared behaviour and .auditignore.
"""

from __future__ import annotations

import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from _common import (ReadError, Report, cli, is_comment_line, iter_files,  # noqa: E402
                     load_hosts, read_text, strip_block_comments)

MARKUP = (".html", ".htm", ".php", ".phtml", ".twig", ".latte", ".svg")
SCRIPT = (".js", ".mjs", ".cjs", ".ts")
STYLE = (".css", ".scss")
UNSERVED = {"tests", ".docs"}

# An absolute or protocol-relative URL; group 1 is the host. A host built by a template
# (`https://<?= $host ?>`) has no dotted name here and is skipped.
_URL = r"""(?:https?:)?//([A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+)"""

_TAGS = [
    ("script", re.compile(r"""<script\b[^>]*?\bsrc\s*=\s*["']?""" + _URL, re.I)),
    ("frame", re.compile(r"""<(?:iframe|frame|embed)\b[^>]*?\bsrc\s*=\s*["']?""" + _URL, re.I)),
    ("object", re.compile(r"""<object\b[^>]*?\bdata\s*=\s*["']?""" + _URL, re.I)),
    ("media", re.compile(r"""<(?:img|source|video|audio|track|input)\b[^>]*?"""
                         r"""\b(?:src|srcset|poster)\s*=\s*["']?""" + _URL, re.I)),
]
_LINK_TAG = re.compile(r"<link\b[^>]*>", re.I)
# `canonical`, `alternate`, `me` and the like are addresses, not requests.
_LINK_REL = re.compile(r"""\brel\s*=\s*["']?[^"'>]*\b(?:stylesheet|preconnect|dns-prefetch|preload|"""
                       r"""modulepreload|prefetch|prerender|icon|apple-touch-icon|mask-icon|"""
                       r"""manifest)\b""", re.I)
_HREF = re.compile(r"""\bhref\s*=\s*["']?""" + _URL, re.I)

_CSS = [
    ("stylesheet import", re.compile(r"""@import\s+(?:url\()?\s*["']?""" + _URL, re.I)),
    ("css url()", re.compile(r"""\burl\(\s*["']?""" + _URL, re.I)),
]

_JS = [
    ("module import", re.compile(r"""\b(?:import|export)\b[^;"'`]*?\bfrom\s*["'`]""" + _URL)),
    ("module import", re.compile(r"""\bimport\s*\(?\s*["'`]""" + _URL)),
    ("script src", re.compile(r"""\.src\s*=\s*["'`]""" + _URL)),
    ("script src", re.compile(r"""setAttribute\(\s*["']src["']\s*,\s*["'`]""" + _URL)),
    ("browser request", re.compile(r"""\b(?:fetch|sendBeacon|importScripts|WebSocket|"""
                                   r"""EventSource)\s*\(\s*["'`]""" + _URL)),
]
# A script, style or font address held in a string, to be attached later.
_ASSET = re.compile(r"""["'`](?:https?:)?//([A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+)"""
                    r"""[^"'`\s]*\.(?:js|mjs|css|woff2?|ttf|otf)(?:[?#][^"'`\s]*)?["'`]""")

TRACKERS = (
    "google-analytics.com", "googletagmanager.com", "googlesyndication.com", "doubleclick.net",
    "connect.facebook.net", "facebook.com/tr", "analytics.tiktok.com", "snap.licdn.com",
    "hotjar.com", "clarity.ms", "fullstory.com", "logrocket.com", "logrocket.io", "mouseflow.com",
    "smartlook.com", "inspectlet.com", "crazyegg.com", "luckyorange.com", "contentsquare.net",
    "mxpnl.com", "api.mixpanel.com", "cdn.amplitude.com", "api.amplitude.com", "cdn.segment.com",
    "posthog.com",
)
_TRACKER = re.compile(r"(?<![A-Za-z0-9-])(" + "|".join(re.escape(t) for t in TRACKERS)
                      + r")(?![A-Za-z0-9-])", re.I)


def is_local(host: str) -> bool:
    """Loopback, reserved test names and documentation domains never leave the machine or ship."""
    return (host in ("127.0.0.1", "0.0.0.0")
            or host.endswith((".localhost", ".test", ".invalid", ".local", ".example"))
            or re.search(r"(?:^|\.)example\.(?:com|org|net)$", host) is not None)


def allowed(host: str, hosts: list[str]) -> bool:
    for entry in hosts:
        if entry.startswith("*."):
            if host.endswith(entry[1:]):
                return True
        elif host == entry:
            return True
    return False


def requests_in(line: str, ext: str):
    """Yield (kind, host) for each request the line would make a browser send."""
    if ext in MARKUP:
        for kind, rx in _TAGS:
            for match in rx.finditer(line):
                yield kind, match.group(1)
        for tag in _LINK_TAG.findall(line):
            if _LINK_REL.search(tag):
                for match in _HREF.finditer(tag):
                    yield "link", match.group(1)
    if ext in MARKUP or ext in STYLE:
        for kind, rx in _CSS:
            for match in rx.finditer(line):
                yield kind, match.group(1)
    if ext in MARKUP or ext in SCRIPT:
        for kind, rx in _JS:
            for match in rx.finditer(line):
                yield kind, match.group(1)
    if ext in SCRIPT or ext in (".html", ".htm"):
        for match in _ASSET.finditer(line):
            yield "script or font address", match.group(1)


def run(args) -> Report:
    report = Report("third_party", advisory=True)
    hosts = load_hosts(args.path)
    for rel in iter_files(MARKUP + SCRIPT + STYLE, args.path, UNSERVED):
        try:
            text = read_text(os.path.join(args.path, rel))
        except ReadError as exc:
            report.unread(rel, str(exc))
            continue
        report.scanned += 1
        ext = os.path.splitext(rel)[1].lower()
        if ext in STYLE:
            text = strip_block_comments(text)
        for number, line in enumerate(text.splitlines(), 1):
            stripped = line.strip()
            if is_comment_line(stripped, ext) or stripped.startswith("<!--"):
                continue
            trackers = {m.group(1).lower() for m in _TRACKER.finditer(line)}
            for tracker in sorted(trackers):
                report.add(rel, number, "TRACKER_HOST",
                           f"{tracker}: tracker or session replay, forbidden by privacy.analytics")
            seen: set[str] = set()
            for kind, host in requests_in(line, ext):
                host = host.lower()
                if host in seen or is_local(host) or allowed(host, hosts):
                    continue
                if any(host == t or host.endswith("." + t) for t in trackers):
                    continue
                seen.add(host)
                report.add(rel, number, "THIRD_PARTY", f"{kind} from {host}")
    return report


if __name__ == "__main__":
    cli(run, "Flag browser requests to other hosts (advisory).")
