# Spec: Host-neutral calm
<!-- filename: 016-host-neutral-calm.md -->

**Status:** locked (2026-12-10, co-authored with the maintainer; paired with Constitution Amendment 8); built (branch ready for merge) · **Date:** 2026-12-09 · **Scope:** suite-wide

Move calm's canonical rules, skills, and hooks out of Claude-specific paths into host-neutral files,
so calm runs the same under Claude Code and Antigravity CLI (`agy`),
with `CLAUDE.md` and `.claude/` reduced to thin pointers.

## Why

calm began in Claude Code, so its working rules sit in `CLAUDE.md`,
its skills sit in `.claude/skills/`,
its global worktree lives under `~/.claude/calm-live`,
and its token checker logs to `~/.claude/` and relies on `$CLAUDE_PROJECT_DIR` and exit code 2.
Running calm from a second agent host (`agy`) means carrying sidecar notes,
losing `calm-check.py`,
and risking drift between hosts.

The rules and skills themselves are already portable.
All four suite skills use only standard `name` and `description` frontmatter,
and `CLAUDE.md` is 9 KB, well under `agy`'s 24 KB per-file rule cap.
Moving the canonical source to `AGENTS.md` and `.agents/skills/` lets every host read one source of truth
with zero build step and zero extra runtime dependencies.

