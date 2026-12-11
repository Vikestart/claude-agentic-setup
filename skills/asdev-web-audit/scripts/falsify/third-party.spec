@@@ skills/asdev-web-audit/scripts/third_party_audit.py
name: the allowlist is ignored
expect: FAIL third-party allowlist
<<<<<<< OLD
                if host in seen or is_local(host) or allowed(host, hosts):
======= NEW
                if host in seen or is_local(host):
>>>>>>> END

name: a wildcard also accepts a look-alike domain
expect: FAIL third-party allowlist
<<<<<<< OLD
            if host.endswith(entry[1:]):
======= NEW
            if host.endswith(entry[2:]):
>>>>>>> END

name: every link tag counts as a request
expect: FAIL third-party quiet
<<<<<<< OLD
            if _LINK_REL.search(tag):
======= NEW
            if True:
>>>>>>> END

name: commented-out lines are reported
expect: FAIL third-party quiet
<<<<<<< OLD
            if is_comment_line(stripped, ext) or stripped.startswith("<!--"):
======= NEW
            if False:
>>>>>>> END

name: a listed tracker is silenced
expect: FAIL third-party tracker
<<<<<<< OLD
            for tracker in sorted(trackers):
======= NEW
            for tracker in sorted(t for t in trackers if t not in hosts):
>>>>>>> END

name: stylesheets are not read
expect: FAIL third-party form css import
<<<<<<< OLD
    if ext in MARKUP or ext in STYLE:
======= NEW
    if ext in MARKUP:
>>>>>>> END

name: an address held in a string is missed
expect: FAIL third-party form held address
<<<<<<< OLD
            yield "script or font address", match.group(1)
======= NEW
            pass
>>>>>>> END

name: the reserved .example names are reported
expect: FAIL third-party reserved name
<<<<<<< OLD
            or host.endswith((".localhost", ".test", ".invalid", ".local", ".example"))
======= NEW
            or host.endswith((".localhost", ".test", ".invalid", ".local"))
>>>>>>> END

name: a server-side download address is reported
expect: FAIL third-party server download
<<<<<<< OLD
    if ext in SCRIPT or ext in (".html", ".htm"):
======= NEW
    if True:
>>>>>>> END

name: unserved folders are scanned
expect: FAIL third-party unserved folder
<<<<<<< OLD
    for rel in iter_files(MARKUP + SCRIPT + STYLE, args.path, UNSERVED):
======= NEW
    for rel in iter_files(MARKUP + SCRIPT + STYLE, args.path):
>>>>>>> END

name: a web socket address is missed
expect: FAIL third-party form web socket
<<<<<<< OLD
_URL = r"""(?:(?:https?|wss?):)?//
======= NEW
_URL = r"""(?:https?:)?//
>>>>>>> END

name: a user name before the @ is taken for the host
expect: FAIL third-party form userinfo
<<<<<<< OLD
//(?:[^/\s"'`<>@]*@)?([A-Za-z0-9-]+
======= NEW
//([A-Za-z0-9-]+
>>>>>>> END

name: an XHR request is missed
expect: FAIL third-party form xhr
<<<<<<< OLD
r"""\.open\(\s*["'](?:GET|
======= NEW
r"""\.never\(\s*["'](?:GET|
>>>>>>> END

name: a font service in a string is missed
expect: FAIL third-party font service
<<<<<<< OLD
            yield "font service", match.group(1)
======= NEW
            pass
>>>>>>> END

name: an import map is missed
expect: FAIL third-party form import map
<<<<<<< OLD
            yield "import map", match.group(1)
======= NEW
            pass
>>>>>>> END

name: later srcset candidates are not read
expect: FAIL third-party form second srcset
<<<<<<< OLD
            for match in re.finditer(_URL, double or single):
======= NEW
            for match in []:
>>>>>>> END

name: a beacon is missed
expect: FAIL third-party form beacon
<<<<<<< OLD
\b(?:fetch|sendBeacon|importScripts|WebSocket|
======= NEW
\b(?:fetch|WebSocket|
>>>>>>> END

name: a module preload is missed
expect: FAIL third-party form modulepreload
<<<<<<< OLD
modulepreload|prefetch|prerender|icon|
======= NEW
prefetch|prerender|icon|
>>>>>>> END

name: a video poster is missed
expect: FAIL third-party form poster
<<<<<<< OLD
<(?:img|source|video|audio|track|input)\b
======= NEW
<(?:img|source|audio|track|input)\b
>>>>>>> END

name: an embed is missed
expect: FAIL third-party form embed
<<<<<<< OLD
<(?:iframe|frame|embed)\b
======= NEW
<(?:iframe|frame)\b
>>>>>>> END

name: a tracker named in page text is reported
expect: FAIL third-party mention
<<<<<<< OLD
            rx = _TRACKER_BARE if "-src " in line else _TRACKER
======= NEW
            rx = _TRACKER_BARE
>>>>>>> END

@@@ skills/asdev-web-audit/scripts/_common.py
name: an indented path under hosts is read as a host
expect: FAIL third-party indented path
<<<<<<< OLD
                yield line, in_hosts and bool(_HOST_ENTRY.match(line))
======= NEW
                yield line, in_hosts
>>>>>>> END

name: the hosts section is read as path globs
expect: FAIL third-party ignore parsing
<<<<<<< OLD
        if is_host:
            continue
======= NEW
        if False:
            continue
>>>>>>> END

@@@ skills/asdev-web-audit/scripts/audit_all.py
name: the scanner becomes blocking
expect: FAIL third-party gate
<<<<<<< OLD
    ("third_party_audit", False),
======= NEW
    ("third_party_audit", True),
>>>>>>> END
