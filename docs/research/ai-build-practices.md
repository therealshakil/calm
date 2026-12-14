# AI build practices — agree first, check separately, fan out rarely

**A research product** · 2026-12-14 · suite-wide
*Updates [`industry-convergence.md`](industry-convergence.md) (July). A deliverable in itself; it forces no spec.*

## Question

How do people build software with AI agents now, and what could calm borrow?
Four spec-first tools were compared on the same five questions: GitHub Spec Kit, AWS Kiro, Tessl and OpenSpec.

## Method

This was also the trial of the wide research lane parked in [spec-ideas](../specs/spec-ideas.md).
Four researchers took one tool each, for one round.
The lead then checked the claims that mattered at the source.
The wider picture draws on calm's July report and the December [ai-scout digests](https://github.com/therealshakil/calm-research/tree/main/digests).

We read documentation, command files and release notes. We didn't run any of the tools.

## The short version

- **Agreeing a plan before building is now ordinary.** Three of the four tools are built around it. Tessl moved away.
- **Approval is mostly a habit.** None of the docs we read describes a locked spec that the tool itself enforces.
- **Checks are mostly a model's opinion.** Tests help only where the project has them.
- **A separate checker is still uncommon.** Kiro's task runner was the only clear case among the four.
- **Parallel work needs isolation.** The clearest designs give each task its own branch or checkout.

## Findings

### What happens to the spec

- **Spec Kit** says the spec is the source of truth and code is its output.
  In an October 2025 trial, Böckeler found specs lived only as long as the change request. That's 14 months old, so hold it loosely.
- **OpenSpec** has the clearest answer. Current behaviour lives in one folder and proposed changes in another.
  Archiving offers to merge the change into the main spec. The person can skip that, so specs can still drift.
- **Kiro** keeps requirements, design and tasks in the repo.
  Its docs describe updating requirements and design by hand, or by asking.
- **Tessl** paused its spec framework in November 2025, "to concentrate on our registry functionality".
  It's now a platform for skills, context and scheduled loops.

### Where a person approves

- **Spec Kit** asks the agent to stop before building if a checklist has unticked items. That's an instruction to the agent, not a lock.
- **OpenSpec** invites review before code. Its verify step "won't block archive".
  Its optional lifecycle actions are, in its own words, "agent instructions", not "enforced CI checks".
- **Kiro** has a Review button on each document. The docs don't say approval is required.
- **Tessl** lists policy controls for installing and publishing on its enterprise plan. We found no approval step for a spec.

### How the work is checked

- **Spec Kit**'s `converge` compares code with the spec, plan and tasks, and adds tasks for the gaps.
  It treats ticked boxes as claims: "completion claims are not evidence". A model does the judging.
- **OpenSpec** has a deterministic check on a spec's structure, and an optional model-run check on the code.
  No separate reviewer is described.
- **Kiro**'s task runner uses a separate session that reads the actual diff, "not the LLM's self-report".
  If that review itself fails, the work is marked as passed so nothing is blocked.
- **Tessl** runs skills against tasks with and without the skill, to see whether it helps.

### Parallel work

- **Kiro**'s task runner allows three runs at once, each on its own git branch.
- **OpenSpec** added separate checkouts on 11 December, so parallel agents don't write to the same planning files. It's opt-in.
- **Spec Kit** marks tasks that can run together, and keeps tasks that touch the same files in sequence. We found no isolation.
- **Tessl** runs loops in its cloud. We found no stated limits.

Elsewhere, OpenAI's guide defaults to three subagents and prefers one agent when steps depend on each other.
GitHub's Copilot Fusion post reports gains from mixing models on long terminal tasks, and none over the best single model in multi-turn conversation.

## What this means for calm

Mostly that calm can stay as it is.

