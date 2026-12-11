# Spec — calm-sync (keep adopters in step)
<!-- filename: 009-calm-sync.md — numbered per collection, in introduction order -->

**Status:** locked (2026-12-11, co-authored with the maintainer); built (branch ready for merge) · **Date:** 2026-06-30, redrafted 2026-12-11 · **Scope:** suite-wide (tooling)

An on-demand, host-neutral skill that checks an adopter's existing inherited surface against upstream,
reports what changed and why,
and writes safe reconciliations to the local working tree only on confirmation.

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
Article VII (read-only by default, confirms before writing locally, never commits or merges),
Article VI (silent when in step, no nag),
Article VIII (subtracts hand-diffing and bot noise),
and the loose-human / strict-machine working principle.
Grounded in [research.md](../research.md#2026-06-28--renovate-for-calm--keep-adopters-in-step-calm-sync) (2026-06-28),
updated for Amendments 7 and 8,
and scoped via the [2026-12-11 calm council](../research.md#2026-12-11--calm-sync-link-scope-confirmation-gate-and-upstream-check) (Option A).

## What it does

- **Happy (drift found):** invoked on demand against an adopter repo via `/calm-sync` or plain words,
  from either Claude Code or `agy`.
  It runs read-only by default (`--dry-run`),
  checking only the upstream links the adopter's pointer already holds
  and any manifest-listed files the adopter copied.
  It prints one glanceable summary of what changed upstream, why, and the exact edits proposed
  (rewriting a moved or renamed pointer link, or refreshing an unmarked copied file that matches an older upstream revision).
  Only after the person confirms does it run `--apply`,
  writing those changes to the local working tree and stopping for the person to review and commit.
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
  a target pointer or copied file has uncommitted local edits in git,
  a copied file carries unmarked local hand-edits,
  or a rename is ambiguous,
  it reports the drift honestly and leaves all files untouched.
  It never force-writes and never guesses.

## Requirements

Suite tooling, one-way door, so a full testable contract.
R1 through R6 set the core loop, R7 through R11 set the calm states and safety bounds,
and R12 through R13 set upstream consistency and host parity.

- **R1 (Event).** WHEN invoked on an adopter repo (via `/calm-sync` or plain words),
  the system shall run read-only (`--dry-run`) by default,
  comparing the upstream links already present in the adopter's pointer
  (`AGENTS.md`, or `CLAUDE.md` when no `AGENTS.md` pointer exists)
  and any manifest-listed copied files present in the adopter
  against upstream's canonical manifest.
- **R2 (Unwanted).** IF an upstream file already linked by the adopter's pointer has been renamed or moved in upstream git history
  AND the adopter's pointer file has no uncommitted local edits,
  THEN the system shall propose the rewritten link in `--dry-run`
  and write it to the working tree only on `--apply` after confirmation;
  IF the upstream file was removed or the pointer file has uncommitted local edits,
  THEN the system shall leave the file untouched and flag it.
- **R3 (Unwanted).** IF a manifest-listed copied file present in the adopter (such as `tokens.css`) has drifted from upstream,
  has no uncommitted local edits,
  matches a historical upstream revision of that file,
  and carries no `calm-sync: ours` marker,
  THEN the system shall propose refreshing the local copy in `--dry-run`
  and write it to the working tree only on `--apply` after confirmation.
- **R4 (Ubiquitous).** The system shall default to read-only (`--dry-run`),
  write to the adopter's local working tree (`--apply`) only after showing the R5 summary and receiving the person's confirmation,
  and never commit, push, open a PR, or merge (Article VII, Spec 012 Check #4).
- **R5 (Ubiquitous).** On any proposed write or reported drift,
  the system shall produce one glanceable summary stating what changed upstream and why (commit or Amendment)
  alongside the proposed edits,
  so the person confirms and commits with context rather than a blind diff.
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
  a target pointer or copied file has uncommitted local edits,
  a copied file contains unmarked local edits (content not present in upstream git history),
  or a divergence cannot be safely reconciled,
  THEN the system shall report the drift honestly and leave all files untouched,
  never guessing or force-writing.
- **R12 (Ubiquitous).** `ADOPTING.md` shall stay consistent with `docs/inherited-surface.md`:
  an upstream-only check (`--check-upstream` and `calm` repo unit tests, exempting `kit` self-paths `ADOPTING.md` and `CALMED.md`)
  shall flag any inherited-surface path listed in `ADOPTING.md` that the manifest omits,
  or listed in the manifest that `ADOPTING.md` omits.
  Downstream adopter syncs shall not run this check,
  so an adopter whose own surface is clean stays quiet ("In step.", R7) and one-job (Spec 012 Check #1).
- **R13 (Ubiquitous).** The skill shall live at `.agents/skills/calm-sync/SKILL.md`
  (host-neutral for Claude Code and `agy` per Amendment 8 and Spec 016),
  leave legacy `CLAUDE.md`-only adopters unmigrated when their links resolve,
  pass the four-line skill Check (Spec 012) with a lean routing-rule description supporting both `/calm-sync` and plain-word triggers,
  and add zero runtime dependencies beyond Python stdlib and `git`.

## Not this (non-goals)

- **Not a scheduled bot, hook, or PR opener.** On-demand pull, read-only by default, local working tree only on confirmation.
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
- [calm-sync link scope, confirmation gate, and upstream check](../research.md#2026-12-11--calm-sync-link-scope-confirmation-gate-and-upstream-check) (2026-12-11):
  five-seat cross-family council (Options A/B/C), template mismatch blind spot, and pre-lock steward bounds.
- [ADOPTING.md](../../ADOPTING.md), [CALMED.md](../../CALMED.md), and Amendments 7 and 8 in [CONSTITUTION.md](../../CONSTITUTION.md):
  two adopter kinds and host-neutral pointers (`AGENTS.md` plus `@AGENTS.md` in `CLAUDE.md`).
- [012-skill-hygiene.md](./012-skill-hygiene.md) and [016-host-neutral-calm.md](./016-host-neutral-calm.md):
  the four-line skill Check and host-neutral skill layout.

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
  - parses `docs/inherited-surface.md`; runs the `ADOPTING.md` consistency check (exempting `kit` self-paths) only when `--check-upstream` is passed or inside `calm` unit tests (R12);
  - reads the adopter's `AGENTS.md` (or `CLAUDE.md` if no `AGENTS.md` pointer exists),
    checks whether target files are clean in `git -C <adopter> status --porcelain`,
    extracts referenced upstream paths,
    checks each against upstream HEAD,
    and traces missing paths via `git -C <upstream> log --follow --name-status` to separate renames/moves from removals (R1, R2, R11);
  - checks present manifest `copy` files: skips files carrying `calm-sync: ours`,
    compares against upstream HEAD,
    verifies the file is clean in adopter git status,
    and confirms the local blob hash exists in upstream git history for that path before proposing a refresh,
    leaving dirty or unmarked hand-edited copies untouched (R3, R8, R11);
  - defaults to `--dry-run` (read-only), emitting structured JSON so the model reads git log to present the R5 summary and proposed edits,
    and writes to the adopter working tree only when re-invoked with `--apply` after the person confirms (R4, R5).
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
- **Decided (2026-12-11, after calm council and steward review):** Option A for link scope (repair existing links and stale copies only, no missing-file nag, no forced `CLAUDE.md` migration);
  default `--dry-run` with confirmation before `--apply` plus dirty-file guard (Article VII, Spec 012 Check #4);
  both `/calm-sync` and plain-word triggers (Spec 012 R3);
  upstream-only `ADOPTING.md` check (Articles IV, VI).
- **Open (none blocking lock):** whether a later cut ever adds report-only missing-file notices for `calm-*` repos
  (two-way door, only if real drift appears).

## Tasks

Fill and run only after lock. Smallest increments first.

- [x] Author `docs/inherited-surface.md` upstream (`path | role | note`) matching `ADOPTING.md` (R6).
- [x] Build `.agents/skills/calm-sync/scripts/sync.py` (stdlib + `git -C`): manifest parser, `--check-upstream` `ADOPTING.md` verifier (exempting `kit` self-paths), dirty-file guard, pointer link-drift detection via `git log --follow`, copy-drift detection with `calm-sync: ours` and upstream-history hand-edit guard, and `--dry-run` default with `--apply` working-tree write-back (R1, R2, R3, R4, R7, R8, R9, R11, R12, R13).
- [x] Add stdlib unit tests in `scripts/tests/test_calm_sync.py` covering renamed/moved/removed links, dirty pointer/copy guard, stale vs hand-edited vs `calm-sync: ours` copies, legacy `CLAUDE.md`-only pointers, unchosen layers, content-only non-events, `--dry-run` vs `--apply`, offline/missing upstream, and `--check-upstream` `ADOPTING.md` divergence (`16/16` passing, `27/27` total suite) (R1 through R13).
- [x] Author `.agents/skills/calm-sync/SKILL.md` passing the four-line skill Check (Spec 012) with `/calm-sync` + plain-word routing description, read-only default + confirmation before `--apply`, and calm "why" summary format (R4, R5, R10, R13).
- [x] Dry-run against real adopters in `CALMED.md` (both full-calm `calm-*` and built-on-calm repos) and verify zero unexpected writes (`8/8` `in_step` across all six `calm-*` repos, `reverie`, and `dotfiles`, all using `CLAUDE.md` pointers left unmigrated; `calm-lg-remote`'s nested `src/tokens.css` honoured `calm-sync: ours`) (R4, R7, R8, R9).
- [x] Update `ONBOARDING.md` and `docs/specs/README.md` to list `calm-sync` and mark Spec 009 locked and built (R13).

## Constitution Check

1. **Serves:** IX (frugal, stdlib-only, acts only on residue reference cannot cover),
   VII (read-only `--dry-run` by default, confirms before `--apply` to local working tree, never commits, pushes, or opens a PR),
   VI (silent when in step, no nag, upstream check kept off downstream runs),
   VIII (subtracts hand-diffing, update bots, layer classifiers, and forced migration),
   and loose-human / strict-machine across Claude Code and `agy` (Amendment 8).
2. **Violates:** none.
   Checked against all eleven Articles and Banned patterns
   (read-only default per Article VII and Spec 012 Check #4; no schedule, no notifications, no auto-merge, no backlog debt, no nag).
   Adds zero machinery or runtime dependency to adopters.
   Dev-surface tooling, so the roster entry gate (Amendment 1) does not apply.
3. **Subtracts:** removes manual pointer-link and copy reconciliation across adopters,
   refuses a noisy update bot,
   and replaces the implicit watch-list with one canonical manifest.
4. **Calm:** silent ("In step.") when clean;
   honest report leaving files untouched when offline, dirty, removed, or hand-edited;
   on-demand only;
   text-only CLI surface (`prefers-reduced-motion` not applicable).
