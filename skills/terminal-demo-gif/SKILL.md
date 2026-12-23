---
name: terminal-demo-gif
description: Record a CLI/TUI demo as a GIF with VHS tape files — for a README header, a release post, or a directory submission (Terminal Trove, awesome-lists) that requires an image preview. Covers the tape layout, a repeatable record.sh, fixture projects that make the tool look like it does in real use, and the silent-failure modes of VHS itself. Not for screenshots of websites (see site-scraper-screenshots) and not for Playwright/E2E video artifacts.
---

# Terminal demo GIFs with VHS

A tape is a script: the recording is reproducible, reviewable in a diff, and
re-recordable after the UI changes. That is the whole reason to prefer it over
a screen capture.

## Gotchas

- **VHS fails silently.** It prints `Creating x.gif…`, exits **0**, and writes
  nothing. Always check the file exists afterwards — `record.sh` below does.
- **VHS 0.12.0 produces no frames with Chrome 154+** (measured 2026-09).
  VHS drives a headless Chrome over ttyd; with a current Chrome the frame
  directory stays empty and `ffmpeg` is never called. Diagnose in this order:
  1. `ls -d ${TMPDIR}vhs[0-9]*` right after a run — empty means the capture
     stage failed, not the encode stage.
  2. Put a wrapper named `ffmpeg` first on `PATH` that logs its args. No log
     means VHS never got as far as encoding.
  There is no flag to work around it; VHS has no browser-path override. The
  options are an older Chrome, a VHS built from `main` (needs Go), or
  recording on another machine / in CI (`charmbracelet/vhs-action`).
- **`Set` after the first command is ignored**, with a warning that is easy to
  miss in a long run. Every `Output` / `Set Width` / `Set Height` goes at the
  very top, *before* `Source config.tape` — sourcing a file whose last lines
  type a prompt counts as "the first command".
- **Quote every path.** `Output /tmp/my-demo/x.gif` is a parser error
  (`Invalid command: my-demo/x.gif`); `Output "/tmp/my-demo/x.gif"` is fine.
- **Record from a short path.** Tools print absolute paths — a rustfmt diff, a
  pnpm header, a stack trace — and `/var/folders/vf/4rz59k…/T/` in the frame
  is unreadable. `/tmp/<tool>-demo` stays legible.
- **Record outside the repository** when the tool walks up to find a project
  root (cargo, npm, git). A fixture inside the repo inherits the repo's own
  manifest and shows tasks that are not its own.
- **Put the fresh binary first on `PATH`** so the tape can type a bare command
  name instead of `./target/release/x`.

## The shape

```
demo/
├── README.md        what the fixtures are, why they sit outside the tree
├── record.sh        build → copy fixtures → PATH → vhs
├── fixtures/        the fake projects
└── tapes/
    ├── config.tape  shared Set directives + prompt setup, sourced by the rest
    ├── hero.tape    the one image that has to carry the whole idea
    └── …            one tape per claim the README makes
assets/              the GIFs, committed
```

`templates/config.tape` and `templates/record.sh` next to this skill are
starting points — copy, don't re-derive.

## Fixtures

A tool demoed in its own repository shows its own repository. Build the project
it is *for*: enough entries to trigger the interesting layout, real-sounding
names, descriptions that read like a colleague wrote them.

- **Fake the project, never the tool's output.** Let scripts point at small
  `bin/*.sh` that print what the real tool would print (`vite ready in 284ms`,
  a drizzle migration list). The tool under demo stays untouched, and what the
  viewer sees it do is what it does.
- **Let one thing fail.** An all-green check run says less than one red line
  with the failure relayed under it. Leave one file unformatted, one dependency
  outdated — a failure the tool actually found beats a staged one.
- **Keep the crate/package dependency-free** so a fresh copy in `/tmp` needs no
  network and compiles in a second.

## Tape rhythm

Timing is the whole craft. A tape that types at machine speed reads as a
glitch; one with 3s pauses everywhere is skipped.

```
Type "mytool" Sleep 400ms Enter   # the pause before Enter reads as a decision
Sleep 2.5s                        # let the first screen land, then move
Right Sleep 1.2s                  # one beat per keystroke that changes the view
Type "/" Sleep 500ms
Type "db" Sleep 1.6s              # longer: the viewer is reading results now
Enter
Sleep 4s                          # the payoff needs the most room
```

- Open with the bare command being typed. Nobody believes a demo that starts
  mid-screen.
- One claim per tape. The hero tape may chain two, never four.
- End on the thing the README promised, held long enough to read.
- 1000–1200px wide, 480–780px high. Taller frames shrink the text in a GitHub
  README to nothing.

## Embedding

Reference GIFs by **absolute raw URL**, not a relative path:

```markdown
![what is happening, for a screen reader](https://raw.githubusercontent.com/<owner>/<repo>/main/assets/demo.gif)
```

crates.io and npm render the README away from the repository, where a relative
path is a broken image. Then exclude `assets/**` and `demo/**` from the
published package (`exclude` in `Cargo.toml`, `files` in `package.json`) so a
few MB of GIF do not ship with every install.

Alt text says what happens in the recording, not "demo gif".

## Directory submissions

Terminal Trove (`terminaltrove.com/submit/`) requires an image preview
(PNG/GIF/MP4) — the hero GIF is exactly that. Their other criteria: cross
platform *preferred*, standalone binaries preferred, and the tool must not be
listed yet. Check the front page for a tool that already does the same thing
and say in "what makes this different?" what that one cannot do.

## Without a browser

When VHS cannot be made to render, the asciicast route has no browser in it at
all: produce a `.cast`, render it with `agg` (`brew install agg`).

- [`castwright`](https://crates.io/crates/castwright) takes a script of
  `$ command` lines and writes an asciicast; `-x` actually executes them and
  captures their output, and the typing is animated. Line-oriented, so it
  covers plain command-line scenes well.
- **It cannot send keystrokes into a running TUI** — no arrow keys, no `/`
  filter, no Enter on a highlighted row. That is the one thing VHS does that
  the asciicast tools do not, and it is usually the hero shot. Driving a PTY
  with `expect` around `asciinema rec` covers it, at the cost of writing the
  timing by hand.

Split the tapes accordingly: the command-line scenes move over cleanly, the
interactive one is the one that decides whether the route works.
