# Spec: Dynamic council seating and cross-host bridge
<!-- filename: 017-dynamic-council-bridge.md -->

**Status:** locked (2026-12-10, co-authored with the maintainer; anchored to Constitution Amendment 8 and Spec 016); built · **Date:** 2026-12-09 · **Scope:** suite-wide (amends [`011-calm-council.md`](./011-calm-council.md))

Let the calm council seat whatever models are available at run time without hard-coding model names,
and add a minimal, opt-in headless bridge so Claude Code and Antigravity CLI (`agy`)
can seat each other's models.

## Why

[`011-calm-council.md`](./011-calm-council.md) hard-codes Claude model aliases (`haiku`, `sonnet`, `fable`, Chair on `opus`)
and treats distinct models per seat as a hard gate.
Two real findings from 2026-12-09 break that setup:

1. **Host limits.** Claude Code exposes no `--list-models` flag,
   while `agy`'s in-session `invoke_subagent` accepts only tiers (`flash_lite`, `flash`, `pro`, `inherit`),
   not explicit model IDs.
   Even though `agy models` lists both Gemini 4 and Claude 5.5,
   an `agy` session cannot seat Claude through `invoke_subagent`,
   and `agy`'s partner Claude models sit behind a tighter third-party quota (observed HTTP 429 live).
   A Claude Code session likewise cannot seat Gemini without calling `agy`.
2. **Evidence on debate and diversity.** Recent work shows one strong model sampled cleanly
   can beat a mixed ensemble that includes weaker models (Self-MoA, +6.6%),
   and peer sway can flip right answers wrong unless agents move only on cited evidence.
   At the same time, error correlation across 350+ models averages roughly 60% and rises within the same provider
   (arXiv 2506.07962),
   so cross-family diversity still protects one-way doors against shared blind spots.

The right balance is strong models first, cross-family diversity when available,
no hard-coded model names in the skill,
and a tiny opt-in subprocess bridge using each CLI's own `-p --output-format json` surface.

