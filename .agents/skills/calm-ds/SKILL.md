---
name: calm-ds
description: "The calm design system — the look and the words for every surface built the calm way. Use whenever building or restyling anything visual or written-for-reading: an artifact, HTML page, mockup, wireframe, poster, UI, component, chart, dashboard, README, slide, wallpaper, or CSS. Also use when choosing colours, type, or spacing, when writing microcopy, empty states or error text, and when a bundled or generic design skill (artifact-design, frontend-design, high-end-visual-design, dataviz) would otherwise set the aesthetic. Monochrome ink-on-paper, one clay accent, four locked faces, hand-made not templated."
---

# calm-ds

The calm suite has one identity across every app and surface. It is not the un-calm default look, and it
is not generic good design. When a bundled design skill is also loaded, this one wins on aesthetics:
those skills know craft in general, this file knows calm in particular.

Canonical sources, all in the calm repo (`~/.local/share/calm/live` when installed):

| What | Where |
| --- | --- |
| The look (locked) | `docs/identity.md` |
| The words | `docs/calm-language.md` |
| Tokens | `tokens.css` |
| Fonts, base64 | `calm-fonts.css` |
| The logo | `assets/logo/` (rules: `001-logo.md`) |
| Start here | `assets/scaffold/starter.html` |
| Held by a machine | `scripts/calm-check.py` (spec: `docs/specs/013-calm-check.md`) |
| Governing law | `CONSTITUTION.md` (Articles VI, IX, XI) |

Read `identity.md` before any substantial visual work. What follows is the part you must not get wrong
even if you read nothing else.

## Palette

Monochrome. Hierarchy comes from space, weight and type, never from colour-coding.

- Warm off-white paper and near-black ink in light; soft off-black and bone-white ink in dark. Never pure
  `#000` or `#fff`, so it reads as paper rather than screen.
- Always build both themes. Light-only is not finished work.
- One exception: a single muted clay accent (`--calm-accent`) for the rare genuinely time-bound thing.
  Never alarm-red. Most time-sensitivity is carried by position and weight instead.
- Build on the token variables. Never hard-code a colour.

Scoped departures, already documented, do not generalise: terminal and code surfaces use the warm pastel
ANSI palette (`assets/terminal/`), and `calm-wallpapers` may use research-earned low-saturation colour.

## Type does all the work

Four faces, locked on specimens 2026-06-25. Each has one job.

- **Atkinson Hyperlegible** — body, UI, almost all the words. Built for maximum letter distinction.
- **Yrsa** — display serif. Headlines and leads, the serious work-facing voice.
- **Shantell Sans** — the hand. Wordmark, a desk note, a sign-off. Short, large, low-stakes text only.
- **IBM Plex Mono** — code, terminal, eyebrows and labels.

In artifacts the sandbox CSP blocks font CDNs, so inline `calm-fonts.css` into the page's `<style>`. It is
self-contained base64 covering all four faces, roughly 157 KB. Without it the page falls back to stand-in
system fonts, which is the templated look Article XI rules out.

## Motion

Almost none. No autoplay, no loops, nothing that grabs attention. What moves is slow and ambient, and
`prefers-reduced-motion` is always honoured.

## The hand-made test (Article XI)

Every surface answers one question before it ships: does this look hand-made, or does it look like a default?

**The tell to avoid.** Letter-spaced uppercase labels stacked over machine-perfect hairline rules, evenly
spaced everything, stand-in system fonts. It reads templated and corporate. Explicitly out.

**What to reach for.** Real lettering in the hand rather than tracked-out sans. Rules and marks with some
irregularity rather than a perfect 1px line. Single-ink line work, Peanuts-gentle, huge feeling from few
marks. Type, space and ink chosen rather than defaulted.

No gradients, no 3D, no stock-illustration gloss.

## Words on the surface

Type is a design decision and so is the sentence set in it. Labels, empty states, errors and button text are
part of the look, so they answer here. Full patterns in `calm-language.md`.

Lean toward: "when you're ready", "that's allowed", "nothing's waiting on you", "this'll keep", "no rush".
Avoid: "you should / must", "don't forget", "overdue / behind", `!` and ALL-CAPS alarm, streak framing,
urgency where there is no real deadline, anything that makes absence feel like debt.

The general don't-read-as-generated rules are not scoped to surfaces, so they live in the always-loaded
register in your global rules (`~/.claude/CLAUDE.md` or `~/.gemini/config/AGENTS.md`) rather than here. Read the copy aloud once at pace; if it trips or ends on
a closer, fix it.

## Building it

Own the whole look in calm's own tokens and CSS. No styled component library, it would impose someone
else's aesthetic. Rent only interaction and accessibility, via a headless primitive, and only when a real
component needs it. Keep specs target-neutral: tokens plus plain-language behaviour contracts, not
framework code.

Start from `assets/scaffold/starter.html` rather than from memory. It carries only the parts with one
correct answer — tokens, the four faces in their jobs, both themes, reduced-motion, the splice line — and
no composition at all, so there is nothing templated to inherit. The body is empty on purpose.

`scripts/calm-check.py` holds the deterministic half: a colour literal where `var()` belongs, a token
named anything other than `--calm-*`, a `--calm-*` value that has drifted from `tokens.css`, a dark
selector that isn't `[data-theme="dark"]`. It runs on write and talks to the model, not to the person.
There is no way to suppress it — if a rule is wrong, the rule comes out of the spec. Everything above this
line, the voice and the hand-made test, is judgement and stays yours.

---
Canonical here in the calm repo (`.agents/skills/calm-ds`). Reachable from every project via one detached
git worktree pinned to `origin/main` at `~/.local/share/calm/live` (linked into `~/.claude/skills/calm-ds`
for Claude Code and `~/.gemini/config/skills.json` for `agy`). One source of truth in git, independent of
whichever branch the primary checkout sits on, and what loads globally is always the published skill rather
than local work in progress. Absolute paths only, so it resolves outside the repo.

Refresh after pushing to `main`:
`git -C ~/.local/share/calm/live fetch origin` then `git -C ~/.local/share/calm/live reset --hard origin/main`
