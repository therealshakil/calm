# Spec — The Calm Council
<!-- filename: 011-calm-council.md — numbered per collection, in introduction order -->

**Status:** locked — co-authored with Shakil · **Date:** 2026-07-14 · **Scope:** suite-wide

A convened panel of independent advisor personas, mapped by capability tier and spread across available model families,
each with a distinct lens, that reason a **one-way-door decision** from genuinely diverse angles, cross-review each other
anonymously, and hand back a glanceable synthesis with blind spots and a verify-queue. It is **advisory:
it recommends, the person locks.** Turns "get an honest second opinion before a decision you can't easily
undo" from a good intention into a step you can run and check. Operationalises
[`research-method.md`](../../research-method.md) (verify-first, qualified voice, the human keeps the
judgement) and the Build Gate ([`CONSTITUTION.md`](../../CONSTITUTION.md) Amendment 2 — classify before
building), the same way [`010-subtraction-ladder.md`](./010-subtraction-ladder.md) operationalises
"subtract by default".

## Why

A single model answering from its weights is fluent, fast, confident — and opaque. One voice, no
friction; it converges and it flatters. A one-way door (new surface the suite inherits, hard to reverse,
a spec fork, a spike's direction) deserves adversarial friction and *visible* trade-offs before the
person commits. Asking one model to "debate itself" gives diversity of framing, not of judgement:
five personas on one model share its blind spots (~60%+ intra-provider error correlation, arXiv 2506.07962).
Real diversity comes from strong models across distinct families where available, plus real role conflict
and verify-first grounding (amended 2026-12-10 by [`017-dynamic-council-bridge.md`](./017-dynamic-council-bridge.md)).

Provenance: researched 2026-07-14 from the "LLM council / debate skill" pattern (Karpathy's `llm-council`
and its community Claude-skill clones). We take the *council shape* — independent voices → anonymised
peer-review → chair synthesis. We deliberately leave behind (see *Not this*): single-model persona
theatre, unlicensed clone code, a paid multi-vendor API dependency, prompts leaking to third-party
aggregators, and the loud "top 1%" framing — none of which are calm or private.

## What it does

For a one-way-door decision, convene a panel and synthesise:

1. **Frame.** State the decision in one neutral line: the question, the real options, the constraints,
   what "right" looks like. If any is missing, ask the person first (reqs before research).
2. **Convene.** Spawn the personas as subagents **in parallel, in independent contexts** (no cross-talk
   yet), seated by capability tier (strong models first, distinct model families preferred where available;
   see [`017-dynamic-council-bridge.md`](./017-dynamic-council-bridge.md)). Default lenses: **Subtractor · Contrarian ·
   First-principles · ND/User · Executor.** A **Chair** synthesises — it does not vote.
3. **Ground, don't assert.** Every persona cites a source or *flags* the claim for the verify-queue;
   confidence + source, never flat certainty.
4. **Anonymised cross-review.** Each persona sees the others' takes with names stripped and says what it
   would change — the argument, not the author. A persona moves only on cited evidence and names it;
   confidence alone moves nothing (added 2026-11-26, from *Adversarial Review* in `research.md`).
5. **Chair synthesis.** The Chair reads the debate (does not average votes) and returns the glanceable
   output: decision · where each lens landed · the real fault line · blind spots · recommendation with
   confidence · verify-queue · **you lock**.

- **Happy:** the panel surfaces the true trade-off and a grounded recommendation; the person decides.
- **Quiet & empty:** it's a two-way door — skip the council and just decide. The council is a tax, spent
  only where the door opens once.
- **When it fails:** consensus comes too easily → the synthesis flags weak friction as a *risk*, not a
  result (easy agreement on a one-way door is a warning). A persona can't ground a claim → it goes to the
  verify-queue, never into the recommendation as fact.

## The guardrails (never on the chopping block)

- **Advisory only.** The council recommends; it never executes, files, commits, or auto-applies a
  decision. The person locks (Article VII; Amendment 3).
- **No false certainty.** Confidence is stated and sourced; disagreement is reported, not smoothed
  (research-method, qualified voice).
- **Private by construction (amended 2026-12-10 by Spec 017).** Runs on the person's own decision context
  via the host's native subagent tool by default, or via opted-in local cross-host CLIs (`claude` / `agy`)
  and partner models confirmed once on first opportunity and persisted to `~/.config/calm/council.json` —
  no third-party aggregators, no paid multi-vendor APIs, no telemetry (Article X). Every synthesis names the
  hosts, models, and families that ran.
- **No cheerleading, no yes-closers.** State what's true, then stop (`AGENTS.md`).

## Not this (non-goals)

- **No unlabelled single-model theatre (amended 2026-12-10 by Spec 017).** Strong models come first, with
  distinct model families preferred whenever strong models from two or more families are available. When only
  one family can run, the council still runs and labels itself plainly ("single-family, framing diversity only")
  rather than pretending to cross-family judgement diversity.
- **No external / unlicensed clone code, no paid multi-vendor API.** Built on the host's native subagent tool
  plus an optional stdlib `-p` bridge to opted-in local CLIs (Subtraction Ladder rungs 2–4; Amendment 8);
  adds no SDK, daemon, or API key dependency.
- **No auto-decide.** It never acts on its own verdict — no filing, no building, no committing.
- **No scorekeeping.** The answer is the Chair reading the debate, not a vote tally or an "N of 5 agree"
  count.
- **Not for two-way doors.** Reversible calls just get made; spending a panel on them is more surface,
  not less (Article I, VIII).
- **Not a communication style.** Governs a decision procedure, not the register; voice stays in
  [`AGENTS.md`](../../AGENTS.md).

## Requirements

- **R1 (Ubiquitous, amended 2026-12-10 by Spec 017).** For a one-way-door decision, the assistant shall
  convene ≥3 independent persona advisors in fresh contexts, placing strong models on heavy seats first and
  spreading across distinct model families whenever strong models from two or more families are available;
  when only one family runs, the synthesis shall label itself "single-family, framing diversity only."
- **R2 (Event).** WHEN a persona makes a factual or technical claim, it shall cite a source or add the
  claim to the verify-queue; it shall not present an unverified claim as fact.
- **R3 (Ubiquitous).** The council shall be advisory only — it shall not execute, file, commit, or
  auto-apply a decision; the person locks.
- **R4 (Event).** WHEN the panel reaches easy consensus on a one-way door, the synthesis shall flag the
  weak friction as a risk rather than report it as confirmation.
- **R5 (Unwanted).** IF the decision is two-way / reversible, THEN the assistant shall skip the council
  and decide directly.
- **R6 (Ubiquitous, amended 2026-12-10 by Spec 017).** The council shall run on the person's own context
  with no third-party data aggregator, no paid API dependency, and no telemetry (Article X); cross-host
  and partner-model calls stay off by default until confirmed once on first opportunity and saved per host,
  vendor, and family in `~/.config/calm/council.json`, using stdlib-only local CLI invocation (Amendment 8).
- **R7 (State-driven).** WHILE synthesising, the assistant shall return the glanceable format (decision ·
  lenses · fault line · blind spots · recommendation + confidence · verify-queue · you-lock), with no
  cheerleading and no yes-closer.

## How it's inherited

Suite-wide, inherited by reference like the other convention specs. The skill is canonical at
[`.agents/skills/calm-council/SKILL.md`](../../.agents/skills/calm-council/SKILL.md) (bridged via
`.claude/skills`) and reached globally from `~/.local/share/calm/live/.agents/skills` — **one source of
truth**, no divergent copies. Wiring: a pointer from calm's [`AGENTS.md`](../../AGENTS.md) (*How we work*),
the specs [`README.md`](./README.md) index entry, and the adoption-kit reference so a new sibling carries
the council too.

## Decided / open

- **Home & reach (updated 2026-12-10 by Spec 016).** Canonical in the calm repo (`.agents/skills/calm-council`,
  bridged via `.claude/skills`), reachable globally via `~/.local/share/calm/live/.agents/skills`.
- **Default lenses & dynamic seating (amended 2026-12-10 by Spec 017).** Hard-coded model aliases are retired.
  Seats map to capability tiers (`heavy`: Chair, Contrarian, First-principles; `standard`: Executor; `light` or
  `standard`: Subtractor, ND/User) resolved at run time from host tiers/aliases plus optional `~/.config/calm/council.json`.
  See [`017-dynamic-council-bridge.md`](./017-dynamic-council-bridge.md).
- **Constitution grounding (updated 2026-12-10).** Operationalises research-method + Articles VII/X +
  Amendment 3; cross-host local CLI calls are governed by Amendment 8 and Spec 017 (no new Amendment needed).
- **Open (revisit after use).** Whether the anonymised cross-review round stays always-on or becomes
  optional for smaller calls. Default: on.

## Constitution Check

1. **Serves:** the research-method (verify-first, qualified voice, the human keeps the judgement), the
   Build Gate (friction before a one-way door — Amendment 2), Amendment 3 (the person locks), and *loose
   human / strict machine* (the assistant owns the disciplined stress-test).
2. **Violates:** none (anchored to Amendment 8 and Spec 017 for opted-in local cross-host CLIs) —
   advisory, stdlib-only local bridge, no external dep, off-by-default one-time opt-in per host/vendor;
   guardrails protect VII and X.
3. **Subtracts:** builds on the host's native subagent tool and installed local CLIs — no SDK, no paid API,
   no external skill — and leaves behind unlabelled single-model theatre, aggregators, unlicensed code, and
   hard-coded model aliases.
4. **Calm:** honest states specified (happy / two-way-skip / easy-consensus-warning); advisory only; no
   cheerleading, no urgency; governs a decision, not the voice.
