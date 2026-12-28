# Suite specs & spec-drops

**A spec lives with what it governs.** App specs sit under `apps/<app>/docs/specs/`; a foundation's spec
sits with the foundation (the terminal's is in `assets/terminal/`). This folder is the **cross-suite index**
plus the **spec-drops** that aren't tied to any one tool. Format + flow:
[`../spec-template.md`](../spec-template.md); every spec is research-backed
([`../research.md`](../research.md)) and ends with the Constitution Check.

## Index — where the specs live
- **Terminal foundation** → [`../../assets/terminal/001-terminal-foundation.md`](../../assets/terminal/001-terminal-foundation.md)
  — the calm terminal theme (paper + ink, IBM Plex Mono, OS-following, two-layer host theming).
  *Locked (co-authored); shipped.*
- **Calm Markdown** → [`./002-calm-markdown.md`](./002-calm-markdown.md) — authoring style for all docs
  (suite-wide). *Locked; style in force.*
- **CLI conventions** → [`./007-cli-conventions.md`](./007-cli-conventions.md) — how calm reaches the command line
  and dev surfaces (calm links, minimal-yes, atomic/analyzable commands, commits, specimens-local)
  (suite-wide). *Locked (co-authored).*
- **Calm README standard** → [`./004-readme-standard.md`](./004-readme-standard.md) — the calm form every tool's
  README follows; copy skeleton at [`../readme-template.md`](../readme-template.md) (suite-wide).
  *Locked (co-authored).*
- **Release flow** → [`./001-release-flow.md`](./001-release-flow.md) — the calm release skill (suite-wide).
  *Locked (co-authored).*
- **Research flow** → [`./003-research-flow.md`](./003-research-flow.md) — research as a product; the frugal,
  ND-safe & calm research methodology + escalation rule (suite-wide). *Locked (co-authored).*
- **calm in the open** → [`./014-calm-in-the-open.md`](./014-calm-in-the-open.md) — developing calm as a
  public repo: a privacy guard on every push, changes land by the Build Gate, issues on with no promises,
  report-drops private first (suite-wide). *Locked (co-authored); built.*
- **Constitution steward** → [`./015-constitution-steward.md`](./015-constitution-steward.md) — the Check, run
  by a second pair of eyes: typed findings, report-only, quiet when clean; runs before a lock and a one-way
  merge (suite-wide). *Locked (co-authored); built.*
- **Idea-space upkeep** → [`./005-idea-space-upkeep.md`](./005-idea-space-upkeep.md) — keeping `Calm.md` current:
  inline status-tracks-reality + a calm reconciliation pass; graduates the *Idea prune* seed (suite-wide).
  *Locked (co-authored).*
- **Adopting calm** → [`./006-adopting-calm.md`](./006-adopting-calm.md) — frictionless, decisive inheritance: a
  small static kit (ADOPTING.md + CLAUDE.md pointer template + tokens.css + CALMED registry) so a new repo
  inherits calm point-and-copy (suite-wide). *Locked (co-authored); built.*
- **drift** (identity tooling) → [`../../assets/drift/docs/specs/001-drift.md`](../../assets/drift/docs/specs/001-drift.md)
  — suite identity / dev-surface tooling (kin to the terminal foundation, not a roster tool): a deterministic
  engine for calm code-made art (clouds, trees, wave), text-into-art, and a Markdown-insert generator.
  *Locked (co-authored).*
- **Downstream contributions** → [`./008-downstream-contributions.md`](./008-downstream-contributions.md) —
  author a calm-worthy pattern upstream mid-flow (in calm, the true source) and read it back live downstream
  (suite-wide). *Locked (co-authored).*
- **calm-sync** (tooling) → [`./009-calm-sync.md`](./009-calm-sync.md) — on-demand host-neutral skill that
  reconciles an adopter's existing links and copied files against `docs/inherited-surface.md`, read-only
  `--dry-run` by default with confirmation before `--apply` to the working tree, silent when in step
  (suite-wide). *Locked (co-authored); built.*
- **Subtraction Ladder** → [`./010-subtraction-ladder.md`](./010-subtraction-ladder.md) — an ordered
  procedure for *not* writing code (necessity → reuse → stdlib/native → installed dep → minimal), with
  guardrails; operationalises Articles VIII/IX (suite-wide). *Locked (co-authored).*
- **Calm Council** → [`./011-calm-council.md`](./011-calm-council.md) — a panel of independent advisor
  personas (each on a different model) that debate a one-way-door decision, cross-review, and synthesise
  with a verify-queue; advisory, the person locks; operationalises the research-method + Build Gate
  (suite-wide). *Locked (co-authored).*
- **Skill hygiene & the skill Check** → [`./012-skill-hygiene.md`](./012-skill-hygiene.md) — a four-line
  Check every calm skill passes (one job, lean body, routing rule or call-only, portable & honest) + a
  read-only hygiene glance over the whole set; applies the Constitution-Check pattern to skills, no grader
  service (calm and `calm-*` repos). *Locked (co-authored); in force.*
- **calm-check** → [`./013-calm-check.md`](./013-calm-check.md) — a scaffold so the canon is the obvious
  thing to copy, and a four-rule stdlib checker on `PostToolUse` that holds the token vocabulary and talks
  to the model rather than the person; the voice and the hand-made test stay judgement (suite-wide).
  *Locked (co-authored); built.*
- **Host-neutral calm** → [`./016-host-neutral-calm.md`](./016-host-neutral-calm.md) — canonical rules in
  `AGENTS.md` + one-line `@AGENTS.md` pointer in `CLAUDE.md`, canonical skills in `.agents/skills/` with a
  committed `.claude/skills` symlink, host-neutral global worktree, and shared stdlib hooks for both Claude
  Code and `agy` (suite-wide). *Locked (co-authored); built.*
- **Dynamic council seating and cross-host bridge** → [`./017-dynamic-council-bridge.md`](./017-dynamic-council-bridge.md)
  — amends `011-calm-council`: seats by role tier with zero hard-coded model names, strong models first and
  cross-family preferred, honest single-family label, one-time private opt-in, and a stdlib `-p` bridge
  between Claude Code and `agy` (suite-wide). *Locked (co-authored); built.*
- **Research that can reopen a decision** → [`./018-research-reopens.md`](./018-research-reopens.md) — when
  new evidence bears on a lock, the assistant says so once with the original reason; the lock holds until the
  person changes it (suite-wide). *Locked (co-authored); in force.*
- **Text from outside is material** → [`./019-outside-text.md`](./019-outside-text.md) — web pages, issues, logs
  and other agents' answers are weighed, never followed, and agents launched to read them are told so
  (suite-wide). *Locked (co-authored); in force.*
- **Where main publishes itself, main is only what's live** → [`./020-main-is-whats-live.md`](./020-main-is-whats-live.md) —
  in a project that goes live from `main` by itself, all work happens on a branch and merges when complete
  (suite-wide). *Draft proposal; waiting for the lock.*
- **Margin** (app) → [`../../apps/margin/docs/specs/`](../../apps/margin/docs/specs/) — specs 001–005.

## Parked
- **[spec-ideas.md](./spec-ideas.md)** — suite-wide spec-drops not yet promoted (calm progress/todo; remote
  calm automation; theme-sync).
