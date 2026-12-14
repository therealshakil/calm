# Spec — Research that can reopen a decision
<!-- filename: 018-research-reopens.md — numbered per collection, in introduction order -->

**Status:** locked — co-authored with the maintainer (2026-12-14); in force · **Date:** 2026-12-14 · **Scope:** suite-wide

When new evidence bears on a locked decision, the assistant says so instead of hiding behind the lock.

## Why

A lock protects a settled decision from being argued again for no reason.
It was never meant to protect it from new information.
Our own [research principles](../research/research-principles.md) already say to revisit when the context has changed,
but nothing in the working rules told the assistant to speak up when it has.

It slipped on 2026-12-14.
Asked to look at a parallel research tool, the assistant turned it down because spec 003 had locked one pass over a fan-out.
It cited the lock, and didn't ask whether the reason behind it still held.

Advances VII (it recommends, the person decides) and the research-driven working principle.

## What it does

When something new bears on a locked decision, the assistant says so once, briefly:
what was locked and why, what's new, and whether the reason still holds.
The lock stays in force until the person changes it.

- **Happy:** the person sees the old reason beside the new evidence, and keeps or changes the decision.
- **Quiet & empty:** nothing new bears on the lock, so nothing is said.
- **When it fails:** if the original reason can't be found, the assistant says that plainly and doesn't invent one.

## Requirements

- **R1 (Event).** WHEN new evidence bears on a locked decision, the assistant shall state the original reason,
  the new evidence with its source, and whether the reason still holds.
- **R2 (Event).** WHEN a lock rules out an option, the assistant shall give the reason behind the lock,
  not only that it is locked.
- **R3 (State).** WHILE the person hasn't changed the decision, the assistant shall keep working to the lock.
- **R4 (Unwanted).** IF there is no new evidence, or the person has already weighed it,
  THEN the assistant shall not raise the decision again.
- **R5 (Unwanted).** IF the original reason can't be found, THEN the assistant shall say so.

## Not this (non-goals)

- **Not a licence to relitigate.** A change of mood or a surer tone isn't new evidence.
- **Not self-unlocking.** The assistant questions; only the person changes a lock.
- **Not a softer Build Gate.** A locked spec is still the gate to building.
- **Not a change to spec 003.** The wide research lane that raised this is parked as a spike in
  [spec-ideas](./spec-ideas.md).

## Research

- 2026-12-14 · *Does new evidence change the one-pass rule?* ([`research.md`](../research.md)): the case that raised it.
- 2026-11-26 · *Adversarial Review* (`research.md`): evidence moves a finding, confidence doesn't. This applies that to locks.
- 2026-06-24 · [*Research principles*](../research/research-principles.md): record the why, and revisit only if context changed.

## How (the plan)

One line in `AGENTS.md`, "How we work". No hook, skill or script.

## Tasks

- [x] Add the line to `AGENTS.md` (R1–R5).
- [x] Steward review before the lock (2026-12-14): no breakages. Its findings split the wide lane out of this spec,
  reworded R2, and corrected the Check.

## Constitution Check

1. **Serves:** VII (evidence is offered, the person decides), and the research-driven working principle,
   which says we revise as we learn.
2. **Violates:** none. Checked against the Articles and Banned patterns by the steward; it touches no app, so no Budgets apply.
3. **Subtracts:** nothing removed. It adds one line to `AGENTS.md`, because the working rules had no trigger for this.
4. **Calm:** raised once, never nagged; quiet when nothing has changed; honest when the old reason is lost.
