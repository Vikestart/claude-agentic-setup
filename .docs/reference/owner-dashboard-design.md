# Owner tasks dashboard: approved design ("1 · Sheet, roomier")

The owner picked style 1 · Sheet on 2026-12-12 and asked for more air and a slim scrollbar. That version is the **Final: Sheet, roomier** row on the design canvas. This file and `owner-dashboard-sheet.css` together are the whole spec. A builder should not need the canvas.

- **Look:** tone instead of lines: one warm grey ground, no borders; the chosen project, item and detail lift off it as white sheets. Teal is the one accent; orange only for what waits on the agent.
- **Stack:** vanilla HTML/CSS/JS, no framework, CDN, web font or build step. Strict CSP: no inline `<script>`, no `style="…"` attributes, no `innerHTML`; list text goes in with `textContent` only (§6).
- **Fonts:** system only (Segoe UI Variable Text / Display, Cascadia Mono, falling back to `system-ui` / `ui-monospace`).

## 1. Page structure

```
<html lang="en" data-theme?>            (data-theme only once the owner presses the theme button)
<body>
 <div class="shell">
  <header class="top">
   <span class="brand">{mark svg}<span>Owner tasks</span></span>
   <div class="stats">
    <span class="stat you"><b>47</b><span>waiting on you</span></span>
    <span class="stat ag"><b>6</b><span>with the agent</span></span>
    <span class="stat tk"><b>9</b><span>ticked, to archive</span></span>
   </div>
   <span class="sp"></span>
   <span class="meta">10 files read at 14:02</span>
   <button class="btn ghost">Reload</button>
   <button class="btn ghost" aria-label="Switch to the dark theme">Dark</button>
  </header>
  <div class="main">                     (.main.all when All projects is open)
   <nav class="rail" aria-label="Projects">…</nav>
   <section class="list" aria-label="{project}">…</section>   or  <section class="ov" aria-label="All projects">…</section>
   <aside class="det" aria-label="Selected item"><div class="dt">…</div></aside>   (not in All projects)
  </div>
 </div>
```

### Project rail (`.rail`)

```
<button class="proj allp [on]"><span class="mono">{grid svg}</span><span class="nm">All projects</span><span class="n">47</span></button>
<div class="rail-h">Waiting</div>
<button class="proj [on]" aria-current="true when on">
  <span class="mono">LC</span><span class="nm">Lantern CMS</span>
  <span class="ag" title="With the agent"><i></i>3</span>      (only when agent > 0)
  <span class="n">21</span>
  <span class="pbar"><i></i></span>                            (only when the project has screen checks)
</button>
<div class="rail-h">Nothing waiting</div>
<button class="proj quiet"><span class="mono">MO</span><span class="nm">Mossgarden</span><span class="n">3 ticked</span></button>
```

- `.mono`: initials of the first two words (or the first two letters), in capitals.
- Projects keep the page's project-list order. A quiet project's `.n`: `N ticked`, else `later only`, else `clear`.
- `.pbar i` width = checks not open ÷ all checks, set with `el.style.width` (CSSOM is allowed by the CSP; a `style` attribute is not).
- Unreadable file: `.proj.err` under Waiting, `.n` reads `can't read`.

### Item list (`.list`)