- **The human lock is stricter than anything we found here.** Keep it.
- **The steward already covers two common gaps.** It runs in a fresh context, and it never reports a clean result when it couldn't read the work.
- **Living specs are the honest weak spot.** calm asks for specs to be corrected in the same session, and nothing checks that it happened.
  OpenSpec's merge step is the idea to look at if drift is ever felt. It isn't a reason to build anything today.

Leave the rest: several files per feature, command suites, presets, registries and cloud loops.

## How the trial went

**Cost.** The four researchers used about 221,000 tokens, and the Kiro and Tessl source check about 185,000 more.
That's roughly 406,000, not counting the lead's own reading.

**Time.** The slowest researcher took 90 seconds. One after another they'd have taken about four and a half minutes, so running them together saved about three.

**What the lead had to correct or fill in:**

1. **Tessl:** whether the framework was paused was left unresolved. The changelog settles it, in the half the researcher hadn't read.
2. **Kiro:** the separate reviewer session and branch isolation were missed. A claimed limit of ten tasks wasn't on the cited page, so it's left out.
3. **Spec Kit:** what `converge` does was "not found". The command file spells it out. The checklist stop was missed too.
4. **OpenSpec:** specs were described as "kept and updated", but that merge can be skipped.
   Lifecycle actions were offered as an approval pause, but they're only agent instructions.

**What worked.** The shared questions made the files easy to compare, and the researchers named most of their own weak claims.

**What didn't.** They mostly read summaries instead of the pages, and stopped well inside their budget.
The checking cost nearly as much as the research.

**Would one pass have done?** Probably, for four tools. There was no one-pass run to compare with, so that's a judgement.

**Recommendation:** don't amend spec 003. Drop the wide lane unless a much larger comparison turns up.

## Citations

- Spec Kit: [`converge`](https://github.com/github/spec-kit/blob/main/templates/commands/converge.md) ·
  [`implement`](https://github.com/github/spec-kit/blob/main/templates/commands/implement.md) *(both read directly)* ·
  [`spec-driven.md`](https://github.com/github/spec-kit/blob/main/spec-driven.md) *(read by the researcher through a summary)* · v1.5.0, 9 December 2026
- OpenSpec: [workflows](https://github.com/Fission-AI/OpenSpec/blob/main/docs/workflows.md) ·
  [releases](https://github.com/Fission-AI/OpenSpec/releases) *(read directly)* · v2.4.1, 12 December 2026
- Kiro: [specs](https://kiro.dev/docs/specs/) · [feature specs](https://kiro.dev/docs/specs/feature-specs/) ·
  [best practices](https://kiro.dev/docs/specs/best-practices/) · [task runner](https://kiro.dev/docs/crew/features/task-runner/) *(quotes checked by a second agent)*
- Tessl: [home](https://tessl.io/) · [docs index](https://docs.tessl.io/llms.txt) ·
  [CLI changelog](https://docs.tessl.io/changelog-cli.md) *(checked by a second agent)* · [pricing](https://tessl.io/pricing) ·
  [skills and evals](https://tessl.io/blog/skills-are-software-and-they-need-a-lifecycle-introducing-skills-on-tessl/) *(read by the researcher only)*
- Independent: [Böckeler, *Understanding Spec-Driven Development*](https://www.martinfowler.com/articles/exploring-gen-ai/sdd-3-tools.html) (October 2025)
- Parallel work: [OpenAI multi-agent guide](https://developers.openai.com/api/docs/guides/responses-multi-agent) ·
  [GitHub, Copilot Fusion](https://blog.github.com/ai-and-ml/copilot-fusion-1-among-coding-agents-at-one-third-the-cost/)

## Confidence

**Good** on what the tools document. Documentation isn't behaviour, and none of this was tested.

**Low** on whether any of it produces better software. We found no controlled, independent study for these four tools, and the search for one was light.

**Verify before relying on it:** that OpenSpec's verify step runs in the same session as the author (our reading, not stated);
that no tool enforces a lock (we read the main docs, not every page).
