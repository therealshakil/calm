# Spec: Dynamic council seating and cross-host bridge
<!-- filename: 017-dynamic-council-bridge.md -->

**Status:** locked (2026-12-10, revised and approved with the maintainer; anchored to Constitution Amendment 8 and Spec 016); built · **Date:** 2026-12-09 · **Scope:** suite-wide (amends [`011-calm-council.md`](./011-calm-council.md))

Let the calm council seat whatever models are available at run time without hard-coding model names,
and add a minimal, one-time-confirmed headless bridge so Claude Code and Antigravity CLI (`agy`)
can seat each other's models (and `agy`'s partner models when opted in) with cross-CLI fallback.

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
and a tiny subprocess bridge using each installed CLI's own `-p --output-format json` surface
(off by default until confirmed once on first opportunity and persisted to `~/.config/calm/council.json`).

Advances Article VIII (subtract hard-coded model drift and protocol bloat),
Article IX (stdlib helper, no SDK or daemon, no paid aggregator API),
Article X (private, single-user, off-by-default one-time opt-in with fail-closed config guard and passive disclosure),
and Amendment 2 (honest stress-testing before one-way doors).
Researched and council-debated 2026-12-09, revised 2026-12-10
([`research.md`](../research.md#2026-12-10--cross-host-council-first-run-opt-in-and-fallback-cascade)).

## What it does

When a one-way decision calls for the council,
the Chair maps the lenses to capability tiers (`heavy`, `standard`, `light`)
and fills them from the current host plus any opted-in cross-host CLI or partner family,
preferring cross-family diversity and falling back across models and CLIs to whatever is currently accessible.

- **First run (one-time confirmation):** when a cross-family opportunity exists that has not been asked yet
  (both `claude` and `agy` installed, or only `agy` installed with partner Claude models),
  the assistant asks one neutral question once and saves the answer to `~/.config/calm/council.json`
  (recording `asked_situations` so the same situation is never asked twice).
  A genuinely new situation (for example installing `claude` after previously having only `agy`) gets its single question once.
- **Happy (cross-family opted in):** every subsequent run reads `~/.config/calm/council.json` silently,
  seats three to five strong advisors across at least two model families (preferring direct `claude -p` over Google-routed partner Claude whenever both CLIs are installed),
  runs anonymised cross-review ("move only on cited evidence"),
  and opens the synthesis with one passive seating line naming every host, model, route (e.g. `claude via agy/Google`), and family used.
- **Quiet & empty:** a two-way door still skips the council (Spec 011 R5).
  When only `claude` is installed (no cross-family opportunity), or the person opted out,
  nothing is asked; the council runs on native host tiers and labels itself plainly:
  "single-family, framing diversity only."
  It never refuses to run over missing or inaccessible models.
- **When it fails:** if a seat hits quota (HTTP 429 / `RESOURCE_EXHAUSTED` / usage limit),
  an access or entitlement error (HTTP 403/404, unauthorized, unavailable alias),
  a vanished model ID, or a deleted CLI,
  the seat is reseated down the fallback cascade (same CLI → other opted-in CLI's native family → opted-in partner models → current host's native subagents) without mutating `council.json`,
  and the seating line records what happened (dropping back to `single-family, framing diversity only` if all seats land on one family).
  If an existing `~/.config/calm/council.json` is malformed or unreadable, the helper fails closed to current-host only and surfaces the config error plainly.
  A seat is dropped only if every option fails or times out, keeping the three-seat floor (R9) and never discarding the person's input.

## Requirements

Amends [`011-calm-council.md`](./011-calm-council.md) directly (Why, What it does, Guardrails, Not this, R1, R6, How it's inherited, Decided / open, and Constitution Check);
all other Spec 011 guardrails (advisory only, no false certainty, anonymised cross-review, cited-evidence-only updates, no cheerleading) remain in force.

- **R1 (Ubiquitous).** The council skill (`SKILL.md`) shall define seats by capability tier
  (`heavy`, `standard`, `light`) and family-diversity preference,
  with zero hard-coded vendor model names.
- **R2 (Ubiquitous).** Seat assignment shall place strong models on `heavy` seats ahead of raw family count
  (never seating a weak model on a heavy lens for diversity's sake),
  and shall spread seats across distinct model families whenever strong models from two or more families are available.
- **R3 (State).** WHILE only one model family is available (only `claude` installed, the other CLI deleted or unavailable, or cross-host/partner models declined or unconfigured),
  the council shall run using the best accessible models on the current host
  and shall label the synthesis "single-family, framing diversity only."
- **R4 (Ubiquitous).** Cross-host and partner-model seating shall stay off by default
  until confirmed once on the first cross-family opportunity (both `claude` and `agy` installed, or `agy` alone with Google-routed partner Claude models)
  and persisted in `$XDG_CONFIG_HOME/calm/council.json` (default `~/.config/calm/council.json`, never committed to git)
  naming allowed hosts (`allow_cross_host`), allowed vendors (`allow_vendors`), allowed families (`allow_families`),
  whether partner-hosted models are permitted (`allow_partner_models`), and which situations have already been asked (`asked_situations`),
  so the same situation is never asked twice.
  IF an existing `council.json` is malformed JSON, wrong-typed, or unreadable,
  THEN the helper shall fail closed to current-host only and surface the config error on the seating line.
- **R5 (Event).** WHEN a council synthesis is returned,
  it shall include one passive seating line naming each host, model, route (marking Google-routed partner models as `claude via agy/Google`), and family that ran,
  plus any fallback, missing-CLI notice, or config error.
- **R6 (Optional).** WHERE a supported cross-host CLI (`claude` or `agy`) and target vendor/family are opted in via `council.json`,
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
- **R8 (Unwanted).** IF a seat returns a quota or usage-limit error (e.g. `RESOURCE_EXHAUSTED` / HTTP 429 / usage limit),
  an access or entitlement error (e.g. HTTP 403/404, unauthorized, unavailable model),
  an unknown model ID, or a deleted/missing CLI binary,
  THEN the helper shall reseat the lens down the fallback order
  (same CLI → other opted-in CLI's native family → opted-in partner models → current host's native subagents)
  without mutating `council.json` (so reinstalling a CLI or waiting for quota reset restores full seating automatically),
  and shall record the fallback or missing CLI in the seating line (reverting to `single-family, framing diversity only` if all seats land on one family).
- **R9 (Unwanted).** IF every fallback for a seat fails or times out,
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
- **Not an Article X amendment.** Off-by-default one-time first-use confirmation, fail-closed invalid-config handling, and passive vendor/route disclosure satisfy Articles VII and X without needing any further Constitution amendment beyond Amendment 8.
- **Not a general multi-agent orchestrator.** Scoped to one-shot read-only advisor turns for the council
  (and reusable later by `constitution-steward` only if a separate spec asks for it).

## Research

- [Cross-host council first-run opt-in and fallback cascade](../research.md#2026-12-10--cross-host-council-first-run-opt-in-and-fallback-cascade) (2026-12-10):
  weighs default-on vs one-time first-use confirmation, `agy`-alone partner Claude opt-in, cross-CLI quota/access fallback order, deleted-CLI handling, and fail-closed invalid config.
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
     "allow_partner_models": false,
     "asked_situations": ["both_clis"],
     "prefer_families": ["claude", "gemini"],
     "timeout_seconds": 90,
     "overrides": {
       "heavy": {},
       "standard": {},
       "light": {}
     }
   }
   ```
   When absent, `allow_cross_host`, `allow_vendors`, `allow_families`, and `asked_situations` default to `[]` and `allow_partner_models` defaults to `false` (off by default).
   On first run, `seat.py plan` checks installed CLIs (`shutil.which`) against `asked_situations` and reports `prompt_needed` (`both_clis` or `agy_partner`) when the person has not yet been asked for that situation; `seat.py configure` persists their one-time yes/no answer.
   When an existing `council.json` is malformed JSON, wrong-typed, or unreadable, `seat.py` fails closed to current-host only and sets `config_error` so the Chair surfaces it on the seating line.
   A partner-hosted model (such as `claude-*` inside `agy`) requires `"allow_partner_models": true` plus both involved vendors (`google` and `anthropic`) and the model family (`claude`); unknown partner models always fail closed.
3. **Bridge helper (`.agents/skills/calm-council/scripts/seat.py`).** Stdlib Python (~580 lines):
   - Reads `~/.config/calm/council.json` if present (fail-closed with `config_error` if malformed/unreadable); refuses any un-opted host, vendor, family, or partner model.
   - `plan --current-host <claude|agy>` detects installed CLIs live, surfaces `prompt_needed` if a new cross-family situation has not been asked yet, notes any opted-in but deleted CLI in `missing_clis`, and prefers direct `claude -p` over Google-routed partner Claude whenever both CLIs are installed.
   - `configure --situation <both_clis|agy_partner> --enable <yes|no>` writes `~/.config/calm/council.json` atomically so the person is never asked twice for the same situation.
   - `invoke` dispatches Round 1 and Round 2 prompts via `subprocess.run` (no shell, list args, per-seat timeout) using the verified flags in R6, cascading across same-CLI models → other opted-in CLI's native family → opted-in partner models on quota, access/403/404, vanished-model, or missing-CLI errors without mutating `council.json`.
   - Returns clean JSON to the Chair: `{seat, host, model, route, family, status, text, fallback}`.
4. **Routing note in docs.** Record plainly in `SKILL.md`
   that Claude models served through `agy` route via Google's infrastructure (`claude via agy/Google`,
   subject to the account's Google consumer vs Workspace/Enterprise telemetry terms),
   whereas `claude -p` routes directly to Anthropic.
5. **Direct edits to `011-calm-council.md`.** Keep `011-calm-council.md` (Why, What it does, Guardrails, Not this, R1, R6, How it's inherited, Decided / open, and Constitution Check) aligned directly with Spec 017 so the two specs never contradict each other.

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

- [x] Update `seat.py`, `test_seat.py` (18/18 passing), and `.agents/skills/calm-council/SKILL.md` (111 lines, Spec 012 Check re-verified) for Option 2: one-time first-run confirmation (`asked_situations`, `both_clis` and `agy_partner`), fail-closed malformed/unreadable `council.json`, cross-CLI fallback cascade (same CLI → other opted-in CLI → opted-in partner → in-host), 403/404/usage-limit retry, and deleted-CLI detection (R3, R4, R5, R6, R8, R9).

## Constitution Check

1. **Serves:** VIII (cuts hard-coded models, setup friction, and heavy agent protocols),
   IX (stdlib helper, zero SDK or API deps),
   X (private single-user, off-by-default one-time opt-in per host/vendor/partner, fail-closed invalid config, passive route disclosure),
   and Amendment 2 (stronger, honest one-way door stress-tests).
2. **Violates:** none (anchored to Constitution Amendment 8, with Spec 011 aligned directly).
   Checked against all eleven Articles and Banned patterns.
   Cross-host and partner-hosted egress stay off by default until confirmed once by the person and persisted locally;
   a malformed or unreadable `council.json` fails closed to current-host only;
   bridged calls protect the workspace without relying on prompt wording (`--tools ""` tool-disabled read-only on `claude`;
   unmounted-workspace `--sandbox` isolation in an empty temp `cwd` on `agy`, verified live 2026-12-09);
   no recurring prompts, no telemetry, no countdown discarding the person's work.
3. **Subtracts:** removes hard-coded model aliases from `calm-council`,
   removes the false "refuse if single-family" gate,
   and declines ACP adapters, MCP servers, A2A, and paid multi-vendor APIs.
4. **Calm:** silent two-way skip, honest single-family label, passive one-line seating notice,
   graceful fallback on quota or timeout, advisory only, you lock.