```
<div class="lh">
 <div class="lh-t"><h2>Lantern CMS</h2><span class="path">lantern/.docs/owner-task.md</span></div>
 <nav class="tabs" aria-label="Sections">
  <a class="tab" href="#sec-jobs">Jobs<span>3</span></a> <a class="tab" href="#sec-qs">Questions<span>1</span></a>
  <a class="tab" href="#sec-scr">Screens<span>4/22</span></a> <a class="tab" href="#sec-later">Later<span>3</span></a>
 </nav>
</div>
<section class="sec" id="sec-jobs">
 <div class="sec-h"><span class="kic">{person svg}</span><h3>Jobs only you can do</h3><span class="cnt">3 open</span></div>
 {items}
</section>
<section class="sec" id="sec-qs"> … <h3>Questions for you</h3> {speech svg} … </section>
<section class="sec" id="sec-scr">
 <div class="sec-h"><span class="kic">{screen svg}</span><h3>Screens to check</h3><span class="cnt">17 open</span></div>
 <details class="how"><summary>How to check</summary><p>…</p><p>…</p></details>
 <div class="rel">                                   (one per release heading)
  <div class="run">
   <div class="run-h"><span class="run-t">Release 2.4.0</span><span class="run-n">4 of 22 checked</span></div>
   <div class="strip" aria-hidden="true"><span class="sq d"></span><span class="sq p"></span><span class="sq x"></span><span class="sq"></span>…</div>
   <div class="legend"><span><i class="sq d"></i>3 done</span><span><i class="sq p"></i>1 problem</span><span><i class="sq x"></i>1 dropped</span><span><i class="sq"></i>17 open</span></div>
  </div>
  <div class="grp"><span>Signed out</span><span class="grp-n">3 of 8</span></div>
  {items}
  <div class="grp"><span>Not ready yet (do not check)</span><span class="grp-n"></span></div>
  <ul class="nr"><li>…</li></ul>
 </div>
</section>
<details class="later" id="sec-later">
 <summary><span class="kic">{clock svg}</span><span>Before going commercial</span><span class="cnt">3 parked</span></summary>
 <ul><li>…</li></ul>
</details>
<div class="keys"><span><kbd>j</kbd><kbd>k</kbd> next, previous</span><span><kbd>x</kbd> done</span><span><kbd>c</kbd> comment</span><span><kbd>d</kbd> drop</span><span><kbd>[</kbd><kbd>]</kbd> project</span></div>
```

- A section with no items (or only "None now.") is left out, with its tab.
- Tab counts: Jobs and Questions = waiting on you; Screens = `checked/total`; Later = items. Section `.cnt` = `N open` (waiting on you); `.grp-n` = `done-or-dropped of total` for the area.
- Each `### x.y.z` release heading gets its own `.rel`, in file order, 36 px apart; with none, one `.rel` whose `.run-t` reads `Screens`.
- Before going commercial starts closed; open or closed is remembered per project (`localStorage`).

### One item (`.item`)

```
<div class="item [is-done] [is-drop] [is-agent] [sel]" id="it-{n}">
 <div class="row">
  <button class="tick" aria-label="Tick as done | Untick" aria-pressed="false|true"><span class="box">{check svg}</span></button>
  <button class="row-main" aria-expanded="true|false">
   <span class="txt">{title, rich text}</span>
   <span class="marks">
    <span class="m-code">code</span>                         (body has a code block)
    <span class="m-agent"><i></i>With the agent</span>      (has a comment, not dropped)
    <span class="m-drop">dropped</span>                     (dropped)
   </span>
  </button>
 </div>
 <div class="inl"></div>                                     (narrow widths: the detail goes here)
</div>
```

The title shows at most two lines (`.txt` clamps). A selected item shows all of its title at narrow widths.

### Detail (`.dt`, inside `.det` or `.inl`)

```
<div class="dt">
 <div class="dt-k"><span class="kind">Job only you can do</span><span class="state st-you">Waiting on you</span></div>
 <p class="dt-t">{title}</p>
 <div class="body">{blocks}</div>
 <div class="note"><b>Your comment, for the agent</b><span>…</span></div>      (one per comment or drop, oldest first)
 <div class="cm"><label class="lbl" for="cmt">Comment for the agent</label>
  <textarea id="cmt" class="ta" placeholder="An answer, or what was wrong on the screen"></textarea></div>
 <div class="acts">
  <button class="btn pri">Done<kbd>x</kbd></button>
  <button class="btn">Save comment<kbd>c</kbd></button>
  <button class="btn quiet">Drop<kbd>d</kbd></button>
 </div>
 <p class="foot">Written to lantern/.docs/owner-task.md at once.</p>
</div>
```

- Render one detail element; move it into the selected item's `.inl` while `matchMedia('(max-width:860px)')` matches, back into `.det` otherwise, keeping the draft.
- `.kind`: `Job only you can do`, `Question for you`, or `Screen to check · 2.4.0 · Signed out`. `.note b`: `Your comment, for the agent` or `Dropped, for the agent`.

### All projects (`.ov`)

