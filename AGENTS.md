# AGENTS.md

## Cursor Cloud specific instructions

This repository is a **GitHub profile README** for the user `Tissue11`. It contains only `README.md` (mostly Russian). There is **no application code, package manifest, build system, automated tests, lint config, or backend/frontend services** — so there is nothing to build/test/lint in the traditional sense. The "product" is the rendered Markdown as it appears on the GitHub profile page.

### Previewing the README (the dev loop)

Preview the README exactly as GitHub renders it using [`grip`](https://github.com/joeyespo/grip) (installed by the update script, available at `~/.local/bin/grip`):

```bash
~/.local/bin/grip README.md 0.0.0.0:6419
```

Then open `http://localhost:6419`. Editing `README.md` and reloading the browser shows the change (grip re-renders the file on each request).

Notes / gotchas:
- `grip` renders via GitHub's Markdown API. Unauthenticated requests are rate-limited (~60/hour); set a token via `grip --pass <GITHUB_TOKEN>` or the `GRIPHOME` config if you hit `403` rate-limit errors.
- Many images in the README are external badges/stats (shields.io, github-readme-stats, etc.). If egress is restricted those images may not load, but the Markdown structure/text still renders correctly.
