---
name: calm-council
description: >-
  Convene a calm council: spawn independent advisor personas (Subtractor, Contrarian,
  First-principles, ND/User, Executor) seated by capability tier across available model families,
  cross-review anonymously on cited evidence, then return a glanceable synthesis with blind spots
  and a verify-queue. Advisory only: it recommends, you lock. Use for research, spec, or spike
  decisions and one-way-door choices, or when the user says "council this", "debate this",
  "stress-test this decision", "get me a second opinion", or "what would the council say".
---

# Calm council

A board of advisors for a hard decision. A single model answering from its weights is fluent,
confident, and opaque: one voice, no friction. The council replaces that with several independent
advisors in separate contexts, each carrying a distinct lens, made to argue on evidence before they
agree. You keep the judgement; the council makes the trade-offs visible.

Governed by [`011-calm-council.md`](../../../docs/specs/011-calm-council.md) and
[`017-dynamic-council-bridge.md`](../../../docs/specs/017-dynamic-council-bridge.md) (locked).

## When to use it

- One-way-door decisions (Build Gate): new surface, something the suite inherits, hard to reverse.
- A spec fork, a spike's direction, a tech or dependency choice, an architecture split.
- Any time you'd otherwise take a model's first confident answer on faith.

Not for two-way, reversible calls: just do those. The council is a tax; spend it where the door only
opens once.

## The lenses and capability tiers

Tune the set to the question; five is the default, drop to three for a smaller call. Seats are mapped
by capability tier rather than hard-coded model names:

1. **The Subtractor** (`light`, or `standard` on high-stakes calls): runs the Subtraction Ladder.
   Does this need to exist at all? Can it reuse what's here or stdlib? Names what not to do.
2. **The Contrarian** (`heavy`): steelmans the opposite of the obvious answer. Where does the leading
   option bite back? What breaks in a year? Makes the winner earn it.
3. **The First-principles thinker** (`heavy`): strips the question to the real requirement beneath the
   proposed solution and rebuilds from the need.
4. **The ND / User lens** (`light`, or `standard` on high-stakes calls): judges by lived use,
   cognitive load, one-thing-at-a-time, calm states, and yes-tax. Guards the person.
5. **The Executor** (`standard`): the smallest thing that ships and proves it. Finds the two-way-door
   path and the cheapest test that turns opinion into evidence.

A **Chair** (`heavy`, the invoking session) synthesises; it does not vote.

## Dynamic seating (no hard-coded models)

- **Strong models first, cross-family preferred.** Never put a weak model on a `heavy` seat just to
  tick a diversity box. Spread seats across distinct model families whenever strong models from two
  or more families are available.
- **In-host by default.** Use the current host's native subagent tiers or aliases. When only one
  model family is available (or cross-host is disabled), run anyway and label the synthesis plainly:
  `single-family, framing diversity only`.
- **Opt-in cross-host seating.** Cross-host and cross-vendor calls stay off until enabled once in
  `~/.config/calm/council.json` (never committed to git), naming `allow_cross_host`, `allow_vendors`,
  and `allow_families`. Use [`scripts/seat.py`](./scripts/seat.py) to plan and dispatch bridged seats
  via `-p --output-format json` (`--tools ""` on `claude`; unmounted-workspace `--sandbox` in an
  empty temp `cwd` on `agy`).
- **Routing honesty.** Calling `claude -p` routes directly to Anthropic; Claude models served inside
  `agy` route through Google's infrastructure (subject to the Google account's consumer vs Workspace
  telemetry terms), so partner-hosted models require both `google` and `anthropic` in `allow_vendors`.
- **Graceful fallback.** On quota (HTTP 429), unknown model ID, or per-seat timeout (default 90s),
  `seat.py` falls back to the next eligible strong model or in-host tier and records it. If a seat
  still fails, the Chair proceeds while at least three returned and names the missing lens.

## How it runs

1. **Frame** the decision in one neutral line: the question, real options, constraints, and what
   "right" looks like. If any is missing, ask the person first (reqs before research).
2. **Convene** in parallel in independent contexts (no cross-talk yet), using native subagents and
   any opted-in bridged seats via `scripts/seat.py`.
3. **Ground, don't assert:** every persona cites a source or flags the claim for the verify-queue.
   Confidence plus source, never flat certainty.
4. **Anonymised cross-review:** give each persona the others' takes with names and roles stripped,
   and ask what they would change. A persona moves only on cited evidence and names it; another take
   sounding surer moves nothing. Holding against the room is allowed.
5. **Chair synthesis:** read the debate (never average votes) and return the glanceable output below.

Each persona returns at most 150 words in Round 1 and 100 words in Round 2.

## Output (glanceable, calm)

- **The decision:** the question, restated in one line.
- **Seating:** one passive line naming every host, model, and family that ran (plus any fallback, or
  `single-family, framing diversity only` when one family ran).
- **The lenses:** one line each: where every advisor landed.
- **Where they agreed and clashed:** the real fault line, not a tally. Flag easy consensus as a risk.
- **Blind spots:** what the room nearly missed.
- **Recommendation:** the Chair's honest read, with confidence and why.
- **Verify-queue:** unverified claims to check before locking.
- **You lock:** state plainly that this is advice and the decision is the person's. No yes-closer.

## Guardrails (non-negotiable)

- **Advisory only:** recommends; never executes, files, or decides (Amendment 3, Article VII).
- **No false certainty:** confidence is stated and sourced; disagreement is reported, not smoothed.
- **No cheerleading, no yes-closers:** state what's true, then stop.
- **Private by construction:** off-by-default cross-host/vendor opt-in, passive disclosure, no
  aggregators or paid APIs, no telemetry (Article X).

---

Canonical in `.agents/skills/calm-council` (bridged via `.claude/skills`). Reachable globally from
`~/.local/share/calm/live/.agents/skills`. Refresh after pushing to `main`:
`git -C ~/.local/share/calm/live fetch origin` then `git -C ~/.local/share/calm/live reset --hard origin/main`