```
<div class="ov-h"><h2>All projects</h2><p>47 things wait on you in 6 projects. 6 wait on the agent: say “check my owner tasks” in that project’s chat. 9 ticked items are archived on the agent’s next pass.</p></div>
<div class="ov-wide"><div class="tw"><table class="mx">
 <thead><tr><th scope="col" class="c-proj">Project</th><th class="r c-you">On you</th><th class="r c-jobs">Jobs</th><th class="r c-qs">Questions</th>
  <th class="c-scr">Screens to check</th><th class="r c-agent">With agent</th><th class="r c-tick">Ticked</th><th class="r c-later">Later</th></tr></thead>
 <tbody><tr class="[idle]"><th scope="row"><button class="pn"><span class="mono">LC</span><span>Lantern CMS</span></button></th>
  <td class="r"><span class="num you">21</span></td> <td class="r"><span class="num">3</span></td> …
  <td><div class="mini"><span class="strip sm" aria-hidden="true">{sq…}</span><span class="mini-n">4/22</span></div></td> …</tr></tbody>
</table></div></div>
<div class="ov-nar">                                   (narrow widths only)
 <button class="pc [idle]"><span class="pc-t"><span class="mono">LC</span><span class="pc-nm">Lantern CMS</span><span class="num you">21</span></span>
  <span class="pc-s">3 jobs · 1 question · 17 checks · 3 with the agent</span><span class="mini">…</span></button>
</div>
```

- Zero shows `–` with class `z` added; no screen checks shows `<span class="z">–</span>`.
- `.mini`: one square per check; above 32 checks a 120 px `.pbar` instead, same `N/M`.
- `.pc-s` lists non-zero parts only; else `N ticked, to archive`, `Later only` or `Nothing waiting`. A row or card opens its project.

## 2. Counts and squares

An item's state is `open`, `done` (ticked `[x]`) or `dropped`. An item is **with the agent** when it has at least one comment or drop note.

| Figure | Rule |
|---|---|
| waiting on you | open and no note. Summed over jobs, questions and screen checks. |
| with the agent | has a note, whatever its state |
| ticked, to archive | state done |
| Jobs / Questions (table, tabs) | items in that section waiting on you |
| checks (Screens) | screen checks waiting on you |
| `N of M checked` | M = all checks in the release; N = those not open (done or dropped) |
| projects in the summary | projects where waiting on you > 0 |
| idle project ("Nothing waiting") | waiting on you = 0 and with the agent = 0 |

Square classes, one per check in file order: `sq d` done, `sq x` dropped, `sq p` open with a note ("problem"), plain `sq` open. Add `cur` to the selected item's square. The legend counts match the square classes. Plain bullets under "Not ready yet" and Before-going-commercial items are never counted or drawn.

## 3. States

| State | Look |
|---|---|
| Open | empty round tick (`--mu` ring) |
| Ticked | `.is-done`: filled teal tick with a check, title in `--mu`. Detail state `Ticked · archived on the next pass` (`.st-done`). Done button reads `Untick`. |
| Dropped | `.is-drop`: title struck through in `--mu`, `dropped` mark. State `Dropped · the agent removes it` (`.st-drop`). The Drop button reads `Undo drop`. |
| With the agent | `.is-agent` (open with a note): orange tick ring, `With the agent` mark, the notes shown as orange-tint `.note` cards in the detail. State `With the agent` (`.st-agent`). |
| Selected | `.sel`: the row becomes a white sheet with a shadow. At narrow widths the whole item, row and detail, is one sheet. Its square gets `cur`. |
| Hover | rows and projects get `--hov`. Buttons darken one step. |
| Focus | 2 px `--focus` outline, offset 2 px (0 on the textarea) |
| Empty project | no sections. `<div class="empty"><b>Nothing waits on you here.</b><span>No jobs, questions or screens to check in this project’s owner-task.md.</span></div>`. The detail is `.dt.is-empty` with `Nothing waits on you in this project.` |
| Nothing waiting anywhere | the summary reads `Nothing waits on you.`. All projects shows `<div class="calm"><b>Nothing waits on you.</b><span>Every project is clear. Ticked items are archived on the agent’s next pass.</span></div>` above the table. |
| Copy pressed | `.copy.is-copied`, label `Copied` for 1.5 s, then `Copy` again |
| Write failed | `.foot.err`: `Could not write to {path}: {reason}. Nothing changed.` The item keeps its old state. |
| File unreadable | rail `.proj.err`. The list shows `.empty` with `Can't read {path}: {reason}.` |