Advances Article VIII (subtract hard-coded model drift and protocol bloat),
Article IX (stdlib helper, no SDK or daemon, no paid aggregator API),
Article X (private, single-user, off-by-default cross-vendor opt-in),
and Amendment 2 (honest stress-testing before one-way doors).
Researched and council-debated 2026-12-09
([`research.md`](../research.md#2026-12-09--dynamic-council-seating-model-diversity-and-cross-host--p-calls)).

## What it does

When a one-way decision calls for the council,
the Chair maps the lenses to capability tiers (`heavy`, `standard`, `light`)
and fills them from the current host plus any opted-in cross-host CLI.

- **Happy (cross-family opted in):** the council seats three to five strong advisors across at least two model families,
  runs anonymised cross-review ("move only on cited evidence"),
  and opens the synthesis with one passive seating line naming every host, model, and family used.
- **Quiet & empty:** a two-way door still skips the council (Spec 011 R5).
  When only one model family is available, or cross-host is disabled,
  the council runs on native host tiers and labels itself plainly:
  "single-family, framing diversity only."
  It never refuses to run over missing models.
- **When it fails:** if a bridged seat hits quota (such as `agy` exit 3 / HTTP 429),
  a vanished model ID, a missing binary, or its per-seat timeout,
  the helper falls back to another eligible strong model or in-host tier,
  or proceeds with the remaining seats down to the three-seat floor and names the missing lens.
  It never discards the person's input and never prompts on a countdown.

## Requirements

Amends [`011-calm-council.md`](./011-calm-council.md) directly at lines 6, 21–22, 38–39, 69–70 (hard per-seat model diversity / single-model refusal),
lines 62–64 and 71–72 (Agent-tool-only / no data egress), R1 (lines 83–84), R6 (lines 93–94), *Decided / open* (lines 110–113), and Spec 011's Check (lines 124–127);
all other Spec 011 guardrails (advisory only, no false certainty, anonymised cross-review, cited-evidence-only updates, no cheerleading) remain in force.

- **R1 (Ubiquitous).** The council skill (`SKILL.md`) shall define seats by capability tier
  (`heavy`, `standard`, `light`) and family-diversity preference,
  with zero hard-coded vendor model names.
- **R2 (Ubiquitous).** Seat assignment shall place strong models on `heavy` seats ahead of raw family count
  (never seating a weak model on a heavy lens for diversity's sake),
  and shall spread seats across distinct model families whenever strong models from two or more families are available.
- **R3 (State).** WHILE only one model family is available (or cross-host is not enabled),
  the council shall run using native host tiers or aliases
  and shall label the synthesis "single-family, framing diversity only."
- **R4 (Ubiquitous).** Cross-host and cross-vendor seating shall be off by default,
  enabled only by a one-time opt-in in `$XDG_CONFIG_HOME/calm/council.json`
  (default `~/.config/calm/council.json`, never committed to git)
  naming both allowed hosts (`allow_cross_host`) and allowed vendors or model families (`allow_vendors` / `allow_families`),
  so partner-hosted models (such as `claude-*` served through `agy`) are never selected without explicit vendor opt-in,
  with no per-run confirmation prompt.
- **R5 (Event).** WHEN a council synthesis is returned,
  it shall include one passive seating line naming each host, model, and family that ran.
- **R6 (Optional).** WHERE a cross-host CLI (`claude` or `agy`) and target vendor are opted in via the private config,
  the bridge helper shall invoke it via headless print mode (`-p --output-format json`)
  with non-interactive workspace isolation
  (`claude -p --model <id> --output-format json --safe-mode --no-session-persistence --permission-prompts none --tools "" -- <prompt>`,
  tool-disabled read-only, reading `.result`;
  `agy --sandbox --disable-slash-commands --model <id> --output-format json -p <prompt>` run with `cwd` set to a throwaway empty temporary directory,
  unmounted-workspace sandbox isolation since `agy` has no `--tools ""` flag, reading `.response`),
  passing the brief inline with no shell chaining, no prompt-only workspace guard, and no API key dependency.
- **R7 (Event).** WHEN bridging to `agy` without pinned model IDs in the private config,
  the helper shall query `agy models` at run time to resolve valid IDs by family and tier;
  WHEN staying in-host or calling `claude`,
  it shall use native tiers or aliases and optional private overrides without scraping unavailable lists.
- **R8 (Unwanted).** IF a bridged seat returns a quota or rate-limit error (e.g. `RESOURCE_EXHAUSTED` / HTTP 429)
  or an unknown model ID,
  THEN the helper shall re-discover or fall back to the next eligible strong model or in-host tier
  (respecting opt-in) and record the fallback in the seating line.
- **R9 (Unwanted).** IF a seat times out or fails to return,
  THEN the Chair shall proceed with the remaining seats while at least three succeeded
  and name the missing lens in the synthesis,
  or report honestly if fewer than three returned,
  never discarding the person's work.
- **R10 (Ubiquitous).** The bridge helper shall use Python stdlib only
  and add no external SDK, background daemon, or third-party aggregator API
  (Article IX; updates Spec 011 R6 to permit opted-in local cross-host CLIs while keeping zero aggregators or paid APIs).
- **R11 (Ubiquitous).** Anonymised cross-review and "move only on cited evidence" from Spec 011
  shall apply identically across in-host and bridged seats.

## Not this (non-goals)

- **Not ACP, MCP, or A2A.** Headless `-p --output-format json` is already stable on both CLIs
  and needs no daemon or adapter.
  ACP remains the upgrade path only if multi-turn streaming cross-host sessions are ever needed.
- **Not BYOK or vendor HTTP SDKs.** The bridge rides the authenticated CLIs already installed
  and never asks for raw API keys or proxies credentials.
- **Not an Article X amendment.** Off-by-default one-time opt-in with passive vendor disclosure
  satisfies Article X without weakening it.
- **Not a general multi-agent orchestrator.** Scoped to one-shot read-only advisor turns for the council
  (and reusable later by `constitution-steward` only if a separate spec asks for it).

## Research

- [Dynamic council seating and cross-host bridge](../research.md#2026-12-09--dynamic-council-seating-model-diversity-and-cross-host--p-calls) (2026-12-09):
  covers runtime discovery limits, LiteLLM tier/fallback patterns,
  mixed vs homogeneous debate literature (Self-MoA, martingale debate, peer sway, 2506.07962 correlated errors),
  Apple/Copilot opt-in privacy norms, `agy` partner-model routing,
  and live headless `-p` verification on both CLIs (including live HTTP 429 on `agy` third-party quota).
- [`011-calm-council.md`](./011-calm-council.md): the locked council procedure this spec amends.

## How (the plan)

1. **Tier mapping in `SKILL.md`.** Replace the hard-coded `haiku`/`sonnet`/`fable`/`opus` table in
   `.agents/skills/calm-council/SKILL.md` with role tiers:
   - `heavy`: Chair, Contrarian, First-principles.
   - `standard`: Executor.
   - `light` (or `standard` on high-stakes calls): Subtractor, ND/User.
   Add the single-family label rule (R3) and the passive seating line (R5).
2. **Private config schema (`~/.config/calm/council.json`).** Optional, local-only, never in git:
   ```json
   {
     "allow_cross_host": ["claude", "agy"],
     "allow_vendors": ["anthropic", "google"],
     "allow_families": ["claude", "gemini"],
     "prefer_families": ["claude", "gemini"],
     "timeout_seconds": 90,
     "overrides": {
       "heavy": {},
       "standard": {},
       "light": {}
     }
   }
   ```
   When absent, `allow_cross_host`, `allow_vendors`, and `allow_families` default to `[]` (current host and current family only).
   A partner-hosted model (such as `claude-*` inside `agy`) requires both the host (`agy`) and both involved vendors (`google` for routing, `anthropic` for the model) to be listed before it is eligible.
3. **Bridge helper (`.agents/skills/calm-council/scripts/seat.py`).** Stdlib Python (~320 lines):
   - Reads `~/.config/calm/council.json` if present; refuses any un-opted host, vendor, or family with a plain message (unknown partner models fail closed).
   - Parses `agy models` two-column output (skipping spinner lines, grouping strictly by family prefix `gemini-` vs `claude-` and effort suffix `-xhigh`/`-high`/`-medium`/`-low`, with no codename hard-coding) only when `agy` is opted in and no explicit ID is pinned.
   - Dispatches Round 1 and Round 2 prompts via `subprocess.run` (no shell, list args, per-seat timeout)
     using the verified flags in R6.
   - Returns clean JSON to the Chair: `{seat, host, model, family, status, text, fallback}`.
4. **Routing note in docs.** Record plainly in `SKILL.md`
   that Claude models served through `agy` route via Google's infrastructure
   (subject to the account's Google consumer vs Workspace/Enterprise telemetry terms),
   whereas `claude -p` routes directly to Anthropic.
5. **Direct edits to `011-calm-council.md`.** Update lines 6, 21–22, 38–39, 62–64, 69–72, 83–84 (R1),
   93–94 (R6), 110–113 (*Decided / open*), and 124–127 (Spec 011's Check)
   directly on lock so Spec 011 and Spec 017 never contradict each other.

## Decided

- **Default per-seat timeout (2026-12-10):** 90 seconds for bridged `-p` seats (generous enough for `heavy` reasoning,
  bounded so a wedged CLI does not stall the room).

## Tasks

Fill and run only after lock. Smallest increments first.

- [x] Update `.agents/skills/calm-council/SKILL.md` to role tiers (`heavy`/`standard`/`light`),
      removing all hard-coded model names, and add the passive seating line and single-family label (R1, R2, R3, R5, R11).
- [x] Amend `docs/specs/011-calm-council.md` directly at lines 6, 21–22, 38–39, 62–64, 69–72, 83–84 (R1), 93–94 (R6), 110–113 (*Decided / open*), and 124–127 (Check) to align with Spec 017 (R1, R2, R3, R4, R10).
- [x] Write `.agents/skills/calm-council/scripts/seat.py` (stdlib only): private config loader, off-by-default host/vendor guard,
      `agy models` parser, `-p` dispatch for `claude` (with `--tools ""`) and `agy` (with `--sandbox` in an empty temp `cwd`), quota/timeout fallback (R4, R6, R7, R8, R9, R10).
- [x] Add stdlib unit tests (`test_seat.py`, 13/13 passing) for config defaults (off by default), fail-closed unknown partner models, cross-family seating plan honesty, `agy models` parsing,
      HTTP 429 fallback, vanished-model fallback, and timeout degradation (R4, R7, R8, R9).
- [x] Run one live cross-family council smoke test (`seat.py` → `claude-haiku-5-5` and `seat.py` → `gemini-4-neon-low`),
      confirming zero workspace files touched (R5, R6, R11).
- [x] Re-run the four-line skill Check from Spec 012 on the updated `calm-council` skill (108-line body, 510-char routing description, one job, portable & honest) (Spec 012 R2).

## Constitution Check

1. **Serves:** VIII (cuts hard-coded models and heavy agent protocols),
   IX (stdlib helper, zero SDK or API deps),
   X (private single-user, off-by-default cross-vendor opt-in, passive disclosure),
   and Amendment 2 (stronger, honest one-way door stress-tests).
2. **Violates:** none once Constitution Amendment 8 is ratified (revising the prior "One host, assume Claude Code"
   working principle at `CONSTITUTION.md:155-160`) and Spec 011 lines 6, 21–22, 38–39, 62–64, 69–72, 83–84, 93–94, 110–113, and 124–127 are amended as specified here.
   Checked against all eleven Articles and Banned patterns.
   Cross-host and cross-vendor egress is off by default and requires one-time local opt-in per host and vendor;
   bridged calls protect the workspace without relying on prompt wording (`--tools ""` tool-disabled read-only on `claude`;
   unmounted-workspace `--sandbox` isolation in an empty temp `cwd` on `agy`, verified live 2026-12-09);
   no recurring prompts, no telemetry, no countdown discarding the person's work.
3. **Subtracts:** removes hard-coded model aliases from `calm-council`,
   removes the false "refuse if single-family" gate,
   and declines ACP adapters, MCP servers, A2A, and paid multi-vendor APIs.
4. **Calm:** silent two-way skip, honest single-family label, passive one-line seating notice,
   graceful fallback on quota or timeout, advisory only, you lock.
