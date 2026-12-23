---
name: site-scraper-screenshots
description: Use site-scraper's `screenshot` subcommand to capture full-page PNG screenshots of one or more live URLs (design review, before/after comparisons, QA, visual audits) instead of writing a one-off Playwright/Puppeteer script — a single CLI call handles full-page capture, animation settling and desktop/tablet/mobile viewports. Trigger on any request to screenshot a website/page/URL or capture a site's visual state. Not for Playwright E2E test specs/assertions (see the `playwright` skill) or for driving a local dev server to check a code change (see the `run` skill).
---

# site-scraper screenshots

Own tool, maintained by the user (`casoon/site-scraper`, Rust, headless
Chrome). Reach for it any time a screenshot of a real, live URL is needed —
it's faster to invoke than scaffolding a Playwright script and already
handles full-page capture correctly.

## Gotchas

- **Requires Chrome/Chromium installed locally** — `site-scraper` auto-detects
  it. If missing, the error message prints the right install command for the
  OS; just relay it, don't try to work around it.
- **Full-page screenshots default to an 800×600-derived layout only on very
  old builds.** Since v1.4.5 the default viewport is 1440×900 desktop — if a
  screenshot looks like a mobile/tablet layout on a responsive site, check
  `site-scraper --version` first; upgrade with the install command below.
- **A page's own HTTP status doesn't block capture in `screenshot` mode.**
  Since v1.4.5, 4xx/5xx pages (e.g. a custom 404) are still captured, with the
  status shown next to the saved file — useful for design-reviewing error
  pages. (Crawl/mirror mode still fails on error status; that's unrelated.)
- **Long/animated pages can exceed the default 60s navigation timeout** —
  raise it with `--timeout <seconds>` rather than assuming the page is
  broken.
- **A screenshot only overwrites its output file once fully captured** (atomic
  write), so a failed run never corrupts a previous good screenshot — safe to
  re-run.
- **Exit code is `1` if any screenshot failed** — check it in scripts instead
  of grepping stdout.
- **File names are deterministic**: `<host>--<path>--<query>.png` (e.g.
  `example.com--index.png`, `example.com--produkte--produkt-a.png`); colliding
  names get a short stable hash appended. Same URL list → same file names
  across runs.

## Usage

```sh
# One URL, desktop viewport (default), into ./screenshots/
site-scraper screenshot https://example.com

# A list of URLs (one per line, blank lines / # comments ignored)
site-scraper screenshot --file urls.txt --output shots/

# Mobile viewport with mobile emulation (scale factor, touch, mobile UA)
site-scraper screenshot https://example.com --device mobile

# Tablet viewport
site-scraper screenshot https://example.com --device tablet

# Slow/heavy page: raise the navigation timeout
site-scraper screenshot https://example.com --timeout 120

# More parallel browser tabs (default: 2)
site-scraper screenshot --file urls.txt --concurrency 4
```

Full flag reference: `site-scraper screenshot --help`.

## Install / upgrade

```sh
curl -fsSL https://raw.githubusercontent.com/casoon/site-scraper/main/install.sh | bash
```

Installs to `~/.local/bin/site-scraper` by default (`INSTALL_DIR=...` to
override). Re-running the same command upgrades to the latest release.

## When NOT to use this

- Writing or debugging an actual E2E test (assertions, interactions, CI
  gating) → use the `playwright` skill instead.
- Checking that a local dev server reflects a just-made code change → use the
  `run` skill instead.
- Mirroring/crawling a whole site's HTML/CSS/assets (not just a screenshot) →
  that's `site-scraper <URL>` without the `screenshot` subcommand — same
  tool, different mode.
