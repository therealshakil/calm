# Spec — Suggesting a change of effort
<!-- filename: 021-effort-suggestions.md — numbered per collection, in introduction order -->

**Status:** draft proposal — waiting on the maintainer; nothing built · **Date:** 2026-12-28 · **Scope:** suite-wide

When the effort level clearly doesn't fit the work, the assistant says so once, and the person decides.

## Why

Both hosts let you choose how hard the model thinks.
Higher effort costs more and often gains little; lower effort is fine until the work turns hard.
Knowing when to switch is one more host setting to remember,
and the Constitution says the assistant carries those.

Advances VII (it recommends, the person decides) and the minimise-tokens principle.

## What it does

The assistant watches for four signs, and speaks only when one shows and the level doesn't already fit.

| Sign | Suggestion |
| --- | --- |
| Two attempts at the same problem failed, and nothing is missing but better reasoning | one level up |
| A one-way decision or an unclear design is about to start | one level up |
| A long, settled, repetitive stretch is about to start, and a check can catch mistakes | one level down |
| The hard part that earned a raise is finished | back to where it was |

It sounds like this:
"This next part is repetitive and the tests cover it. `/effort low` would do; medium is fine too."

- **Happy:** one line at a natural break, with the reason and the exact command. The person switches, or doesn't.
- **Quiet & empty:** the level fits, or no sign shows, so nothing is said.
- **When it fails:** the assistant can't see the level. It says what the work calls for, and doesn't guess the setting.

## Requirements

- **R1 (Event).** WHEN one of the four signs shows and the level doesn't fit, the assistant shall suggest a change
  in one line, with the reason and the host's exact command.
- **R2 (Ubiquitous).** The assistant shall never change the person's session effort itself.
- **R3 (State).** WHILE a task continues, the assistant shall make at most one suggestion for each sign,
  and shall treat no reply as a no.
- **R4 (Event).** WHEN it has a suggestion, the assistant shall hold it for the start of a task or a natural break,
  and shall keep working without waiting for an answer.
- **R5 (Unwanted).** IF a failure comes from missing facts, access or a broken tool,
  THEN the assistant shall say that, and not suggest more effort.
- **R6 (Unwanted).** IF the current level can't be read, THEN the assistant shall say so within the suggestion.
- **R7 (Optional).** WHERE the host splits planning from building, the assistant shall suggest raising the planner first,
  and lowering the builder only for work a check can catch.

## Per host

| | Read the level | Change it |
| --- | --- | --- |
| Claude Code | `CLAUDE_EFFORT` in the shell; seen working, not found in the docs | `/effort`, or `ultrathink` for one hard turn |
| `agy` | no way found yet; saved settings can differ from the session | `/effort`, or the Orchestrator row in `/model` |

## Not this (non-goals)

- **Not automatic.** No hook, script or router changes the level.
- **Not a meter.** No token counts, scores or running commentary on cost.
- **Not model choice.** Which model to use stays with the person.
- **Not a table of best settings.** Those go stale with each model; the four signs don't name one.

## Research

- 2026-12-28 · *When is a change of effort worth suggesting?* ([`research.md`](../research.md)):
  the top level often buys little, a drop can cost real quality, and switching mid-session isn't free.
- The four signs, and "two failed attempts", are our judgement. No source tested them.

## How (the plan)

One line in `AGENTS.md`, "How we work", after "Minimise tokens". Proposed wording:

> **Suggest a change of effort, once.** When the level clearly doesn't fit, say so in one line at a natural break,
> with the reason and the exact command. Up: two failed attempts that better reasoning could fix, or a one-way
> or unclear design ahead. Down: a long, settled stretch that a check covers, or the hard part is done. Never change
> it yourself, never repeat it, and don't wait for an answer.

A hook was considered and left out.
It could read the level, but it can't tell whether the work is hard.

## Tasks

- [ ] The maintainer settles the open question and the signs.
- [ ] Try the wording by hand for a week of ordinary work, before it goes in `AGENTS.md`.
- [ ] Check that `CLAUDE_EFFORT` follows a mid-session `/effort` change (R6).
- [ ] Steward review, then the lock.
- [ ] Add the line to `AGENTS.md` and mark this spec locked in the index.

## Open question

- Should it suggest in both directions, or only downward?
  Proposed: both. Only going down would save tokens but miss the moments when more thought helps.

## Constitution Check

1. **Serves:** VII (recommends, never switches), and the minimise-tokens and host-neutral working principles.
2. **Violates:** none found by the drafter; the steward hasn't reviewed it yet.
   The nearest risk is the ban on nags, which R3 and R4 are there to hold.
3. **Subtracts:** one host setting to keep in mind. It adds one line to `AGENTS.md`, and no code.
4. **Calm:** one line, no urgency, quiet when the level fits, honest when it can't see the level.
