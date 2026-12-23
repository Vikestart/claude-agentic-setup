# <Project>

*What a new session cannot see in the code. Keep it a short map; the reasoning lives in `.docs/reference/`.*

<One paragraph: what the product does, who uses it, and what it is not.>

## Map: read the matching file before touching that system
- [.docs/reference/platform-manifest.md](.docs/reference/platform-manifest.md): which platform capabilities exist,
  which are deferred and why. Maintained through the `asdev-blueprints` skill.
- <[.docs/reference/<area>.md]: one line per file, with the paths that trigger it.>
- **Routing and boot:** <the entry file, and only what a new session would get wrong.>
- **Migrations:** `<location>`. **Release gate:** `<command>`. **Version:** `<constant or file>`, bumped with every
  change to a cached asset <and `<CACHE_NAME>` with it, if there is a service worker>.

## Environments
| | Local | Staging | Production |
|---|---|---|---|
| URL | `https://<project>.localhost` | `https://staging.<domain>`, **tailnet only** | `https://<domain>` |
| Deploy | working tree | push to `staging` fires the webhook | merge `staging` into `main` fires the webhook; never push `main` |
| Database | `<project>_dev` on `127.0.0.1` | `<project>_staging` on the VPS | `<project>` on the VPS |
| Secrets | root `.env` (git-ignored) | <file or path> | <file or path> |
| Indexing | none | `noindex` on every response | indexable |

- A mismatch between `APP_ENV` and `DB_NAME` is reported at boot. An unstated `DB_HOST` means loopback, nothing else.
- Provider keys: sandbox on local and staging, live only in production.

## Owner decisions
- Fonts, icons and libraries are self-hosted, so the CSP needs no other origin.
- **Dev sign-ins:** `<tools/dev script>` makes one throwaway account per role, on the local database only. Never the
  owner's login, never a bypass route.

## Prohibitions
- A migration that can change or destroy existing data needs the owner's explicit approval and never rides the deploy
  hook.
- <Project-specific, for example "the payment provider named in the Privacy Policy must match the billing code".>
