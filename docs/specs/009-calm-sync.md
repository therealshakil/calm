# Spec — calm-sync (keep adopters in step)
<!-- filename: 009-calm-sync.md — numbered per collection, in introduction order -->

**Status:** draft (refreshed 2026-12-11, to lock) · **Date:** 2026-06-30, redrafted 2026-12-11 · **Scope:** suite-wide (tooling)

An on-demand, host-neutral skill that checks an adopter's existing inherited surface against upstream,
and writes safe reconciliations to the local working tree for the person to review and commit.

## Why

calm inherits mostly by reference.
An adopter's pointer (`AGENTS.md`, or a legacy `CLAUDE.md`) names upstream's governing files and reads them live,
so content edits inside un-renamed linked files reach adopters without sync.
Amendment 5 reached downstream adopters the moment it landed.

Two kinds of residue still drift,
and reference cannot repair them.
A pointer link breaks when upstream renames, moves, or removes a governing file
(seen in `reverie` when `007-cli-conventions.md` was renamed).
A copied file (such as `tokens.css`) goes stale when upstream updates it.

calm-sync handles only that residue.
It serves Article IX (frugal, acts rarely),
Article VII (writes locally, never commits or merges),
Article VI (silent when in step, no nag),
Article VIII (subtracts hand-diffing and bot noise),
and the loose-human / strict-machine working principle.
Grounded in [research.md](../research.md#2026-06-28--renovate-for-calm--keep-adopters-in-step-calm-sync) (2026-06-28),
updated for Amendments 7 and 8,
and scoped via the 2026-12-11 calm council (Option A).

## What it does

- **Happy (drift found):** invoked on demand against an adopter repo via `/calm-sync` or plain words,
  from either Claude Code or `agy`.
  It checks only the upstream links the adopter's pointer already holds
  and any manifest-listed files the adopter copied.
  If a linked upstream file moved or was renamed,
  it rewrites the pointer link to the new path.
  If an unmarked copied file matches an older upstream revision,
  it refreshes the local copy.
  It writes changes to the working tree only,
  prints one glanceable summary of what changed upstream and why,
  and stops for the person to review and commit.
- **Quiet and empty (in step):** nothing on the adopter's watched surface differs.
  It writes nothing,
  reports "In step." in one line,
  and stops.
  Content-only upstream edits in un-renamed linked files,
  uncopied files,
  and manifest files the adopter never listed (including unchosen layers under Amendment 7)
  are non-events.
- **When it fails:** if upstream cannot be reached,
  a linked file was removed rather than renamed,
  a copied file carries unmarked local hand-edits,
  or a rename is ambiguous,
  it reports the drift honestly and leaves all files untouched.
  It never force-writes and never guesses.

## Requirements

Suite tooling, one-way door, so a full testable contract.
R1 through R6 set the core loop, R7 through R11 set the calm states and safety bounds,
and R12 through R13 set consistency and host parity.

- **R1 (Event).** WHEN invoked on an adopter repo (via `/calm-sync` or plain words),
  the system shall compare the upstream links already present in the adopter's pointer
  (`AGENTS.md`, or `CLAUDE.md` when no `AGENTS.md` pointer exists)
  and any manifest-listed copied files present in the adopter
  against upstream's canonical manifest.
- **R2 (Unwanted).** IF an upstream file already linked by the adopter's pointer has been renamed or moved in upstream git history,
  THEN the system shall rewrite that pointer link to the new path;
  IF it was removed,
  THEN the system shall leave the file untouched and flag the removal.
- **R3 (Unwanted).** IF a manifest-listed copied file present in the adopter (such as `tokens.css`) has drifted from upstream,
  matches a historical upstream revision of that file,
  and carries no `calm-sync: ours` marker,
  THEN the system shall refresh the local copy to match upstream.
- **R4 (Ubiquitous).** The system shall write all changes to the adopter's local working tree only;
  it shall never commit, push, open a PR, or merge (Article VII).
- **R5 (Ubiquitous).** On any write or reported drift,
  the system shall produce one glanceable summary stating what changed upstream and why (commit or Amendment),
  so the person reviews with context rather than a blind diff.
- **R6 (Ubiquitous).** The watched surface shall be defined by one canonical Markdown table upstream
  (`docs/inherited-surface.md`, columns `path | role | note`, roles `link`, `copy`, `kit`),
  serving as both watch-list and documentation.
- **R7 (State).** WHILE nothing on the adopter's watched surface differs,
  the system shall write nothing and report "In step." in one line (Articles VI, IX).
- **R8 (State).** WHILE a copied file carries an in-file `calm-sync: ours` marker
  (for example, `calm-sync: ours: <reason>`),
  the system shall treat the local copy as canonical and never overwrite it.
  Files an adopter does not copy,
  and manifest files an adopter does not list
  (including unchosen layers under Amendment 7 or newly added upstream files),
  are self-exempting and never flagged as drift.
- **R9 (Event).** WHEN an upstream change is content-only inside an already-linked, un-renamed file,
  the system shall treat it as a non-event and stay silent (Article IX).
- **R10 (Ubiquitous).** The system shall run on demand only (never on a schedule, hook, or bot)
  and shall never emit notifications or backlog-debt framing (Articles IV, VI).
- **R11 (Unwanted).** IF upstream cannot be reached,
  a copied file contains unmarked local edits (content not present in upstream git history),
  or a divergence cannot be safely reconciled,
  THEN the system shall report the drift honestly and leave all files untouched,
  never guessing or force-writing.
- **R12 (Ubiquitous).** `ADOPTING.md` shall stay consistent with `docs/inherited-surface.md`:
  when checking upstream,
  the system shall flag any inherited-surface path listed in `ADOPTING.md` that the manifest omits,
  or listed in the manifest that `ADOPTING.md` omits.
- **R13 (Ubiquitous).** The skill shall live at `.agents/skills/calm-sync/SKILL.md`
  (host-neutral for Claude Code and `agy` per Amendment 8 and Spec 016),
  leave legacy `CLAUDE.md`-only adopters unmigrated when their links resolve,
  pass the four-line skill Check (Spec 012) with a lean routing-rule description supporting both `/calm-sync` and plain-word triggers,
  and add zero runtime dependencies beyond Python stdlib and `git`.

## Not this (non-goals)

- **Not a scheduled bot, hook, or PR opener.** On-demand pull, local working tree only.
- **Not a missing-file nudger.** Does not flag newly added upstream manifest files as missing in adopters
  (Option A, settled after the 2026-12-11 council; adding report-only missing-file notices later stays a two-way door if real drift proves the need).
- **Not a host migrator.** Does not convert legacy `CLAUDE.md`-only pointers to `AGENTS.md`
  (honours [ADOPTING.md](../../ADOPTING.md) and [016-host-neutral-calm.md](./016-host-neutral-calm.md) R10).
- **Not a compliance auditor.** Reconciles links and copies on the inherited surface;
  does not judge whether an adopter's own UI or code satisfies an Article.
- **Not push-from-upstream.** calm never reaches into adopters,
  and adopters keep zero calm-sync machinery.
- **Silent on off-surface churn.** Ignores `docs/research.md`, private notes, internal app specs, and hook scripts.

## Research

- [Renovate for calm: keep adopters in step](../research.md#2026-06-28--renovate-for-calm--keep-adopters-in-step-calm-sync) (2026-06-28):
  inherit by reference, pointer-link drift, single manifest, recommend-never-merge, silent when clean.
- [ADOPTING.md](../../ADOPTING.md), [CALMED.md](../../CALMED.md), and Amendments 7 and 8 in [CONSTITUTION.md](../../CONSTITUTION.md):
  two adopter kinds and host-neutral pointers (`AGENTS.md` plus `@AGENTS.md` in `CLAUDE.md`).
- [012-skill-hygiene.md](./012-skill-hygiene.md) and [016-host-neutral-calm.md](./016-host-neutral-calm.md):
  the four-line skill Check and host-neutral skill layout.
- 2026-12-11 Calm Council (five seats across Claude and Gemini):
  converged on Option A to avoid unowned backlog notices (Article IV) and template mismatches against `ADOPTING.md` §1a vs §3.

## How (the plan)

- **Ownership and form:** canonical skill at `.agents/skills/calm-sync/SKILL.md`
  (bridged to Claude Code via `.claude/skills`, reachable globally from `~/.local/share/calm/live/.agents/skills/calm-sync` per [ONBOARDING.md](../../ONBOARDING.md)).
  Dev-surface tooling like `calm-council` and `constitution-steward`,
  not a suite roster app,
  so Amendment 1's roster entry gate does not apply.
- **Invocation:** lean routing-rule frontmatter description (no `disable-model-invocation`),
  so both `/calm-sync` and plain words ("sync this repo with calm", "calm-sync") trigger it across Claude Code and `agy` (R13, Spec 012 R3).
- **Manifest:** `docs/inherited-surface.md`, a calm-Markdown table with columns `path | role | note`:
  - `link`: `CONSTITUTION.md`, `AGENTS.md`, `docs/identity.md`, `docs/calm-language.md`, `docs/research-method.md`, `docs/spec-template.md`, `docs/readme-template.md`, `docs/specs/002-calm-markdown.md`, `docs/specs/004-readme-standard.md`, `docs/specs/007-cli-conventions.md`, `docs/specs/008-downstream-contributions.md`
    (upstream `CLAUDE.md` still resolves as `@AGENTS.md`, so legacy pointers linking `CLAUDE.md` stay valid).
  - `copy`: `tokens.css`.
  - `kit`: `ADOPTING.md`, `CALMED.md`.
- **Deterministic script (Amendment 4, frugal):** `.agents/skills/calm-sync/scripts/sync.py` (Python stdlib + `git -C`),
  running near-zero tokens for all mechanical work:
  - resolves upstream from `--upstream <path>`, `~/.local/share/calm/live`, or the skill's own repo root (offline-capable);
  - parses `docs/inherited-surface.md` and verifies R12 against `ADOPTING.md`;
  - reads the adopter's `AGENTS.md` (or `CLAUDE.md` if no `AGENTS.md` pointer exists),
    extracts referenced upstream paths,
    checks each against upstream HEAD,
    and traces missing paths via `git -C <upstream> log --follow --name-status` to separate renames/moves from removals (R1, R2);
  - checks present manifest `copy` files: skips files carrying `calm-sync: ours`,
    compares against upstream HEAD,
    and confirms the local blob hash exists in upstream git history for that path before overwriting,
    leaving unmarked local hand-edits untouched (R3, R8, R11);
  - supports `--dry-run` and `--apply` (working tree only, R4) and returns structured JSON so the model reads git log only to narrate the glanceable "why" summary (R5).
- **Subtraction Ladder ([010-subtraction-ladder.md](./010-subtraction-ladder.md)):**
  skipped a GitHub API or PR opener,
  third-party Markdown or YAML parsers,
  scheduled runners or hooks,
  an adopter-kind layer classifier (Option B),
  and a `CLAUDE.md` to `AGENTS.md` migrator (Option C).
  Stdlib Python and `git` cover the whole job.

## Decided / open

- **Decided (2026-06-30):** in-file `calm-sync: ours` marker for copy exceptions (R8);
  Markdown table manifest at `docs/inherited-surface.md` (R6);
  `ADOPTING.md` verified against the manifest rather than generated (R12);
  compliance auditing out of scope.
- **Decided (2026-12-11, after calm council):** Option A for link scope (repair existing links and stale copies only, no missing-file nag, no forced `CLAUDE.md` migration);
  both `/calm-sync` and plain-word triggers (Spec 012 R3).
- **Open (none blocking lock):** whether a later cut ever adds report-only missing-file notices for `calm-*` repos
  (two-way door, only if real drift appears).

## Tasks

Fill and run only after lock. Smallest increments first.

- [ ] Author `docs/inherited-surface.md` upstream (`path | role | note`) matching `ADOPTING.md` (R6).
- [ ] Build `.agents/skills/calm-sync/scripts/sync.py` (stdlib + `git -C`): manifest parser, `ADOPTING.md` check, pointer link-drift detection via `git log --follow`, copy-drift detection with `calm-sync: ours` and upstream-history hand-edit guard, and working-tree write-back (R1, R2, R3, R4, R7, R8, R9, R11, R12, R13).
- [ ] Add stdlib unit tests in `scripts/tests/test_calm_sync.py` covering renamed/moved/removed links, stale vs hand-edited vs `calm-sync: ours` copies, legacy `CLAUDE.md`-only pointers, unchosen layers, content-only non-events, offline/missing upstream, and `ADOPTING.md` divergence (R1 through R13).
- [ ] Author `.agents/skills/calm-sync/SKILL.md` passing the four-line skill Check (Spec 012) with `/calm-sync` + plain-word routing description and calm "why" summary format (R5, R10, R13).
- [ ] Dry-run against real adopters in `CALMED.md` (both full-calm `calm-*` and built-on-calm repos) and verify zero unexpected writes (R7, R8, R9).
- [ ] Update `ONBOARDING.md` and `docs/specs/README.md` to list `calm-sync` and mark Spec 009 locked and built (R13).

## Constitution Check

1. **Serves:** IX (frugal, stdlib-only, acts only on residue reference cannot cover),
   VII (writes to local working tree only, never commits, pushes, or opens a PR),
   VI (silent when in step, no nag),
   VIII (subtracts hand-diffing, update bots, layer classifiers, and forced migration),
   and loose-human / strict-machine across Claude Code and `agy` (Amendment 8).
2. **Violates:** none.
   Checked against all eleven Articles and Banned patterns
   (no schedule, no notifications, no auto-merge, no backlog debt, no nag).
   Adds zero machinery or runtime dependency to adopters.
   Dev-surface tooling, so the roster entry gate (Amendment 1) does not apply.
3. **Subtracts:** removes manual pointer-link and copy reconciliation across adopters,
   refuses a noisy update bot,
   and replaces the implicit watch-list with one canonical manifest.
4. **Calm:** silent ("In step.") when clean;
   honest report leaving files untouched when offline, removed, or hand-edited;
   on-demand only;
   text-only CLI surface (`prefers-reduced-motion` not applicable).