After a tick, comment or drop, the counts update at once and the item stays where it is. Selection moves only when the owner moves it.

## 4. Keyboard

The keys work anywhere except while typing in the textarea.

| Key | Action |
|---|---|
| `j` / `k` | next / previous item, in visual order across sections (Not-ready bullets skipped); `scrollIntoView({block:'nearest'})` |
| `x` | tick or untick the selected item |
| `c` | focus the comment box |
| `d` | drop the selected item; on a dropped item, undo the drop |
| `[` / `]` | previous / next project in the rail, All projects first |
| In the textarea | `Ctrl+Enter` saves the comment; `Escape` leaves the box and returns focus to the item's row |

## 5. Copy

Each code block has its own Copy button. It copies exactly that block's text as it stands in the file between the fences: no fence lines, no language word, and the trailing newline removed. Indentation inside the block is kept. Use `navigator.clipboard.writeText` (`*.localhost` is a secure context). If that fails, select the `<pre>` contents so Ctrl+C works. The `.code-h` label is the fence's language word, capitalised as written (`powershell` → `PowerShell`, `bash` → `Bash`). With no language word it reads `Code`.

## 6. Rich text: how real items look

All text is built with `createElement` + `textContent`. Never use `innerHTML`, and never insert a string from the file as markup. Only this subset is recognised; anything else shows as literal text.

- **Title vs body:** the item's first paragraph is its title. That is the `- [ ]` line plus its indented continuation lines, up to the first blank line, nested bullet or fence. It shows in `.txt` (clamped to 2 lines) and in full in `.dt-t`. Everything after it, de-indented, is the body. An item with no body shows no `.body`.
- **Paragraphs:** blank-line separated, each a `<p>` (64ch max width, 16 px apart). Several paragraphs simply stack.
- **Bold** `**…**` → `<strong>` (weight 650, `--ink`). Bold at the start of an item, such as `**Admin → Settings:** …`, stays bold in the list title too.
- **Inline code** `` `…` `` → `<code>` (tinted, 0.9 em; no wrapping inside the title).
- **Links** `[text](url)`: `http:`/`https:` → `<a href target="_blank" rel="noopener noreferrer">` in teal, underlined. A relative path (`reference/billing.md`) → `<span class="ref" title="{path}">text</span>` (dotted underline, not clickable). Any other scheme → plain text.
- **Bullets** `- ` → `<ul>` (8 px between items). One nested level → `<ul>` inside the `<li>`, with circle markers. Deeper levels flatten into the second level. A bullet may hold its own paragraph text, bold, code and links.
- **Fenced code** ```` ``` ````, any number of them → one `.code` block each, 16 px apart, each with its own Copy. Long lines wrap (`pre-wrap`), and the copy keeps the original lines. A block over 320 px tall scrolls inside with the slim scrollbar. A fence inside a bullet sits under that bullet's text (`li > .code`, 10 px above).
- **Emoji and symbols** (🟠 ⚠️ 🔑 → §) are text and stay as written.
- `[ ]` / `[x]` only mark item state. They are never drawn as characters.

### Section-level text

- Paragraphs between `## Screens to check` and the first release or area heading go inside `details.how` (closed, summary `How to check`), each a `<p>`, bold lead-ins kept (`How to check:`, `Watch everywhere:`). Rare intro text under Jobs or Questions: the same, summary `About these`.
- `### 1.22.1` → a `.rel` with its strip. `#### Signed out` → a `.grp` area heading with its `done of total`.
- An area headed `Not ready yet (do not check)`, or any area whose bullets have no `[ ]`: `.grp` with an empty `.grp-n`, then `ul.nr` of plain bullets in `--mu`. No ticks, not counted, not selectable, skipped by `j`/`k`.
- `## Before going commercial` (or `## Later`): its bullets go in `details.later`, as plain text with no ticks.

