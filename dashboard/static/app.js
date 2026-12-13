/* Owner tasks dashboard: the page over /api/lists and /api/act (contract in ../server.py).
   A classic script loaded in <head>: it sets the theme before first paint, the rest waits for the DOM.
   Every piece of list text goes in with textContent or DOM calls; links only http(s). */
"use strict";
(function () {
  const doc = document;
  const root = doc.documentElement;

  /* ---------------------------------------------------------------- storage (never fatal) */
  const store = {
    get(area, k) { try { return window[area].getItem(k); } catch (e) { return null; } },
    set(area, k, v) { try { if (v === null) window[area].removeItem(k); else window[area].setItem(k, v); } catch (e) { /* private mode */ } },
    json(area, k) { try { const v = JSON.parse(store.get(area, k) || "null"); return v && typeof v === "object" ? v : {}; } catch (e) { return {}; } },
  };

  /* ---------------------------------------------------------------- theme, before paint */
  const THEME = "ownerTasks.theme";
  const sysDark = window.matchMedia("(prefers-color-scheme: dark)");
  function chosenTheme() { const t = store.get("localStorage", THEME); return t === "dark" || t === "light" ? t : null; }
  function applyTheme() { const t = chosenTheme(); if (t) root.dataset.theme = t; else delete root.dataset.theme; }
  function effectiveTheme() { return chosenTheme() || (sysDark.matches ? "dark" : "light"); }
  applyTheme();

  /* ---------------------------------------------------------------- small DOM helpers */
  function el(tag, cls, text) {
    const n = doc.createElement(tag);
    if (cls) n.className = cls;
    if (text !== undefined && text !== null) n.textContent = String(text);
    return n;
  }
  const SVGNS = "http://www.w3.org/2000/svg";
  const ICONS = {
    brand: [18, "0 0 18 18", [["rect", { x: 1, y: 1, width: 16, height: 16, rx: 5, fill: "currentColor", stroke: "none" }],
      ["path", { d: "M5.5 9.2 8 11.6l4.5-5" }]], 1.8],
    all:[16, "0 0 16 16", [["rect", { x: 2.5, y: 2.5, width: 4.5, height: 4.5, rx: 1 }], ["rect", { x: 9, y: 2.5, width: 4.5, height: 4.5, rx: 1 }],
      ["rect", { x: 2.5, y: 9, width: 4.5, height: 4.5, rx: 1 }], ["rect", { x: 9, y: 9, width: 4.5, height: 4.5, rx: 1 }]]],
    job: [16, "0 0 16 16", [["circle", { cx: 8, cy: 5.5, r: 2.5 }], ["path", { d: "M3 13.5c.8-2.4 2.7-3.5 5-3.5s4.2 1.1 5 3.5" }]]],
    q: [16, "0 0 16 16", [["path", { d: "M2.5 4.5a2 2 0 0 1 2-2h7a2 2 0 0 1 2 2v5a2 2 0 0 1-2 2H7l-3 2.5v-2.6a2 2 0 0 1-1.5-1.9z" }]]],
    scr: [16, "0 0 16 16", [["rect", { x: 2, y: 2.5, width: 12, height: 8.5, rx: 1.5 }], ["path", { d: "M6 13.5h4" }]]],
    later: [16, "0 0 16 16", [["circle", { cx: 8, cy: 8, r: 5.5 }], ["path", { d: "M8 5v3l2 1.5" }]]],
    copy: [14, "0 0 16 16", [["rect", { x: 5, y: 5, width: 8.5, height: 8.5, rx: 1.5 }],
      ["path", { d: "M11 5V3.5A1.5 1.5 0 0 0 9.5 2h-6A1.5 1.5 0 0 0 2 3.5v6A1.5 1.5 0 0 0 3.5 11H5" }]]],
    check: [12, "0 0 12 12", [["path", { d: "M2.5 6.2 5 8.6l4.5-5" }]], 2],
  };
  function icon(name) {
    const [size, box, parts, width] = ICONS[name];
    const s = doc.createElementNS(SVGNS, "svg");
    const attrs = { width: size, height: size, viewBox: box, fill: "none", stroke: "currentColor", "stroke-width": width || 1.5,
      "stroke-linecap": "round", "stroke-linejoin": "round", "aria-hidden": "true", focusable: "false" };
    for (const k in attrs) s.setAttribute(k, String(attrs[k]));
    for (const [tag, a] of parts) {
      const c = doc.createElementNS(SVGNS, tag);
      for (const k in a) c.setAttribute(k, String(a[k]));
      s.append(c);
    }
    return s;
  }
  function kbd(k) { return el("kbd", "", k); }
  function plural(n, one, many) { return n === 1 ? one : many; }
  function hhmm(iso) { const m = /T(\d{2}:\d{2})/.exec(iso || ""); return m ? m[1] : ""; }
  function nowHHMM() { const d = new Date(); return String(d.getHours()).padStart(2, "0") + ":" + String(d.getMinutes()).padStart(2, "0"); }

  /* ---------------------------------------------------------------- rich text (a small, safe subset) */
  const INLINE = /`([^`]+)`|\*\*(?=\S)(.+?)\*\*|\[([^\]]+)\]\(([^()\s]+)\)/g;
  function inline(parent, text, noLinks) {
    let at = 0;
    const s = String(text);
    INLINE.lastIndex = 0;
    const found = [];
    let m;
    while ((m = INLINE.exec(s)) !== null) found.push([m.index, m[0], m[1], m[2], m[3], m[4]]);
    for (const [i, whole, code, bold, ltext, url] of found) {
      if (i < at) continue;
      if (i > at) parent.append(doc.createTextNode(s.slice(at, i)));
      if (code !== undefined) parent.append(el("code", "", code));
      else if (bold !== undefined) { const b = el("strong"); inline(b, bold, noLinks); parent.append(b); }
      else if (noLinks) parent.append(doc.createTextNode(whole));
      else parent.append(link(ltext, url, whole));
      at = i + whole.length;
    }
    if (at < s.length) parent.append(doc.createTextNode(s.slice(at)));
  }
  function link(text, url, whole) {
    if (/^https?:\/\//i.test(url)) {
      let u = null;
      try { u = new URL(url); } catch (e) { u = null; }
      if (u && (u.protocol === "http:" || u.protocol === "https:")) {
        const a = el("a");
        a.href = u.href;
        a.target = "_blank";
        a.rel = "noopener noreferrer";
        inline(a, text, true);
        return a;
      }
    } else if (!/^[a-z][a-z0-9+.-]*:/i.test(url) && !url.startsWith("//") && !url.startsWith("\\\\")) {
      const r = el("span", "ref");
      r.title = url;
      inline(r, text, true);
      return r;
    }
    return doc.createTextNode(whole);
  }

  const FENCE = /^(\s*)(`{3,}|~{3,})\s*([^\s`]*)/;
  const BUL = /^(\s*)[-*+]\s+(.*)$/;
  const LANG = { powershell: "PowerShell", ps1: "PowerShell", pwsh: "PowerShell", bash: "Bash", sh: "Shell", shell: "Shell",
    cmd: "Cmd", bat: "Batch", python: "Python", py: "Python", json: "JSON", js: "JavaScript", javascript: "JavaScript",
    ts: "TypeScript", html: "HTML", css: "CSS", php: "PHP", sql: "SQL", md: "Markdown", markdown: "Markdown", yaml: "YAML",
    yml: "YAML", text: "Text", txt: "Text", diff: "Diff", ini: "INI", xml: "XML", toml: "TOML" };
  function indentOf(ln) { return ln.length - ln.trimStart().length; }
  function dedent(lines) {
    const cut = Math.min(...lines.filter(l => l.trim()).map(indentOf), Infinity);
    return cut === Infinity || cut === 0 ? lines.slice() : lines.map(l => (l.trim() ? l.slice(cut) : ""));
  }
  function stripIndent(ln, n) { let k = 0; while (k < n && (ln[k] === " " || ln[k] === "\t")) k++; return ln.slice(k); }

  function codeBlock(lang, text) {
    const box = el("div", "code");
    const head = el("div", "code-h");
    const word = lang ? (LANG[lang.toLowerCase()] || lang.charAt(0).toUpperCase() + lang.slice(1)) : "Code";
    head.append(el("span", "", word));
    const btn = el("button", "copy");
    btn.type = "button";
    const label = el("span", "", "Copy");
    btn.append(icon("copy"), label);
    btn.setAttribute("aria-label", "Copy this " + word + " block");
    const pre = el("pre");
    pre.textContent = text;
    btn.addEventListener("click", () => copyText(text, pre, btn, label));
    head.append(btn);
    box.append(head, pre);
    return box;
  }
  function copyText(text, pre, btn, label) {
    const done = () => {
      btn.classList.add("is-copied"); label.textContent = "Copied";
      setTimeout(() => { btn.classList.remove("is-copied"); label.textContent = "Copy"; }, 1500);
    };
    const fallback = () => { const r = doc.createRange(); r.selectNodeContents(pre); const sel = window.getSelection(); sel.removeAllRanges(); sel.addRange(r); };
    if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(text).then(done, fallback);
    else fallback();
  }

  function fence(parent, lines, i) {
    const m = FENCE.exec(lines[i]);
    const ind = m[1].length, mark = m[2];
    const body = [];
    i++;
    while (i < lines.length) {
      const c = /^\s*(`{3,}|~{3,})\s*$/.exec(lines[i]);
      if (c && c[1][0] === mark[0] && c[1].length >= mark.length) { i++; break; }
      body.push(stripIndent(lines[i], ind));
      i++;
    }
    parent.append(codeBlock(m[3], body.join("\n")));
    return i;
  }

  function bullets(parent, lines, i) {
    const base = indentOf(lines[i]);
    const ul = el("ul");
    parent.append(ul);
    let li = null, sub = null, subLi = null, subInd = 0, cur = null;
    const flush = () => { if (cur && cur.buf.length) inline(cur.host, cur.buf.join(" ")); cur = null; };
    const open = host => { const target = host.childNodes.length ? host.appendChild(el("div")) : host; cur = { host: target, buf: [] }; };
    while (i < lines.length) {
      const ln = lines[i];
      if (!ln.trim()) {
        let j = i + 1;
        while (j < lines.length && !lines[j].trim()) j++;
        if (j < lines.length && (indentOf(lines[j]) > base || (BUL.test(lines[j]) && indentOf(lines[j]) === base))) { flush(); i = j; continue; }
        break;
      }
      const ind = indentOf(ln);
      if (ind < base) break;
      const b = BUL.exec(ln);
      if (b && ind <= base + 1) {
        flush(); li = el("li"); ul.append(li); sub = null; subLi = null;
        cur = { host: li, buf: [b[2]] }; i++; continue;
      }
      if (!li) break;
      if (b) {
        flush();
        if (!sub) { sub = el("ul"); li.append(sub); }
        subLi = el("li"); sub.append(subLi); subInd = ind;
        cur = { host: subLi, buf: [b[2]] }; i++; continue;
      }
      if (ind <= base) break;
      const host = subLi && ind > subInd ? subLi : li;
      if (FENCE.test(ln)) { flush(); i = fence(host, lines, i); continue; }
      if (!cur) open(host);
      cur.buf.push(ln.trim());
      i++;
    }
    flush();
    return i;
  }

  function blocks(parent, raw) {
    const lines = dedent(raw || []);
    let i = 0;
    while (i < lines.length) {
      const ln = lines[i];
      if (!ln.trim()) { i++; continue; }
      if (FENCE.test(ln)) { i = fence(parent, lines, i); continue; }
      if (BUL.test(ln)) { i = bullets(parent, lines, i); continue; }
      const buf = [];
      while (i < lines.length && lines[i].trim() && !FENCE.test(lines[i]) && !BUL.test(lines[i])) { buf.push(lines[i].trim()); i++; }
      const p = el("p");
      inline(p, buf.join(" "));
      parent.append(p);
    }
    return parent;
  }
  function hasCode(lines) { return (lines || []).some(l => FENCE.test(l)); }
  /** Plain bullets as one string each (continuation lines joined): "Not ready yet" and "Later" text. */
  function bulletTexts(lines) {
    const out = [];
    for (const ln of lines || []) {
      if (!ln.trim()) continue;
      const b = BUL.exec(ln);
      if (b) out.push(b[2]);
      else if (out.length) out[out.length - 1] += " " + ln.trim();
      else out.push(ln.trim());
    }
    return out;
  }

  /* ---------------------------------------------------------------- state */
  const ALL = "*all";
  const S = {
    token: "",
    model: null,
    sig: "",
    pid: store.get("localStorage", "ownerTasks.project") || ALL,
    sel: {},                                                  // project id -> item key
    vanished: {},                                             // project id -> the key of a selected item that changed on disk
    drafts: store.json("sessionStorage", "ownerTasks.drafts"),   // item key -> half-typed comment
    pending: store.json("sessionStorage", "ownerTasks.pending"), // item key -> an unsaved click
    orphans: store.json("sessionStorage", "ownerTasks.orphans"), // project id -> [{title, text}]: drafts whose item is gone
    msgs: {},                                                  // item key -> {text, err}
    reportMsgs: {},                                            // report key -> error text
    busy: new Set(),
    offline: false,
    offlineSince: "",
    loadError: "",
    loading: false,
  };
  const saveDrafts = () => store.set("sessionStorage", "ownerTasks.drafts", JSON.stringify(S.drafts));
  const savePending = () => store.set("sessionStorage", "ownerTasks.pending", JSON.stringify(S.pending));
  const saveOrphans = () => store.set("sessionStorage", "ownerTasks.orphans", JSON.stringify(S.orphans));
  const keyOf = (pid, id) => pid + "\u0001" + JSON.stringify([id.path, id.words, id.nth, id.of]);
  const pidOf = key => key.slice(0, key.indexOf("\u0001"));
  function wordsOf(key) { try { return String(JSON.parse(key.slice(key.indexOf("\u0001") + 1))[1]); } catch (e) { return ""; } }
  const zero = () => ({ waiting: 0, agent: 0, dropped: 0, ticked: 0, total: 0, later: 0 });

  let $ = {};
  let ta = null;
  const narrow = window.matchMedia("(max-width:860px)");

  /* ---------------------------------------------------------------- the API */
  async function refreshToken() {
    try {
      const r = await fetch("/", { cache: "no-store", credentials: "same-origin" });
      const m = /name="dashboard-token" content="([A-Za-z0-9_-]+)"/.exec(await r.text());
      if (m && m[1] !== "__DASHBOARD_TOKEN__") { S.token = m[1]; return true; }
    } catch (e) { /* not answering */ }
    return false;
  }
  async function api(path, body, retried) {
    const opts = { method: body ? "POST" : "GET", cache: "no-store", credentials: "same-origin", headers: { "X-Dashboard-Token": S.token } };
    if (body) { opts.headers["Content-Type"] = "application/json"; opts.body = JSON.stringify(body); }
    let res;
    try { res = await fetch(path, opts); } catch (e) {
      const err = new Error("the dashboard server is not answering");
      err.offline = true;
      throw err;
    }
    let data = null;
    try { data = await res.json(); } catch (e) { data = null; }
    // A restarted server has a new token: take it from the page and send the request once more.
    // The old token was refused before anything was written, so this cannot write twice.
    if (res.status === 403 && data && data.reload && !retried && await refreshToken()) return api(path, body, true);
    if (!res.ok || !data || data.ok === false) {
      const err = new Error((data && data.error) || "the server answered " + res.status);
      err.status = res.status;
      err.reload = !!(data && data.reload);
      throw err;
    }
    return data;
  }

  async function load(force) {
    if (S.loading) return;
    S.loading = true;
    try {
      const m = await api("/api/lists");
      const wasOff = S.offline;
      S.offline = false; S.offlineSince = ""; S.loadError = "";
      setModel(m, force || wasOff);
    } catch (e) {
      if (e.offline) { if (!S.offline) S.offlineSince = nowHHMM(); S.offline = true; }
      else S.loadError = e.message;
      renderNotices(); renderMeta();
      if (!S.model) render();
    } finally {
      S.loading = false;
    }
  }
  // An item's key holds its words, and a chat's reply beneath it is part of them: a reply changes the key.
  // The one item that only gained lines (same headings, level, parent and title, its old words followed
  // by more, no twin before or after) is the same item: the selection, draft and note move to it.
  // Its checkbox line is compared, not its title: a reply right beneath it joins the title's paragraph.
  // Anything less sure is never carried over; a draft left without its item is kept as an orphan,
  // shown until the owner copies or throws it away.
  function successor(op, oit, np) {
    if (!op || !oit || oit.id.of !== 1) return null;
    const parentTitle = (p, it) => (it.parent === null || it.parent === undefined ? null : (p.items[it.parent] || {}).title);
    const path = JSON.stringify(oit.id.path);
    const hits = (np.items || []).filter(it => it.id.of === 1 && JSON.stringify(it.id.path) === path && it.level === oit.level
      && typeof it.head === "string" && it.head === oit.head && it.id.words.startsWith(oit.id.words + " ") && parentTitle(np, it) === parentTitle(op, oit));
    return hits.length === 1 ? hits[0] : null;
  }
  function follow(oldProjects, newProjects) {
    let changed = false;
    for (const np of newProjects || []) {
      if (!np.ok) continue;
      const op = (oldProjects || []).find(q => q.id === np.id && q.ok) || null;
      const now = new Set((np.items || []).map(it => keyOf(np.id, it.id)));
      const moved = k => {
        if (now.has(k)) return k;
        const oit = op && (op.items || []).find(it => keyOf(op.id, it.id) === k);
        const s = successor(op, oit, np);
        return s ? keyOf(np.id, s.id) : null;
      };
      const k = S.sel[np.id];
      if (typeof k === "string" && !now.has(k)) { const nk = moved(k); if (nk) S.sel[np.id] = nk; }
      for (const dk of Object.keys(S.drafts)) {
        if (pidOf(dk) !== np.id || now.has(dk)) continue;
        const nk = moved(dk);
        if (nk && !S.drafts[nk]) S.drafts[nk] = S.drafts[dk];
        else {
          const oit = op && (op.items || []).find(it => keyOf(op.id, it.id) === dk);
          (S.orphans[np.id] = S.orphans[np.id] || []).push({ title: oit ? oit.title : wordsOf(dk).slice(0, 200), text: S.drafts[dk] });
        }
        if (nk && S.msgs[dk]) { S.msgs[nk] = S.msgs[dk]; delete S.msgs[dk]; }
        delete S.drafts[dk];
        if (ta && ta.dataset.key === dk) ta.dataset.key = nk || "";
        changed = true;
      }
    }
    if (changed) { saveDrafts(); saveOrphans(); }
  }
  function setModel(m, force) {
    const sig = JSON.stringify([m.projects, m.reports, m.no_list]);
    follow(S.model && S.model.projects, m.projects);
    S.model = m;
    if (force || sig !== S.sig) {
      // A list read afresh may no longer show what a "Ticked." or "Dropped." note said; errors stay.
      if (sig !== S.sig) for (const k in S.msgs) if (!S.msgs[k].err) delete S.msgs[k];
      S.sig = sig;
      render();
    }
    else { renderMeta(); renderNotices(); }
  }
  function replaceProject(p) {
    if (!S.model || !p) return;
    follow(S.model.projects, [p]);
    S.model.projects = S.model.projects.map(q => (q.id === p.id ? p : q));
    S.sig = "";
  }
  function totals() {
    const t = zero();
    for (const p of (S.model && S.model.projects) || []) for (const k in t) t[k] += (p.counts && p.counts[k]) || 0;
    return t;
  }
  function project(pid) { return ((S.model && S.model.projects) || []).find(p => p.id === pid) || null; }

  /* ---------------------------------------------------------------- one project's items, in page order */
  function walk(p) {
    const out = [];
    (p.sections || []).forEach((s, si) => s.groups.forEach(g => g.items.forEach(it => out.push({ it, s, si, g, key: keyOf(p.id, it.id) }))));
    return out;
  }
  function selectable(p) { return walk(p).filter(x => x.s.kind !== "later" && !x.g.skip); }
  function checks(p) { return selectable(p).filter(x => x.s.kind === "screens" && x.it.counted); }
  function sectionWaiting(p, kind) { return (p.sections || []).filter(s => s.kind === kind).reduce((n, s) => n + s.counts.waiting, 0); }
  function sqClass(it) { return it.state === "ticked" ? "sq d" : it.state === "dropped" ? "sq x" : it.state === "agent" ? "sq p" : "sq"; }
  function notOpen(it) { return it.state === "ticked" || it.state === "dropped"; }

  function selected(p) {
    const list = selectable(p);
    const k = S.sel[p.id];
    if (k === null) return null;  // the owner closed it (narrow widths)
    const hit = list.find(x => x.key === k);
    if (hit) { S.vanished[p.id] = false; return hit; }
    if (typeof k === "string") {
      // The selected item was reworded or removed behind the page: select nothing rather than let
      // x or d land on a different item.
      S.sel[p.id] = null;
      S.vanished[p.id] = k;
      return null;
    }
    const first = list.find(x => x.it.state === "open" && !x.it.readonly) || list[0] || null;
    S.sel[p.id] = first ? first.key : undefined;
    return first;
  }

  /* ---------------------------------------------------------------- render: everything */
  function render() {
    if (!$.main) return;
    const active = doc.activeElement;
    const focus = active === ta ? { ta: true, a: ta.selectionStart, b: ta.selectionEnd }
      : active && active.dataset && active.dataset.fk ? { fk: active.dataset.fk } : null;
    const scroll = { list: $.list.scrollTop, det: $.det.scrollTop, ov: $.ov.scrollTop, win: window.scrollY };

    renderStats(); renderMeta(); renderNotices(); renderRail();
    const p = S.pid === ALL ? null : project(S.pid);
    if (!p && S.model) S.pid = ALL;  // a remembered project that is no longer listed
    if (!p) renderOverview(); else renderProject(p);

    $.list.scrollTop = scroll.list; $.det.scrollTop = scroll.det; $.ov.scrollTop = scroll.ov;
    if (narrow.matches) window.scrollTo(0, scroll.win);
    if (focus && focus.ta && ta.isConnected) { ta.focus({ preventScroll: true }); try { ta.setSelectionRange(focus.a, focus.b); } catch (e) { /* fine */ } }
    else if (focus && focus.fk) {
      const back = [...doc.querySelectorAll("[data-fk]")].find(n => n.dataset.fk === focus.fk);
      if (back) back.focus({ preventScroll: true });
    }
  }

  function renderStats() {
    const t = totals();
    const stat = (cls, n, words) => { const s = el("span", "stat " + cls); s.append(el("b", "", n), el("span", "", words)); return s; };
    $.stats.replaceChildren(stat("you", t.waiting, "waiting on you"), stat("ag", t.agent, "with the agent"), stat("tk", t.ticked, "ticked, to archive"));
  }
  function renderMeta() {
    if (S.offline) { $.meta.textContent = "Not answering since " + S.offlineSince; return; }
    if (!S.model) { $.meta.textContent = S.loadError ? "Could not read the lists" : "Reading the lists…"; return; }
    const n = S.model.projects.length;
    $.meta.textContent = n + " " + plural(n, "file", "files") + " read at " + hhmm(S.model.read_at);
  }

  const ACTION_WORDS = { tick: "You ticked", untick: "You unticked", comment: "You commented on", drop: "You dropped",
    undrop: "You undid the drop of", uncomment: "You took back a comment on" };
  let noticeSig = "";
  function renderNotices() {
    // Rebuilt only when something in them changed, so a poll never pulls a button from under the pointer or focus.
    const sig = JSON.stringify([S.offline, S.offlineSince, S.loadError, Object.keys(S.pending), (S.model && S.model.reports) || [], S.reportMsgs]);
    if (sig === noticeSig && $.notices.childNodes.length) return;
    noticeSig = sig;
    const out = [];
    if (S.offline) {
      const n = notice("off", "The dashboard server is not answering.",
        "The lists show what was last read. Start it again with the Owner tasks shortcut; a click made meanwhile stays unsaved here until it is sent.");
      n.append(button("btn", "Try now", () => load(true)));
      out.push(n);
    } else if (S.loadError) {
      const n = notice("off", "The lists could not be read.", S.loadError + ".");
      n.append(button("btn", "Try again", () => load(true)));
      out.push(n);
    }
    const pend = Object.keys(S.pending);
    if (pend.length) {
      const n = notice("", pend.length + " " + plural(pend.length, "click is", "clicks are") + " not saved.",
        "Each keeps its item's old state in the file until it is sent.");
      n.append(button("btn", "Send again", () => { for (const k of Object.keys(S.pending)) retry(k); }),
        button("btn quiet", "Forget them", () => { S.pending = {}; savePending(); render(); }));
      out.push(n);
    }
    for (const r of (S.model && S.model.reports) || []) {
      const what = (ACTION_WORDS[r.action] || "You changed") + " “" + r.words + "”" + (r.text ? " with “" + r.text + "”" : "");
      const n = notice("lost", "A click of yours no longer shows in " + (r.project_name || "a list") + ".",
        what + (r.time ? " at " + hhmm(r.time) + " on " + r.time.slice(0, 10) : "") + ", and the file no longer has it.");
      if (S.reportMsgs[r.key]) n.querySelector(".msg").append(el("span", "nerr", " " + S.reportMsgs[r.key]));
      n.append(button("btn", "Put it back", () => report(r, "restore")), button("btn quiet", "Dismiss", () => report(r, "dismiss")));
      out.push(n);
    }
    $.notices.replaceChildren(...out);
  }
  function notice(kind, lead, rest) {
    const n = el("div", "notice" + (kind ? " " + kind : ""));
    n.setAttribute("role", kind === "off" ? "alert" : "status");
    const msg = el("p", "msg");
    msg.append(el("b", "", lead), doc.createTextNode(" " + rest));
    n.append(msg);
    return n;
  }
  function button(cls, text, onClick) { const b = el("button", cls, text); b.type = "button"; b.addEventListener("click", onClick); return b; }

  async function report(r, action) {
    try {
      const res = await api("/api/report", { key: r.key, action });
      delete S.reportMsgs[r.key];
      if (res.project) replaceProject(res.project);
      await load(true);
    } catch (e) {
      S.reportMsgs[r.key] = "Not done: " + e.message + ".";
      if (e.reload) await load(true); else renderNotices();
    }
  }

  /* ---------------------------------------------------------------- the rail */
  function mono(name) {
    const words = String(name).split(/[\s_.-]+/).filter(Boolean);
    const m = words.length > 1 ? words[0][0] + words[1][0] : String(name).slice(0, 2);
    return m.toUpperCase();
  }
  function railOrder() {
    const ps = (S.model && S.model.projects) || [];
    const busy = ps.filter(p => !p.ok || p.counts.waiting > 0 || p.counts.agent > 0);
    const quiet = ps.filter(p => !busy.includes(p));
    return { busy, quiet, ids: [ALL, ...busy.map(p => p.id), ...quiet.map(p => p.id)] };
  }
  function renderRail() {
    const { busy, quiet } = railOrder();
    const out = [];
    const allp = el("button", "proj allp" + (S.pid === ALL ? " on" : ""));
    allp.type = "button"; allp.dataset.fk = "proj:" + ALL;
    if (S.pid === ALL) allp.setAttribute("aria-current", "true");
    const am = el("span", "mono"); am.append(icon("all"));
    allp.append(am, el("span", "nm", "All projects"), el("span", "n", totals().waiting));
    allp.addEventListener("click", () => choose(ALL));
    out.push(allp);
    const one = (p, isQuiet) => {
      const b = el("button", "proj" + (isQuiet ? " quiet" : "") + (!p.ok ? " err" : "") + (S.pid === p.id ? " on" : ""));
      b.type = "button"; b.dataset.fk = "proj:" + p.id;
      if (S.pid === p.id) b.setAttribute("aria-current", "true");
      b.append(el("span", "mono", mono(p.name)), el("span", "nm", p.name));
      if (!p.ok) b.append(el("span", "n", "can't read"));
      else {
        if (p.counts.agent > 0) { const a = el("span", "ag"); a.title = "With the agent"; a.append(el("i"), doc.createTextNode(String(p.counts.agent))); b.append(a); }
        const n = isQuiet ? (p.counts.ticked ? p.counts.ticked + " ticked" : p.counts.later ? "later only" : "clear") : p.counts.waiting;
        b.append(el("span", "n", n));
        const cs = checks(p);
        if (!isQuiet && cs.length) {
          const bar = el("span", "pbar"), fill = el("i");
          fill.style.width = Math.round(100 * cs.filter(x => notOpen(x.it)).length / cs.length) + "%";
          bar.append(fill); b.append(bar);
        }
      }
      b.addEventListener("click", () => choose(p.id));
      return b;
    };
    if (busy.length) { out.push(el("div", "rail-h", "Waiting")); busy.forEach(p => out.push(one(p, false))); }
    if (quiet.length) { out.push(el("div", "rail-h", "Nothing waiting")); quiet.forEach(p => out.push(one(p, true))); }
    const none = (S.model && S.model.no_list) || [];
    if (none.length) out.push(el("div", "rail-h", "No list here: " + none.join(", ")));
    $.rail.replaceChildren(...out);
  }
  function choose(pid) {
    if (S.pid === pid) return;
    S.pid = pid;
    store.set("localStorage", "ownerTasks.project", pid);
    render();
    $.list.scrollTop = 0; $.ov.scrollTop = 0; $.det.scrollTop = 0;
  }

  /* ---------------------------------------------------------------- one project */
  const KIND_ICON = { jobs: "job", questions: "q", screens: "scr", other: "job" };
  function renderProject(p) {
    $.main.classList.remove("all");
    $.ov.hidden = true; $.ov.replaceChildren();
    $.list.hidden = false; $.det.hidden = false;
    $.list.setAttribute("aria-label", p.name);
    const out = [];
    const lh = el("div", "lh"), lht = el("div", "lh-t");
    lht.append(el("h2", "", p.name), el("span", "path", p.path));
    lh.append(lht);
    out.push(lh);
    if (!p.ok) {
      out.push(empty("Can't read this list.", "Can't read " + p.path + ": " + p.error + ".", "err"));
      $.list.replaceChildren(...out);
      renderDetail(p, null);
      return;
    }
    if (p.intro && p.intro.length) lh.append(intro("About this list", p.intro, "proj-intro"));
    const tabs = el("nav", "tabs");
    tabs.setAttribute("aria-label", "Sections");
    const sel = selected(p);
    let shown = 0;
    p.sections.forEach((s, si) => {
      const items = s.groups.flatMap(g => g.items);
      if (!items.length) return;
      const id = "sec-" + si;
      if (s.kind === "later") {
        out.push(later(p, s, id, items));
        tabs.append(tab(id, "Later", items.length, true));
        return;
      }
      shown++;
      const sec = el("section", "sec");
      sec.id = id;
      sec.setAttribute("aria-label", s.title);
      const head = el("div", "sec-h"), kic = el("span", "kic");
      kic.append(icon(KIND_ICON[s.kind] || "job"));
      head.append(kic, el("h3", "", s.title), el("span", "cnt", s.counts.waiting + " open"));
      sec.append(head);
      if (s.intro.length) sec.append(intro(s.kind === "screens" ? "How to check" : "About these", s.intro, "how-" + si));
      const label = s.kind === "screens" ? "Screens" : s.kind === "jobs" ? "Jobs" : s.kind === "questions" ? "Questions" : s.title;
      const cs = items.filter(it => it.counted);
      tabs.append(tab(id, label, s.kind === "screens" ? cs.filter(notOpen).length + "/" + cs.length : s.counts.waiting));
      if (s.kind === "screens") screens(p, s, sec, sel);
      else s.groups.forEach(g => group(p, s, g, sec, sel));
      out.push(sec);
    });
    if (!shown) out.splice(1, 0, empty("Nothing waits on you here.", "No jobs, questions or screens to check in this project’s owner-task.md."));
    if (tabs.childNodes.length) lh.append(tabs);
    const keys = el("div", "keys");
    const hint = (ks, words) => { const s = el("span"); ks.forEach(k => s.append(kbd(k))); s.append(doc.createTextNode(" " + words)); return s; };
    keys.append(hint(["j", "k"], "next, previous"), hint(["x"], "done"), hint(["c"], "comment"), hint(["d"], "drop"), hint(["[", "]"], "project"));
    out.push(keys);
    $.list.replaceChildren(...out);
    renderDetail(p, sel);
  }
  function empty(lead, rest, cls) { const d = el("div", "empty" + (cls ? " " + cls : "")); d.append(el("b", "", lead), el("span", "", rest)); return d; }
  function tab(id, label, count, isLater) {
    const a = el("a", "tab", label);
    a.href = "#" + id;
    a.append(el("span", "", count));
    a.addEventListener("click", e => {
      e.preventDefault();
      const t = doc.getElementById(id);
      if (!t) return;
      if (isLater) t.open = true;
      t.scrollIntoView({ block: "start" });
    });
    return a;
  }
  const opened = new Set();
  function intro(summary, lines, key) {
    const d = el("details", "how");
    d.open = opened.has(key);
    d.addEventListener("toggle", () => { if (d.open) opened.add(key); else opened.delete(key); });
    d.append(el("summary", "", summary));
    blocks(d, lines);
    return d;
  }
  function later(p, s, id, items) {
    const k = "ownerTasks.later." + p.id;
    const d = el("details", "later");
    d.id = id;
    d.open = store.get("localStorage", k) === "open";
    d.addEventListener("toggle", () => store.set("localStorage", k, d.open ? "open" : null));
    const sum = el("summary"), kic = el("span", "kic");
    kic.append(icon("later"));
    sum.append(kic, el("span", "", s.title), el("span", "cnt", items.length + " parked"));
    d.append(sum);
    if (s.intro.length) blocks(d.appendChild(el("div", "lp")), s.intro);
    const ul = el("ul");
    for (const g of s.groups) {
      for (const t of bulletTexts(g.intro)) { const li = el("li"); inline(li, t); ul.append(li); }
      for (const it of g.items) { const li = el("li"); inline(li, it.title); ul.append(li); }
    }
    d.append(ul);
    return d;
  }
  function groupHead(text, count) { const g = el("div", "grp"); g.append(el("span", "", text), el("span", "grp-n", count)); return g; }
  function notReady(g) {
    const ul = el("ul", "nr");
    for (const t of [...bulletTexts(g.intro), ...g.items.map(it => it.title)]) { const li = el("li"); inline(li, t); ul.append(li); }
    return ul;
  }
  function group(p, s, g, host, sel) {
    const name = [g.release, g.area].filter(Boolean).join(" · ");
    if (g.skip) { if (name) host.append(groupHead(name, "")); host.append(notReady(g)); return; }
    if (name) host.append(groupHead(name, g.items.filter(notOpen).length + " of " + g.items.length));
    if (g.intro.length) host.append(blocks(el("div", "body gintro"), g.intro));
    g.items.forEach(it => host.append(item(p, s, g, it, sel)));
  }
  function screens(p, s, sec, sel) {
    const rels = [];
    for (const g of s.groups) {
      const last = rels[rels.length - 1];
      if (last && last.release === g.release) last.groups.push(g);
      else rels.push({ release: g.release, groups: [g] });
    }
    for (const r of rels) {
      const box = el("div", "rel");
      const its = r.groups.filter(g => !g.skip).flatMap(g => g.items).filter(it => it.counted);
      if (its.length) {
        const run = el("div", "run"), rh = el("div", "run-h");
        const title = r.release === null ? "Screens" : /^\d/.test(r.release) ? "Release " + r.release : r.release;
        rh.append(el("span", "run-t", title), el("span", "run-n", its.filter(notOpen).length + " of " + its.length + " checked"));
        const strip = el("div", "strip");
        strip.setAttribute("aria-hidden", "true");
        const tally = { d: 0, p: 0, x: 0, o: 0 };
        for (const it of its) {
          const c = sqClass(it);
          const sq = el("span", c + (sel && sel.it.n === it.n ? " cur" : ""));
          strip.append(sq);
          tally[c === "sq" ? "o" : c.slice(3)]++;
        }
        const legend = el("div", "legend");
        for (const [k, cls, word] of [["d", "sq d", "done"], ["p", "sq p", "with the agent"], ["x", "sq x", "dropped"], ["o", "sq", "open"]]) {
          if (!tally[k]) continue;
          const sp = el("span"); sp.append(el("i", cls), doc.createTextNode(tally[k] + " " + word)); legend.append(sp);
        }
        run.append(rh, strip, legend);
        box.append(run);
      }
      for (const g of r.groups) {
        if (g.skip) { box.append(groupHead(g.area || g.release || "Not ready yet", "")); box.append(notReady(g)); continue; }
        if (g.area) box.append(groupHead(g.area, g.items.filter(notOpen).length + " of " + g.items.length));
        if (g.intro.length) box.append(blocks(el("div", "body gintro"), g.intro));
        g.items.forEach(it => box.append(item(p, s, g, it, sel)));
      }
      sec.append(box);
    }
  }

  function item(p, s, g, it, sel) {
    const key = keyOf(p.id, it.id);
    const isSel = !!sel && sel.key === key;
    const cls = ["item"];
    if (it.state === "ticked") cls.push("is-done");
    if (it.state === "dropped") cls.push("is-drop");
    if (it.state === "agent") cls.push("is-agent");
    if (it.readonly) cls.push("is-ro");
    if (S.pending[key]) cls.push("is-unsaved");
    if (S.busy.has(key)) cls.push("is-busy");
    if (it.level) cls.push("lv" + Math.min(it.level, 2));
    if (isSel) cls.push("sel");
    const box = el("div", cls.join(" "));
    box.id = "it-" + it.n;
    const row = el("div", "row");
    const tick = el("button", "tick");
    tick.type = "button";
    tick.dataset.fk = "tick:" + key;
    tick.setAttribute("aria-label", it.state === "ticked" ? "Untick" : "Tick as done");
    tick.setAttribute("aria-pressed", it.state === "ticked" ? "true" : "false");
    if (it.readonly || S.busy.has(key)) tick.disabled = true;
    const tb = el("span", "box"); tb.append(icon("check")); tick.append(tb);
    tick.addEventListener("click", () => { S.sel[p.id] = key; act(p.id, it.id, it.state === "ticked" ? "untick" : "tick"); });
    const main = el("button", "row-main");
    main.type = "button";
    main.dataset.fk = "row:" + key;
    main.setAttribute("aria-expanded", isSel ? "true" : "false");
    const txt = el("span", "txt"); inline(txt, it.title);
    const marks = el("span", "marks");
    if (hasCode(it.body) || hasCode(it.after)) marks.append(el("span", "m-code", "code"));
    if (it.readonly) marks.append(el("span", "m-code", "read-only"));
    if (it.state === "agent") { const m = el("span", "m-agent"); m.append(el("i"), doc.createTextNode("With the agent")); marks.append(m); }
    if (it.state === "dropped") marks.append(el("span", "m-drop", "dropped"));
    if (S.pending[key]) marks.append(el("span", "m-unsaved", "not saved"));
    main.append(txt, marks);
    main.addEventListener("click", () => {
      if (isSel && narrow.matches) S.sel[p.id] = null; else S.sel[p.id] = key;
      render();
    });
    row.append(tick, main);
    box.append(row, el("div", "inl"));
    return box;
  }

  /* ---------------------------------------------------------------- the detail sheet */
  const KIND = { jobs: "Job only you can do", questions: "Question for you" };
  const STATE = { open: ["Waiting on you", "st-you"], agent: ["With the agent", "st-agent"],
    ticked: ["Ticked · archived on the next pass", "st-done"], dropped: ["Dropped · the agent removes it", "st-drop"] };
  // Comments typed for an item that was then changed or removed in the file: shown as text to copy or
  // throw away, never sent anywhere by the page.
  function orphans(p, dt) {
    const list = S.orphans[p.id] || [];
    list.forEach((o, i) => {
      const box = el("div", "code orph");
      const head = el("div", "code-h");
      head.append(el("span", "", "Not saved: your comment on “" + o.title + "”. That item was changed or removed in the file."));
      const btns = el("span", "orph-b");
      const copy = el("button", "copy");
      copy.type = "button";
      const label = el("span", "", "Copy");
      copy.append(icon("copy"), label);
      copy.setAttribute("aria-label", "Copy this unsaved comment");
      const pre = el("pre", "", o.text);
      copy.addEventListener("click", () => copyText(o.text, pre, copy, label));
      const away = button("copy", "Throw away", () => {
        list.splice(i, 1);
        if (!list.length) delete S.orphans[p.id];
        saveOrphans(); render();
      });
      away.setAttribute("aria-label", "Throw away this unsaved comment");
      btns.append(copy, away);
      head.append(btns);
      box.append(head, pre);
      dt.append(box);
    });
  }
  function renderDetail(p, sel) {
    const dt = el("div", "dt");
    orphans(p, dt);
    if (!sel) {
      dt.classList.add("is-empty");
      const gone = p.ok && S.vanished[p.id];
      dt.append(el("p", "", !p.ok ? "This list can't be read, so nothing here can be changed." :
        gone ? "The item you had selected was changed or removed in the file. Select it again." :
        selectable(p).length ? "Select an item to see it here." : "Nothing waits on you in this project."));
      const why = gone && S.msgs[gone];
      if (why && why.err) dt.append(el("p", "foot err", why.text));
      if (!narrow.matches) $.det.replaceChildren(dt);
      else {
        $.det.replaceChildren();
        // One column has no detail pane: say it under the heading instead.
        if (gone || S.orphans[p.id]) { dt.classList.add("gone"); $.list.insertBefore(dt, $.list.children[1] || null); }
      }
      return;
    }
    const { it, s, g, key } = sel;
    const head = el("div", "dt-k");
    const kind = s.kind === "screens" ? ["Screen to check", g.release, g.area].filter(Boolean).join(" · ") : KIND[s.kind] || s.title;
    const [stText, stCls] = STATE[it.state] || STATE.open;
    head.append(el("span", "kind", kind), el("span", "state " + stCls, stText));
    const title = el("p", "dt-t"); inline(title, it.title);
    dt.append(head, title);
    if (it.readonly) dt.append(el("p", "ro", "Shown only: " + it.readonly + ". Change it in the file."));

    // The body, the owner's notes and the agent's replies, in file order.
    const notes = it.notes || [];
    const firstNote = notes.length ? notes[0].line : it.body.length;
    const before = it.body.slice(0, firstNote);
    if (before.some(l => l.trim())) dt.append(blocks(el("div", "body"), before));
    const canTakeBack = it.state === "agent" && notes.length && !notes[notes.length - 1].drop && !it.readonly;
    notes.forEach((n, i) => {
      const card = el("div", "note" + (n.drop ? " is-dropnote" : ""));
      const nh = el("div", "note-h");
      nh.append(el("b", "", n.drop ? "Dropped, for the agent" : "Your comment, for the agent"), el("span", "when", n.date));
      card.append(nh, el("span", "note-t", n.text));
      if (canTakeBack && i === notes.length - 1) {
        const tb = button("undo", "Take back", () => act(p.id, it.id, "uncomment"));
        tb.dataset.fk = "act:uncomment";
        tb.disabled = S.busy.has(key);
        tb.setAttribute("aria-label", "Take back this comment");
        card.append(tb);
      }
      dt.append(card);
      const reply = it.body.slice(n.line + 1, i + 1 < notes.length ? notes[i + 1].line : it.body.length);
      if (reply.some(l => l.trim())) {
        const r = el("div", "body reply");
        r.append(el("b", "", "The agent’s reply"));
        dt.append(blocks(r, reply));
      }
    });
    if ((it.after || []).some(l => l.trim())) dt.append(blocks(el("div", "body"), it.after));

    if (!it.readonly) {
      const cm = el("div", "cm");
      const lbl = el("label", "lbl", "Comment for the agent");
      lbl.htmlFor = "cmt";
      ta.value = S.drafts[key] || "";
      ta.dataset.key = key;
      cm.append(lbl, ta);
      const acts = el("div", "acts");
      const busy = S.busy.has(key);
      const done = button("btn pri", it.state === "ticked" ? "Untick" : "Done", () => act(p.id, it.id, it.state === "ticked" ? "untick" : "tick"));
      done.append(kbd("x")); done.dataset.fk = "act:tick";
      const save = button("btn", "Save comment", () => saveComment());
      save.append(kbd("c")); save.dataset.fk = "act:comment";
      const dropped = it.state === "dropped";
      const drop = button("btn quiet", dropped ? "Undo drop" : "Drop", () => act(p.id, it.id, dropped ? "undrop" : "drop"));
      drop.append(kbd("d")); drop.dataset.fk = "act:drop";
      if (it.state === "ticked") { drop.disabled = true; drop.title = "A ticked item is not dropped"; }
      for (const b of [done, save, drop]) if (busy) b.disabled = true;
      acts.append(done, save, drop);
      dt.append(cm, acts);
    }
    dt.append(foot(p, key, it));
    if (narrow.matches) {
      $.det.replaceChildren();
      const inl = doc.querySelector("#it-" + it.n + " .inl");
      if (inl) inl.replaceChildren(dt);
    } else {
      $.det.replaceChildren(dt);
    }
  }
  function foot(p, key, it) {
    const f = el("div", "foot");
    const pend = S.pending[key];
    const msg = S.msgs[key];
    if (pend) {
      f.classList.add("err");
      // Offline, the answer may have been lost after the write: say only what the page knows.
      f.append(el("p", "", "Not saved, as far as the page knows: " + pend.error
        + ". Try again: a comment or drop that did reach the file is not added twice."));
      const again = button("btn", "Try again", () => retry(key));
      again.disabled = S.busy.has(key);
      f.append(again, button("btn quiet", "Forget it", () => { delete S.pending[key]; savePending(); render(); }));
    } else if (msg) {
      if (msg.err) f.classList.add("err");
      f.append(el("p", "", msg.text));
    } else {
      f.append(el("p", "", it.readonly ? "Read from " + p.path + "." : "Written to " + p.path + " at once."));
    }
    f.setAttribute("role", "status");
    return f;
  }

  /* ---------------------------------------------------------------- clicks */
  const DONE = { tick: "Ticked. Archived on the agent’s next pass.", untick: "Unticked.", comment: "Comment saved for the agent.",
    drop: "Dropped. Undo drop puts it back.", undrop: "Drop undone.", uncomment: "Comment taken back." };
  async function act(pid, id, action, text) {
    const key = keyOf(pid, id);
    if (S.busy.has(key)) return;
    const p = project(pid);
    let reread = false;
    S.busy.add(key);
    S.msgs[key] = { text: "Saving…" };
    render();
    try {
      const r = await api("/api/act", { project: pid, item: id, action, text: text === undefined ? null : text });
      delete S.pending[key]; savePending();
      if (action === "comment") { delete S.drafts[key]; saveDrafts(); if (ta.dataset.key === key) ta.value = ""; }
      S.offline = false;
      replaceProject(r.project);
      S.msgs[key] = r.warning ? { text: (DONE[action] || "Saved.") + " But: " + r.warning + ".", err: true }
        : { text: DONE[action] || "Saved." };
    } catch (e) {
      if (e.offline || e.status === 503 || (e.status === 403 && e.reload)) {
        if (e.offline && !S.offline) { S.offline = true; S.offlineSince = nowHHMM(); }
        S.pending[key] = { pid, id, action, text: text === undefined ? null : text, error: e.message };
        savePending();
        delete S.msgs[key];
      } else {
        delete S.pending[key]; savePending();
        const path = p ? p.path : "the list";
        S.msgs[key] = { text: e.status === 500 ? "Not confirmed: " + e.message + "."
          : "Could not write to " + path + ": " + e.message + ". Nothing changed.", err: true };
        reread = e.reload;
      }
    } finally {
      S.busy.delete(key);
    }
    render();
    if (reread) load(true);
  }
  function retry(key) {
    const c = S.pending[key];
    if (c) act(c.pid, c.id, c.action, c.text);
  }
  function current() {
    const p = S.pid === ALL ? null : project(S.pid);
    return p && p.ok ? { p, sel: selected(p) } : null;
  }
  function saveComment() {
    const c = current();
    if (!c || !c.sel || c.sel.it.readonly) return;
    const text = ta.value;
    if (!text.trim()) {
      S.msgs[c.sel.key] = { text: "Write a comment first.", err: true };
      render(); ta.focus();
      return;
    }
    act(c.p.id, c.sel.it.id, "comment", text);
  }

  /* ---------------------------------------------------------------- All projects */
  function renderOverview() {
    $.main.classList.add("all");
    $.list.hidden = true; $.list.replaceChildren();
    $.det.hidden = true; $.det.replaceChildren();
    $.ov.hidden = false;
    const ps = (S.model && S.model.projects) || [];
    const t = totals();
    const out = [];
    const h = el("div", "ov-h");
    const waitingIn = ps.filter(p => p.ok && p.counts.waiting > 0).length;
    let sum = t.waiting ? t.waiting + " " + plural(t.waiting, "thing waits", "things wait") + " on you in " + waitingIn + " " + plural(waitingIn, "project", "projects") + "."
      : "Nothing waits on you.";
    if (t.agent) sum += " " + t.agent + " " + plural(t.agent, "waits", "wait") + " on the agent: say “check my owner tasks” in that project’s chat.";
    if (t.ticked) sum += " " + t.ticked + " ticked " + plural(t.ticked, "item is", "items are") + " archived on the agent’s next pass.";
    h.append(el("h2", "", "All projects"), el("p", "", S.model ? sum : "Reading the lists…"));
    out.push(h);
    if (S.model && !t.waiting) {
      const calm = el("div", "calm");
      calm.append(el("b", "", "Nothing waits on you."), el("span", "", "Every project is clear. Ticked items are archived on the agent’s next pass."));
      out.push(calm);
    }
    if (ps.length) {
      const wide = el("div", "ov-wide"), tw = el("div", "tw"), table = el("table", "mx");
      const thead = el("thead"), hr = el("tr");
      for (const [cls, text, r] of [["c-proj", "Project"], ["c-you", "On you", 1], ["c-jobs", "Jobs", 1], ["c-qs", "Questions", 1],
        ["c-scr", "Screens to check"], ["c-agent", "With agent", 1], ["c-tick", "Ticked", 1], ["c-later", "Later", 1]]) {
        const th = el("th", cls + (r ? " r" : ""), text); th.scope = "col"; hr.append(th);
      }
      thead.append(hr);
      const tbody = el("tbody");
      const nar = el("div", "ov-nar");
      for (const p of ps) {
        const idle = !p.ok ? false : p.counts.waiting === 0 && p.counts.agent === 0;
        const tr = el("tr", idle ? "idle" : "");
        const th = el("th"); th.scope = "row";
        const pn = button("pn", "", () => choose(p.id));
        pn.dataset.fk = "ov:" + p.id;
        pn.append(el("span", "mono", mono(p.name)), el("span", "", p.name));
        th.append(pn); tr.append(th);
        const card = button("pc" + (idle ? " idle" : ""), "", () => choose(p.id));
        card.dataset.fk = "pc:" + p.id;
        const pct = el("span", "pc-t");
        pct.append(el("span", "mono", mono(p.name)), el("span", "pc-nm", p.name));
        card.append(pct);
        if (!p.ok) {
          const td = el("td", "z", "Can't read " + p.path + ": " + p.error + "."); td.colSpan = 7; tr.append(td);
          pct.append(el("span", "num z", "–"));
          card.append(el("span", "pc-s", "Can't read " + p.path + ": " + p.error + "."));
        } else {
          const c = p.counts, jobs = sectionWaiting(p, "jobs"), qs = sectionWaiting(p, "questions");
          const cs = checks(p);
          const num = (n, cls) => { const td = el("td", "r"); td.append(el("span", "num" + (cls ? " " + cls : "") + (n ? "" : " z"), n || "–")); return td; };
          const scr = el("td");
          if (cs.length) scr.append(mini(cs)); else scr.append(el("span", "z", "–"));
          tr.append(num(c.waiting, "you"), num(jobs), num(qs), scr, num(c.agent, "agn"), num(c.ticked), num(c.later));
          pct.append(el("span", "num you" + (c.waiting ? "" : " z"), c.waiting || "–"));
          const openChecks = cs.filter(x => x.it.state === "open").length;
          const parts = [];
          if (jobs) parts.push(jobs + " " + plural(jobs, "job", "jobs"));
          if (qs) parts.push(qs + " " + plural(qs, "question", "questions"));
          if (openChecks) parts.push(openChecks + " " + plural(openChecks, "check", "checks"));
          if (c.agent) parts.push(c.agent + " with the agent");
          card.append(el("span", "pc-s", parts.length ? parts.join(" · ") : c.ticked ? c.ticked + " ticked, to archive" : c.later ? "Later only" : "Nothing waiting"));
          if (cs.length) card.append(mini(cs));
        }
        tbody.append(tr);
        nar.append(card);
      }
      table.append(thead, tbody);
      tw.append(table); wide.append(tw);
      out.push(wide, nar);
    }
    $.ov.replaceChildren(...out);
  }
  function mini(cs) {
    const m = el("span", "mini");
    const done = cs.filter(x => notOpen(x.it)).length;
    if (cs.length > 32) {
      const bar = el("span", "pbar"), fill = el("i");
      fill.style.width = Math.round(100 * done / cs.length) + "%";
      bar.append(fill); m.append(bar);
    } else {
      const strip = el("span", "strip sm");
      strip.setAttribute("aria-hidden", "true");
      for (const x of cs) strip.append(el("span", sqClass(x.it)));
      m.append(strip);
    }
    m.append(el("span", "mini-n", done + "/" + cs.length));
    return m;
  }

  /* ---------------------------------------------------------------- keys */
  function move(step) {
    const c = current();
    if (!c) return;
    const list = selectable(c.p);
    if (!list.length) return;
    const at = c.sel ? list.findIndex(x => x.key === c.sel.key) : -1;
    const next = list[Math.max(0, Math.min(list.length - 1, at < 0 ? 0 : at + step))];
    S.sel[c.p.id] = next.key;
    render();
    const row = doc.getElementById("it-" + next.it.n);
    if (row) {
      const b = row.querySelector(".row-main");
      if (b) b.focus({ preventScroll: true });
      row.scrollIntoView({ block: "nearest" });
    }
  }
  function onKey(e) {
    if (e.target === ta) {
      if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) { e.preventDefault(); saveComment(); }
      else if (e.key === "Escape") {
        e.preventDefault();
        const c = current();
        const row = c && c.sel && doc.getElementById("it-" + c.sel.it.n);
        if (row) row.querySelector(".row-main").focus();
      }
      return;
    }
    if (e.ctrlKey || e.metaKey || e.altKey || e.defaultPrevented) return;
    const t = e.target;
    if (t && t.closest && t.closest("input, textarea, select, [contenteditable]")) return;
    const c = current();
    if ((e.key === "x" || e.key === "c" || e.key === "d") && c) {
      // The highlight and the focus ring must name the same item when a key acts. Focus on another
      // item's row: the key only moves the highlight there; pressing it again acts.
      const f = t && t.closest && t.closest("[data-fk]");
      const m = f && /^(?:row|tick):([\s\S]*)$/.exec(f.dataset.fk);
      if (m && (!c.sel || c.sel.key !== m[1])) {
        e.preventDefault();
        if (selectable(c.p).some(x => x.key === m[1])) { S.sel[c.p.id] = m[1]; render(); }
        return;
      }
    }
    switch (e.key) {
      case "j": e.preventDefault(); move(1); break;
      case "k": e.preventDefault(); move(-1); break;
      case "x":
        if (c && c.sel && !c.sel.it.readonly) { e.preventDefault(); act(c.p.id, c.sel.it.id, c.sel.it.state === "ticked" ? "untick" : "tick"); }
        break;
      case "c":
        if (c && c.sel && !c.sel.it.readonly && ta.isConnected) { e.preventDefault(); ta.focus(); }
        break;
      case "d":
        if (c && c.sel && !c.sel.it.readonly && c.sel.it.state !== "ticked") {
          e.preventDefault(); act(c.p.id, c.sel.it.id, c.sel.it.state === "dropped" ? "undrop" : "drop");
        }
        break;
      case "[": case "]": {
        if (!S.model) break;
        e.preventDefault();
        const ids = railOrder().ids;
        const i = Math.max(0, ids.indexOf(S.pid));
        choose(ids[(i + (e.key === "]" ? 1 : -1) + ids.length) % ids.length]);
        const on = $.rail.querySelector(".proj.on");
        if (on) on.scrollIntoView({ block: "nearest", inline: "nearest" });
        break;
      }
      default: break;
    }
  }

  /* ---------------------------------------------------------------- start */
  function themeButton() {
    const other = effectiveTheme() === "dark" ? "light" : "dark";
    $.theme.textContent = other === "dark" ? "Dark" : "Light";
    $.theme.setAttribute("aria-label", "Switch to the " + other + " theme");
  }
  function start() {
    $ = { main: doc.getElementById("main"), rail: doc.getElementById("rail"), list: doc.getElementById("list"), ov: doc.getElementById("ov"),
      det: doc.getElementById("det"), stats: doc.getElementById("stats"), meta: doc.getElementById("meta"), notices: doc.getElementById("notices"),
      theme: doc.getElementById("theme"), reload: doc.getElementById("reload") };
    doc.getElementById("brand").prepend(icon("brand"));
    const meta = doc.querySelector('meta[name="dashboard-token"]');
    S.token = meta ? meta.content : "";
    ta = el("textarea", "ta");
    ta.id = "cmt";
    ta.rows = 3;
    ta.maxLength = 2000;
    ta.placeholder = "An answer, or what was wrong on the screen";
    ta.addEventListener("input", () => {
      const k = ta.dataset.key;
      if (!k) return;
      if (ta.value) S.drafts[k] = ta.value; else delete S.drafts[k];
      saveDrafts();
    });
    themeButton();
    $.theme.addEventListener("click", () => {
      const next = effectiveTheme() === "dark" ? "light" : "dark";
      store.set("localStorage", THEME, next === (sysDark.matches ? "dark" : "light") ? null : next);
      applyTheme(); themeButton();
    });
    sysDark.addEventListener("change", themeButton);
    $.reload.addEventListener("click", () => load(true));
    doc.addEventListener("keydown", onKey);
    narrow.addEventListener("change", render);
    window.addEventListener("focus", () => load());
    doc.addEventListener("visibilitychange", () => { if (doc.visibilityState === "visible") load(); });
    setInterval(() => { if (doc.visibilityState === "visible") load(); }, 10000);
    render();
    load(true);
  }
  if (doc.readyState === "loading") doc.addEventListener("DOMContentLoaded", start);
  else start();
})();
