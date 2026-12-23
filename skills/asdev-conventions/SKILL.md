---
name: asdev-conventions
description: House style for the owner's plain web projects (PHP 8+, native ES modules, hand-written CSS, no framework or build step). Use when writing PHP, JS, CSS or HTML in one of them, or when starting a new one.
---

# House style

Plain PHP 8+, ES modules loaded natively, hand-written CSS. No framework, Composer or npm package, or
bundler: adding one is the owner's decision. Match the code around you; where two of a project's own
idioms conflict, use the newer, stricter one in new files. This page holds only what the code does not
show.

- **Never `display:block` a FontAwesome icon.** Duotone glyphs are two stacked layers, and block pulls
  them apart. Use `inline-block` inside a `text-align:center` parent.
- **Gradient-clipped headings repaint child icons.** `-webkit-text-fill-color:transparent` is inherited,
  so an icon inside needs its own fill colour. Look at it in the browser; no scanner sees this.
- **Long comments that record why something is so stay.** Each marks something that once went wrong.
  They are not a model for new code: comment only what someone changing it would get wrong.
- **Everything is self-hosted** (fonts, FontAwesome, libraries) because of the CSP. No base64 images and
  no SVG drawn in code; a sprite file through `<svg><use href="sprite.svg#name">` is fine.
- **Cache-bust with `filemtime()` or a release version**, never a random value.
- **Confirmations use the project's toast**, not an inline "Saved". Inline text is for errors and
  lasting warnings.
- **Projects with sign-in have dev seed accounts**: a `tools/dev` script makes one throwaway account per
  role, only on the local database, with logins in a committed file that `AGENTS.md` names. Never the
  owner's own login, never a bypass route.
- **Security:** parameterized queries through the project's database layer, output escaped with
  `htmlspecialchars($val, ENT_QUOTES, 'UTF-8')`, `strict_types` in PHP logic files, no database or
  routing logic in templates, secrets in the ignored root `.env` with a committed `.example`.
- **A project's `AGENTS.md`** is read on every turn there, so detail about one system belongs in
  `.docs/reference/`.

Projects differ on purpose in database layer, API shape and theming. If the `local/` folder exists,
`python "<this-skill>/local/project_context.py" --path <project-dir> --changed` names what applies, and
`local/projects.md` compares the projects.

More, when nothing nearby shows the pattern: [php.md](references/php.md) (endpoints, sessions, auth),
[js.md](references/js.md) (router, fetch wrapper, service worker) and [css.md](references/css.md)
(formatting, tokens, theming, icons).