## 7. Long lists (about 40 open items)

- The list pane scrolls on its own; header and rail stay put; the key hints stay pinned at its bottom on a `--bg` strip. Tabs jump to their section.
- The release strip wraps onto more lines (about 34 squares per line in the wide list).
- `j`/`k` keep the selected row in view. The detail pane scrolls separately. The rail scrolls only if there are many projects, with no reserved gutter.

## 8. Scrollbars

Every scrolling area (panes, table box, code blocks, textarea, the narrow page): 12 px gutter, 6 px rounded thumb (`--sb`, `--sb-hi` on hover), no track or arrows; Firefox gets the thin standard bar. List, detail and All projects reserve the gutter so text never jumps. The narrow project strip and the tabs scroll sideways with no bar.

## 9. Theme

The theme follows **both** the system and the button.

- No stored choice: the page follows `prefers-color-scheme` live.
- The button names the other theme (`Dark` / `Light`; `aria-label` "Switch to the dark theme"). Pressing it sets `data-theme` on `<html>` and stores it (`localStorage`, `ownerTasks.theme`). If the choice equals the system setting, the stored choice is removed instead, so the page follows the system again.
- Set `data-theme` before first paint from a small external, non-module `<script src>` in `<head>` (no inline script under the CSP), so there is no flash.

## 10. Widths

| Width | Layout |
|---|---|
| ≥ 1121 px | three columns: rail 264 px, list (fluid), detail 360–440 px. Header 28/40 px padding. |
| 861–1120 px | rail 224 px, detail 300–360 px, tighter pane padding. The orange agent counts in the rail hide; long names truncate with an ellipsis. |
| ≤ 860 px | one column, page scroll. The header's figures go on their own line. The rail becomes a sideways strip of All projects plus the waiting projects (quiet ones, group labels, progress bars and agent counts hidden). The file path, key hints and detail pane hide. The selected item opens in place (`.inl`) as one sheet, without the kind line and the repeated title. Tick 44×48 px, buttons 44 px tall. All projects shows `.pc` cards instead of the table. |

## 11. Icons (inline SVG, `aria-hidden="true"`, colour from `currentColor`)

```
mark  <svg width="18" height="18" viewBox="0 0 18 18" fill="none"><rect x="1" y="1" width="16" height="16" rx="5" fill="currentColor"/><path d="M5.5 9.2 8 11.6l4.5-5" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>
      (the check's colour comes from the CSS rule .brand svg path{stroke:var(--on)})
check <svg width="12" height="12" viewBox="0 0 12 12" fill="none"><path d="M2.5 6.2 5 8.6l4.5-5" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>
all   16×16, stroke 1.5: four rects x/y 2.5|9, 4.5×4.5, rx 1
job   16×16, stroke 1.5, round caps: <circle cx="8" cy="5.5" r="2.5"/><path d="M3 13.5c.8-2.4 2.7-3.5 5-3.5s4.2 1.1 5 3.5"/>
q     16×16, stroke 1.5, round joins: <path d="M2.5 4.5a2 2 0 0 1 2-2h7a2 2 0 0 1 2 2v5a2 2 0 0 1-2 2H7l-3 2.5v-2.6a2 2 0 0 1-1.5-1.9z"/>
scr   16×16, stroke 1.5: <rect x="2" y="2.5" width="12" height="8.5" rx="1.5"/><path d="M6 13.5h4"/>
later 16×16, stroke 1.5: <circle cx="8" cy="8" r="5.5"/><path d="M8 5v3l2 1.5"/>
copy  14×14 (viewBox 16), stroke 1.5: <rect x="5" y="5" width="8.5" height="8.5" rx="1.5"/><path d="M11 5V3.5A1.5 1.5 0 0 0 9.5 2h-6A1.5 1.5 0 0 0 2 3.5v6A1.5 1.5 0 0 0 3.5 11H5"/>
```

## 12. Not decided here (builder or owner)

- How a comment or drop is written into `owner-task.md` (the notation), and how the page reads it back as a note.
- Where the list of project folders comes from, and what Reload re-reads.
- Whether `Undo drop` (added in this spec; the canvas only shows Drop) is wanted.