Advances Article VIII (subtract host lock-in),
Article IX (small, stdlib-only, no generator),
and loose-human / strict-machine (the same checks run regardless of which CLI the person opens).
Researched and live-verified 2026-12-09 ([`research.md`](../research.md#2026-12-09--host-neutral-calm-agentsmd-skills-and-hooks-across-claude-code-and-agy)).

## What it does

A person opens calm or a `calm-*` repo in either Claude Code or `agy`
and gets the same rules, skills, token checks, privacy guard, and Ghostty theme sync.

- **Happy:** both hosts read `AGENTS.md` (Claude via a one-line `CLAUDE.md` pointer),
  discover all skills from `.agents/skills/`,
  and run the same stdlib hook scripts on file writes and `git push`.
- **Quiet & empty:** a clean CSS or HTML edit produces no output on Claude Code
  and `{}` on `agy`.
  If only one host CLI is installed on a machine, the other host's thin pointer sits inert and costs nothing.
- **When it fails:** if a hook receives malformed stdin, can't read a file, or hits an internal error,
  it fails open without blocking the session.
  If a checkout cannot follow symlinks, the gap is reported plainly on check rather than guessed over.

## Requirements

Foundational suite surface, one-way door, so a full testable contract.

- **R1 (Ubiquitous).** Canonical working rules shall live in `AGENTS.md` at the repository root
  (kept under 24 KB so `agy` does not demote it to a pointer),
  and `CLAUDE.md` shall be a one-line pointer containing `@AGENTS.md`.
- **R2 (Ubiquitous).** Canonical suite skills shall live in `.agents/skills/<name>/SKILL.md`
  conforming to the `agentskills` open standard,
  and `.claude/` shall hold thin host wiring only:
  a committed relative symlink `.claude/skills` pointing to `../.agents/skills` and `.claude/settings.json`
  (retiring the unwired `.claude/warden/` tool and its `.gitignore` entry; git history retains it).
- **R3 (Ubiquitous).** Global skill reach shall come from one detached `origin/main` worktree
  at a host-neutral path (`~/.local/share/calm/live`),
  with `~/.claude/skills/<name>` symlinks and `~/.gemini/config/skills.json`
  both pointing directly into `<calm-live>/.agents/skills`
  to avoid chained symlinks.
- **R4 (Event).** WHEN a CSS or HTML file is written or edited under either Claude Code or `agy`,
  `scripts/calm-check.py` shall detect the host from stdin payload keys
  (`toolCall` for `agy`, `tool_input` for Claude Code),
  locate `tokens.css` from `cwd`, `workspacePaths`, or the script's own parent
  without relying on `$CLAUDE_PROJECT_DIR`,
  and run the four rules of Spec 013.
- **R5 (Event).** WHEN `scripts/calm-check.py` finds violations on a succeeded tool call,
  it shall report to the model in the host's native contract
  (exit 2 with stderr on Claude Code;
  exit 0 with valid `{"overwriteResult": "..."}` protojson on `agy` `PostToolUse` matching `write_file|edit_file`),
  and WHEN the file is clean or the tool call carried an `error`,
  it shall stay silent (empty output on Claude Code, `{}` on `agy`, exit 0).
- **R6 (Event).** WHEN a `git push` command runs under either Claude Code (`PreToolUse` matching `Bash`)
  or `agy` (`PreToolUse` matching `run_command`),
  `scripts/privacy-guard.py` shall detect the host from stdin payload keys
  (`toolCall.args.CommandLine` for `agy`, `tool_input.command` for Claude Code),
  check unpublished commits in public repos against the private term and skip lists per Spec 014,
  and block on a match in the host's native contract
  (exit 2 with stderr on Claude Code;
  exit 0 with `{"decision": "deny", "reason": "..."}` protojson on `agy`),
  allowing cleanly otherwise (exit 0 with empty output on Claude Code; exit 0 with `{"decision": "allow"}` on `agy`).
- **R7 (Event).** WHEN a file under `assets/terminal/ghostty/` is written or edited under either host,
  a shared stdlib Python helper shall sync it to `~/.config/ghostty/themes/`
  with no `jq` dependency and no host-specific shell fields.
- **R8 (Ubiquitous).** Hook state and logs (including `calm-check.md`)
  shall live under `$XDG_STATE_HOME/calm/` (default `~/.local/state/calm/`),
  never under `~/.claude/`.
- **R9 (Unwanted).** IF a hook script encounters malformed JSON, a missing file, or an unexpected error,
  THEN it shall fail open (exit 0; `{}` for `PostToolUse` or `{"decision": "allow"}` for `PreToolUse` on `agy`)
  and never interrupt the session, except a confirmed `privacy-guard.py` match, which always blocks.
- **R10 (Ubiquitous).** `ADOPTING.md`, `ONBOARDING.md`, `README.md`, and suite skill bodies
  shall reflect the host-neutral `AGENTS.md` and `.agents/skills/` paths and remove Claude-only hard-coded aliases,
  while leaving existing `CLAUDE.md`-only adopters working without forced migration.
- **R11 (Ubiquitous).** Host parity shall add zero runtime dependencies
  beyond Python stdlib and the host CLIs already installed.

## Not this (non-goals)

- **Not every agent CLI on day one.** Target hosts are Claude Code and `agy`.
  Using `AGENTS.md` and `.agents/skills/` stays open to Codex, Cursor, and others by construction,
  without adding adapter code for hosts nobody uses here yet.
- **Not a build step or skill-sync generator.** One canonical folder plus one committed symlink;
  no script that copies files into `.claude/` and drifts.
- **Not rewriting history.** Locked past specs and older `research.md` entries keep their original wording;
  only live governing files, skills, hooks, and `ADOPTING.md` move.
- **Not cross-host calling or council seating.** Those live in
  [`017-dynamic-council-bridge.md`](./017-dynamic-council-bridge.md).

## Research

- [Host-neutral calm across Claude Code and agy](../research.md#2026-12-09--host-neutral-calm-agentsmd-skills-and-hooks-across-claude-code-and-agy) (2026-12-09):
  includes live verification on Claude Code 2.1.340 (`@AGENTS.md` works; bare `.agents/skills` does not yet;
  `.claude/skills -> ../.agents/skills` symlink works)
  and first-hand `agy` customization docs (`hooks.md`, `skills.md`, `rules.md`, and live `skills.json`).
- [`012-skill-hygiene.md`](./012-skill-hygiene.md): the four-line skill Check and `SKILL.md` portability.
- [`013-calm-check.md`](./013-calm-check.md): the four-rule token checker contract.

## How (the plan)

1. **Constitution Amendment 8.** Ratify Amendment 8 in `CONSTITUTION.md`,
   revising the "One host, assume Claude Code" working principle (lines 155–160)
   and the adopter pointer reference (line 269) to host-neutral by default for Claude Code and `agy`.
2. **Rules.** Rename `CLAUDE.md` to `AGENTS.md`, prune any Claude-only wording from the body,
   and add a one-line `CLAUDE.md` containing `@AGENTS.md`.
   Verify `AGENTS.md` stays well under 24 KB.
3. **Skills.** Move `.claude/skills/*` into `.agents/skills/` and replace `.claude/skills`
   with a committed relative symlink `../.agents/skills`.
   Update both skill footers and Claude-only references in skill bodies
   (such as `calm-ds/SKILL.md` `~/.claude/calm-live` and `~/.claude/CLAUDE.md` references,
   and `constitution-steward/SKILL.md` model-picking guidance) to host-neutral wording.
4. **Global worktree.** Document the one-time move from `~/.claude/calm-live` to `~/.local/share/calm/live`
   (leaving a compatibility symlink at `~/.claude/calm-live` so existing machine configs don't break),
   with `~/.claude/skills/<name>` and `~/.gemini/config/skills.json` pointing straight at `.agents/skills`.
5. **Hooks.** Refactor `scripts/calm-check.py` and `scripts/privacy-guard.py`
   to detect host payload (`toolCall` vs `tool_input`),
   resolve paths without `$CLAUDE_PROJECT_DIR`,
   log to `$XDG_STATE_HOME/calm/`,
   and speak each host's native contract
   (`calm-check.py`: exit-2 stderr on Claude, `overwriteResult` protojson on `agy` `PostToolUse`;
   `privacy-guard.py`: exit-2 stderr on Claude `Bash`, `{"decision": "deny", "reason": "..."}` / `{"decision": "allow"}` on `agy` `PreToolUse` matching `run_command`).
   Add `scripts/sync-ghostty-theme.py` on the same host-detecting pattern.
   Wire `calm-check.py` and `sync-ghostty-theme.py` in project hooks (`.claude/settings.json` and `.agents/hooks.json`),
   and wire `privacy-guard.py` in global host configs only (`~/.claude/settings.json` and `~/.gemini/config/hooks.json`, per Spec 014) so it runs once per push across all repos without double-firing inside calm.
6. **Retire Prompt Warden.** Remove `.claude/warden/` and its `.gitignore` entry so `.claude/` holds thin wiring only;
   git history preserves the script if ever needed again, and historical notes in `004-readme-standard.md`, `009-calm-sync.md`, and `research.md` remain untouched.
7. **Adoption & docs.** Update `README.md`, `ADOPTING.md`, `ONBOARDING.md`, and `docs/specs/README.md`
   so new adopters and readers start on `AGENTS.md`, `.agents/skills/`, and both supported hosts.

## Decided / open

- **Decided (2026-12-10, after council debate):** retire `.claude/warden/` and its `.gitignore` entry
  (unwired locally, absent from `ONBOARDING.md`, redundant on `agy`, and no longer needed as Claude Code's auto mode improved;
  [`research.md`](../research.md#2026-12-10--prompt-warden-retired)).
- **Open: symlinkless checkouts (Windows).** calm currently targets Linux and macOS, where git symlinks work cleanly.
  If a Windows adopter ever needs a fallback, document a one-line manual copy note in `ADOPTING.md`
  rather than building a generator now.

## Tasks

Fill and run only after lock. Smallest increments first.

- [x] Ratify Constitution Amendment 8 in `CONSTITUTION.md` revising lines 155–160 and 269 (prerequisite for R1–R11).
- [x] Move `CLAUDE.md` to `AGENTS.md` (check < 24 KB: 9,159 bytes) and write the one-line `@AGENTS.md` `CLAUDE.md` (R1).
- [x] Move `.claude/skills/` to `.agents/skills/`, commit the `.claude/skills -> ../.agents/skills` symlink, retire `.claude/warden/` and its `.gitignore` entry, and update skill bodies (`calm-ds`, `constitution-steward`) and footers to host-neutral paths and wording (R2, R3, R10).
- [x] Refactor `scripts/calm-check.py` for dual-host payload detection, XDG log path, and protojson/exit-2 output; add stdlib unit tests for both payloads, clean paths, and error fail-open (`scripts/tests/test_hooks.py`, 11/11 passing) (R4, R5, R8, R9, R11).
- [ ] Refactor `scripts/privacy-guard.py` for dual-host `PreToolUse` (`Bash` / `run_command`) with protojson deny/allow output on `agy`; add stdlib unit tests for both hosts and wire in global host configs only (`~/.claude/settings.json` and `~/.gemini/config/hooks.json`) (R6, R9, R11). *(Script refactor and unit tests complete; machine-local global hook wiring runs after merge to `main`.)*
- [x] Add `scripts/sync-ghostty-theme.py` and wire `calm-check.py` and `sync-ghostty-theme.py` in `.claude/settings.json` and `.agents/hooks.json` (R7, R9, R11).
- [x] Update `README.md`, `ADOPTING.md`, `ONBOARDING.md`, and `docs/specs/README.md` for host-neutral pointers and both hosts (R3, R10).
- [ ] Live-test both Claude Code and `agy` on the repo: rules loaded, skills discovered, `calm-check.py` catching a hex literal, and `privacy-guard.py` blocking a test private term (R1, R2, R4, R5, R6). *(Claude Code 2.1.340 rules/skills verified live + hook unit tests passing; live `agy` hook fire runs on a fresh session after merge.)*

## Constitution Check

1. **Serves:** VIII (subtract single-host lock-in), IX (stays small, stdlib-only, zero new deps),
   X (keeps `privacy-guard.py` active across both hosts),
   and loose-human / strict-machine across hosts.
2. **Violates:** none once Constitution Amendment 8 is ratified (revising the prior "One host, assume Claude Code"
   working principle at `CONSTITUTION.md:155-160` and the pointer wording at `CONSTITUTION.md:269`).
   Checked against all eleven Articles and Banned patterns.
   Hooks stay quiet when clean, speak to the model rather than the person, and fail open on internal error
   (except confirmed privacy-guard matches, which block).
3. **Subtracts:** removes Claude Code as a hard dependency, retires the unwired `.claude/warden/` tool,
   removes the `jq` hook dependency, and removes `~/.claude/` as a required state location
   while avoiding a skill-sync build step.
4. **Calm:** quiet when clean, fails open without interrupting a session,
   and adds no recurring prompts or migration nag for existing adopters.
