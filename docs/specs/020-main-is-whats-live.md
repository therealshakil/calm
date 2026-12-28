# Spec — Where main publishes itself, main is only what's live
<!-- filename: 020-main-is-whats-live.md — numbered per collection, in introduction order -->

**Status:** draft proposal, waiting for the maintainer's lock · **Date:** 2026-12-28 · **Scope:** suite-wide (method)

In a project that goes live from `main` by itself, all work happens on a branch, and is merged when it's complete.

## Why

calm lets small, reversible changes go straight to `main` ([014](./014-calm-in-the-open.md), R6).
That works while a person starts every release, because someone looks before anything goes out.

A downstream site changed that.
A timer now builds it from its project folder every few hours, and publishes what it finds.
Its first version would have published anything half-done in that folder along with the day's new page.
The checks would have passed, because they catch what's broken, not what's unfinished.

[007](./007-cli-conventions.md) already says `main` must never carry half-done work.
It doesn't say what to do when nobody is there at the moment of publishing.

Advances VII (nothing goes out that the person didn't mean to send) and II (a job can run at night without being watched).

## What it does

- **Happy:** work sits on a branch for as long as it needs. The timer keeps publishing from `main`, and neither waits for the other.
- **Quiet & empty:** a project that only goes live when someone starts it changes nothing.
- **When it fails:** if the folder isn't as it should be, nothing is published. What was waiting stays waiting,
  and the reason is there when the person looks.

## Requirements

- **R1 (Optional).** WHERE a project goes live from `main` without a person starting it, all work shall happen on a branch,
  two-way changes included. A timer counts, and so does a host that deploys every push.
- **R2 (Event).** WHEN a branch is complete, it shall be merged and deleted. Complete means `main` has been merged into it,
  every check passes there, and the person has agreed to whatever needed their word.
- **R3 (Ubiquitous).** What lands on `main` shall be the same files that were checked on the branch.
- **R4 (State).** WHILE a job publishes from a folder on disk, that folder shall stay on `main`,
  and each branch shall have its own working copy (`git worktree`).
- **R5 (Unwanted).** IF that folder is off `main` or holds uncommitted work, THEN the job shall publish nothing,
  keep what was waiting, and record why.
- **R6 (Optional).** WHERE the person has agreed that a kind of content may go live without them, such as pages a job adds,
  that content may be committed to `main` directly, in the step that publishes it.
  This is the one exception to 007's rule that nothing reaches `main` until the person locks.

## Not this (non-goals)

- **Not for every project.** Where a person starts each release, the Build Gate still decides what needs a branch.
- **Not a change to calm's own `main`.** See Open questions.
- **No long-lived branches,** no `develop`, no release branches, no required pull requests.
- **No shared tool.** Each project holds to it in whatever small way suits it.

## Research

- 2026-12-28 · *When does `main` need to be only what's live?* ([`research.md`](../research.md)): the case that raised it,
  and the argument against branches for very small teams.
- 2026-06-28 · *Calm/ND commit convention + branch-squash strategy* (`research.md`): branches hold the piecemeal work.

## How (the plan)

One line in `AGENTS.md`, "How we work", after "Always autopush":

> **Where `main` publishes itself, `main` is only what's live.** If a timer or a host puts `main` out without a person
> starting it, all work goes on a branch, small fixes included, and merges when it's complete. Only content the person
> has agreed can go live without them is committed to `main` directly. A folder that a job publishes from stays on
> `main`, and each branch gets its own worktree; if that folder isn't clean, the job publishes nothing and says why.
> Full: `docs/specs/020-main-is-whats-live.md`.

014's R6 and 007's Commits section each get a pointer here, because this narrows both for these projects:
014 lets two-way changes go straight to `main`, and 007 lets single-concern ones, once locked.

The downstream site holds to it with a nine-line `pre-commit` hook, and a check in its publishing script.
That's an example to copy, not something calm ships.

## Open questions

- **Should calm itself follow this?** The draft says no.
  014 let small changes go straight to `main` to avoid ceremony for one maintainer.
  Nothing publishes calm on a timer, and the live copy on a maintainer's machine moves only when someone moves it.
  A small fix there is already finished when it's committed, so the reason still holds.
  The case for yes: adopters can follow `origin/main`, so every push to it is already public.

## Tasks

- [x] Steward review before the lock (2026-12-28): no breakages. Its findings limited R6 to content the person has agreed to,
  named what this narrows in 007, and put R5 and R6 into the line.
- [ ] Locked by the person.
- [ ] Add the line to `AGENTS.md` (R1–R6), and the pointers to 014's R6 and 007's Commits section.
- [ ] Merge, delete the branch, move the live copy forward.

## Constitution Check

1. **Serves:** VII (nothing goes out unmeant), II (a job can run unwatched), and the "`main` = live" convention in 007.
2. **Violates:** none found. R6 lets some content go out unseen, and stays within VII because the person agreed to that
   kind of content first. No dependency, hook or script in calm. It touches no app, so no Budgets apply.
   It would change `AGENTS.md`, which adopters read by reference, so it waits on a branch for the lock.
3. **Subtracts:** nothing removed. It adds one line to `AGENTS.md`, for a case the existing rules assumed away.
   In the project, it takes away remembering to pause a job before starting work.
4. **Calm:** silent when all is well. When it isn't, nothing goes out, nothing is lost, and the reason waits to be read.
