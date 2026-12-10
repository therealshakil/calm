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
- **First-run confirmation (once per situation).** Run `scripts/seat.py plan --current-host <claude|agy>`
  before convening. If `prompt_needed` is non-null (`both_clis` when both `claude` and `agy` are
  installed, or `agy_partner` when only `agy` is installed), ask that one neutral question and save
  the answer via `scripts/seat.py configure --situation <id> --enable <yes|no>`. Never ask twice for
  the same situation; if only `claude` is installed, ask nothing.
- **Fail-closed config.** If `~/.config/calm/council.json` exists but is malformed or unreadable,
  `seat.py` fails closed to current-host only and reports `config_error` for the seating line.
- **Routing honesty.** When both CLIs are installed, direct `claude -p` (Anthropic) precedes `agy`
  partner Claude. Partner Claude models inside `agy` route through Google's infrastructure (subject
  to consumer vs Workspace telemetry terms), require explicit opt-in (`allow_partner_models: true`),
  and are labelled `claude via agy/Google` on the seating line.
- **Graceful fallback cascade.** On quota (HTTP 429 / usage limit), access error (403/404), unknown
  model, or deleted CLI, `seat.py` cascades without mutating `council.json`: same CLI → other
  opted-in CLI's native family → opted-in partner models → current host's native subagents. If all
  seats land on one family, label it `single-family, framing diversity only`. Drop a seat only if
  every option fails or times out (default 90s), keeping the three-seat floor and naming the lens.

## How it runs

1. **Frame** the decision in one neutral line: the question, real options, constraints, and what
   "right" looks like. If any is missing, ask the person first (reqs before research).
2. **Plan and convene** via `scripts/seat.py plan --current-host <claude|agy>`, handling any one-time
   `prompt_needed` first, then spawn advisors in parallel in independent contexts (native subagents
   plus opted-in bridged seats via `scripts/seat.py invoke`).
3. **Ground, don't assert:** every persona cites a source or flags the claim for the verify-queue.
   Confidence plus source, never flat certainty.
4. **Anonymised cross-review:** give each persona the others' takes with names and roles stripped,
   and ask what they would change. A persona moves only on cited evidence and names it; another take
   sounding surer moves nothing. Holding against the room is allowed.
5. **Chair synthesis:** read the debate (never average votes) and return the glanceable output below.

Each persona returns at most 150 words in Round 1 and 100 words in Round 2.

## Output (glanceable, calm)

- **The decision:** the question, restated in one line.
- **Seating:** one passive line naming every host, model, route, and family that ran (plus any
  fallback, missing-CLI notice, config error, or `single-family, framing diversity only`).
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
- **Private by construction:** off-by-default one-time opt-in, fail-closed invalid config, passive
  route disclosure, no aggregators or paid APIs, no telemetry (Article X).

---

Canonical in `.agents/skills/calm-council` (bridged via `.claude/skills`). Reachable globally from
`~/.local/share/calm/live/.agents/skills`. Refresh after pushing to `main`:
`git -C ~/.local/share/calm/live fetch origin` then `git -C ~/.local/share/calm/live reset --hard origin/main`
