# Spec — Research that can reopen a decision
<!-- filename: 018-research-reopens.md — numbered per collection, in introduction order -->

**Status:** draft — proposed by the assistant, not locked · **Date:** 2026-12-14 · **Scope:** suite-wide · **Amends:** [003](./003-research-flow.md)

New evidence can question a locked decision, and a wide comparison can earn more than one researcher.

## Why

A lock protects a settled decision from being argued again for no reason.
It was never meant to protect it from new information.
Our own [research principles](../research/research-principles.md) already say to revisit when the context has changed,
but nothing in the working rules tells the assistant to speak up when it has.

It slipped on 2026-12-14.
Asked to look at a parallel research tool, the assistant turned it down because spec 003 had locked one pass over a fan-out.
It cited the lock, and didn't ask whether the reason behind it still held.

Tested properly, 003's rule is right as a default and too broad as a ban.
Parallel agents are a poor fit for connected reasoning, and a reasonable fit for one shape of work:
many independent items, each asked the same questions.

Advances VII (it recommends, the person decides) and IX (the small path stays the default).

## What it does

**A. Evidence can reopen a lock.**
When something new bears on a locked decision, the assistant says so once, briefly:
what was locked and why, what's new, and whether the reason still holds.
The lock stays in force until the person changes it.

**B. Research gains a wide lane.**
One frugal pass stays the default.
A comparison across independent items may use a few researchers at once, after the person agrees the outline.

- **Happy:** the outline is agreed once, each item is saved as it finishes, and one report comes back.
- **Quiet & empty:** nothing new bears on the lock, so nothing is said. Most research never needs the wide lane.
- **When it fails:** finished items are kept, the gaps are named in the report, and a later run picks up from there.

## Requirements

**Reopening a lock**

- **R1 (Event).** WHEN new evidence bears on a locked decision, the assistant shall state the original reason,
  the new evidence with its source, and whether the reason still holds.
- **R2 (Ubiquitous).** The assistant shall not give a lock, on its own, as the reason to reject an option.
- **R3 (State).** WHILE the person hasn't changed the decision, the assistant shall keep working to the lock.
- **R4 (Unwanted).** IF there is no new evidence, or the person has already weighed it,
  THEN the assistant shall not raise the decision again.

**The wide lane**

- **R5 (Ubiquitous).** Research shall default to one pass.
- **R6 (Optional).** WHERE there are three or more independent items, the same questions apply to each,
  and the decision is worth the extra cost, the assistant may propose the wide lane.
- **R7 (Event).** WHEN proposing it, the assistant shall show the items, the questions and the budget together, for one yes.
  It shall not ask again for each batch.
- **R8 (State).** WHILE the wide lane runs, no more than four researchers shall work at once,
  each writing only its own file.
- **R9 (Ubiquitous).** Every claim shall carry its source and a confidence level.
- **R10 (Unwanted).** IF an answer is uncertain or not found, THEN the report shall say so, never leave it out.
- **R11 (Event).** WHEN the items are in, the lead shall open the sources behind the claims the decision rests on,
  and put the rest of the doubt in the verify-queue.
- **R12 (Unwanted).** IF a run stops early, THEN finished items shall be kept, and a later run shall skip them.

## Not this (non-goals)

- **Not a licence to relitigate.** A change of mood or a surer tone isn't new evidence.
- **Not self-unlocking.** The assistant questions; only the person changes a lock.
- **Not a new skill, script or dependency.** It's a few lines in documents we already have.
- **Not adopting `deep-research-skills`.** We borrow its outline-first shape and its resumable files.
  Its validator checks that fields are present, not that they're true, and its report skips uncertain values.
- **Not for connected questions.** If one answer changes the next question, it stays with one researcher.

## Research

- 2026-12-14 · [*Does new evidence change the one-pass rule?*](../research.md#2026-12-14--does-new-evidence-change-the-one-pass-rule)
- 2026-06-24 · [*When does one frugal pass earn a second?*](../research.md#2026-06-24--when-does-one-frugal-pass-earn-a-second-the-escalation-rule)
  Its three triggers stay as they are. They govern depth; this adds breadth.
- 2026-11-26 · *Adversarial Review* (`research.md`): evidence moves a finding, confidence doesn't. Part A applies that to locks.

The limit of four and the minimum of three items are judgement calls, not measured thresholds.

## How (the plan)

Once locked, four small edits:

- `AGENTS.md`, "How we work": one line for Part A.
- `003-research-flow.md`: the one-pass bullet and the fan-out non-goal point here for the exception.
- `research-method.md`: one line naming the wide lane.
- `research/_template.md`: an optional items-by-questions table, with source and confidence.

## Open questions

- **Lock both parts now, or try Part B first?**
  Part A answers something that has already happened.
  Part B has no lived need behind it yet, only a good argument.
  Lean: lock A, and run B once as a labelled spike on a real comparison before locking it.

## Tasks

- [ ] Add the reopening line to `AGENTS.md` (R1–R4).
- [ ] Spike the wide lane on one real comparison, noting cost and what the lead had to correct (R5–R12).
- [ ] If the spike holds, amend 003, `research-method.md` and the template (R5–R12).

## Constitution Check

1. **Serves:** VII (evidence is offered, the person decides), IX (one pass stays the default),
   and the research-driven working principle, which says we revise as we learn.
2. **Violates:** none found by the author. The wide lane costs more tokens, so R6 and R7 bound it.
   The steward still has to read this before a lock.
3. **Subtracts:** a blanket rule standing in for a reason, and repeated approvals in a wide run. It adds no tool.
4. **Calm:** raised once, never nagged; quiet when nothing has changed; a stopped run keeps its work.
