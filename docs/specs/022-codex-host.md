# Spec: Codex as a third host
<!-- filename: 022-codex-host.md -->

**Status:** draft proposal, not locked · **Date:** 2026-12-30 · **Scope:** suite-wide (amends [`016-host-neutral-calm.md`](./016-host-neutral-calm.md) and [`017-dynamic-council-bridge.md`](./017-dynamic-council-bridge.md))

Let calm run under Codex as it does under Claude Code and `agy`,
and let the council seat a GPT model when the person opts in.

## Why

Spec 016 left Codex out for one reason: nobody here used it yet.
It's now in daily use, so that reason no longer holds.
Amendment 8 already allows this, since it supports "real hosts in daily use",
though its text names only two hosts "today".

A third model family also helps the council.
Errors are more alike within one provider than across providers (Spec 017),
and when one family runs out of allowance, two are still left.

## What already works, with no change to calm

Checked on 2026-12-30 with Codex 0.180.0:

- Codex reads `AGENTS.md`, and reads `CLAUDE.md` where one setting allows it.
- It finds the suite's skills when they're linked into `~/.agents/skills`.
- `privacy-guard.py` stops a push on input in the shape Codex's docs describe, because it matches Claude Code's.

Codex skips every hook until the person trusts it in `/hooks`.
The guard hasn't yet been seen stopping a push inside a live Codex session.

## What would change

- **R1.** Spec 016 shall name Codex as a target host,
  and `ONBOARDING.md` and `ADOPTING.md` shall say how to link the skills, wire the hooks and trust them.
- **R2.** WHEN `calm-check.py` runs after a Codex edit,
  it shall read the file paths from the patch, since Codex sends edits as `apply_patch`.
- **R3.** `seat.py` shall accept `codex` as a current host and as a bridged one,
  with vendor `openai` and family `gpt`, off by default.
- **R4.** WHEN Codex is installed and hasn't been asked about,
  the council shall ask one question once, as Spec 017 R4 does, and save the answer.
  An earlier yes to two hosts shall not count as a yes to the third.
- **R5.** `seat.py` shall read models from `codex debug models` at run time,
  taking only listed ones, and shall choose the tier by the effort setting. No model names in the skill.
- **R6.** A bridged seat shall run as
  `codex exec --ephemeral --ignore-user-config --skip-git-repo-check -s read-only -C <empty folder> --json -o <file> -`,
  with the prompt on stdin.
- **R7.** The fallback order in Spec 017 shall extend to three hosts:
  the same host, then the other opted-in hosts in the person's preferred order, then partner models.

## The cost to weigh

A Claude seat runs with no tools at all.
A Codex seat can't, as far as we found.
With its shell, apps and plugins switched off, it still listed a code runner, web search, image tools and patching.
The read-only sandbox is there to stop it changing files.
It isn't known to stop it reading files outside the empty folder, or searching the web with words from the brief.

So a GPT seat would be a little less private than a Claude one, and closer to an `agy` one.
The opt-in question would say so.

## Not this

- **Not a general list of hosts.** Three real ones, each in daily use.
- **Not a new Constitution amendment.** Amendment 8's rule stands.
  Its "today" list would gain a name, which is the person's to approve.
- **Not a change for adopters without Codex.** They'd see no question and no difference.

## Open questions

- Is the weaker isolation acceptable for a seat, or should Codex be a host only, and never a bridged seat?
- Can a permission profile block reading outside the empty folder? Worth one test before the lock.
- `codex debug models` is a debugging command and may change. Is falling back to Codex's own default model enough?

## Recommendation

Lock R1 to R3 and R5 to R7 with the host half built first.
Add the bridged seat only if the reading test passes.

## Constitution Check

1. **Serves:** VIII (real hosts only, through shared open standards), IX (stdlib, no new dependency),
   X (off by default, one plain question, the weaker isolation said openly).
2. **Violates:** none found by the drafter, with one risk under X: a seat that may read beyond its folder.
   The steward's report is still to come, just before the lock.
3. **Subtracts:** adds no adapter layer; reuses the guard, the skills folder and the council's existing order.
4. **Calm:** one question, once; silent where Codex isn't installed; one fallback line, as now.
