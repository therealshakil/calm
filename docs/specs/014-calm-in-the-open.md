# Spec — calm in the open
<!-- filename: 014-calm-in-the-open.md -->

**Status:** locked — co-authored with Shakil (2026-11-26: "build it", "go with the rec", issues on with no
promises); built. R10 is a draft proposal (2026-11-28), built on a branch, pending the person's lock
· **Date:** 2026-11-26 · **Scope:** suite-wide (calm itself)

How calm is developed now that it's a public repo: what guards a push, how changes land, and how other
people can reach it.

## Why

calm went public on 2026-11-26 (Amendment 6). Three things changed with it.
Every commit is published within seconds, because calm pushes after every commit.
`main` became a release channel: ONBOARDING tells others to follow `origin/main`.
And strangers can now open issues and pull requests.
The working habits were built for a private, single-user repo; this spec fits them to an open one
without adding ceremony. Advances X (private — the person's private life stays out), IX (stays small),
I and IV (nothing becomes an inbox that accuses).

## What it does

**A privacy guard on every push.** Before calm is pushed, a small script reads what's about to go out —
the changes and the commit messages — and checks them against a private list of words: names, family,
the employer, health. The list lives in the maintainer's private notes repo, never in calm.

- **Happy:** nothing matches. The push goes ahead and the guard says nothing.
- **Quiet & empty:** on anyone else's machine there is no list, so the guard does nothing at all.
- **When it catches something:** the push is stopped with one plain note to the model — which file or
  message, which line, which word — so it can fix the commit before trying again. Nothing is published.

**Changes land by the Build Gate.** Two-way doors (a typo, a value, a small doc fix) go straight to
`main`. One-way doors — the Constitution, a new skill, a new tool, anything adopters inherit — go on a
branch and merge into `main` only when the person locks them. A branch is deleted once merged.

**Issues on, no promises.** Issues are open, with one calm template. The maintainer glances at them when
they choose, and nothing promises a reply. Pull requests are welcome to read; some may be taken, most may
not, and that's fine. A short `CONTRIBUTING.md` says this plainly. calm is shared to read and to fork.

**Report-drops go private first.** Spec 008's fallback (a calm report from a downstream repo) goes to a
local inbox in the private notes repo, because a report can carry another project's private detail.
It becomes a public issue only when it's free of that.

## Requirements

- **R1 (Event).** WHEN a `git push` is run from a public repo, the guard shall check every outgoing
  commit's added lines and message against the private term list.
- **R2 (Unwanted).** IF any term matches, THEN the guard shall stop the push and tell the model the file
  or commit, the line, and the term, in one plain note.
- **R3 (Ubiquitous).** The term list shall live outside calm (in the private notes repo) and never be
  committed to calm.
- **R4 (Unwanted).** IF the term list is not present, THEN the guard shall do nothing and stay silent.
- **R5 (State).** WHILE nothing matches, the guard shall be silent.
- **R6 (Ubiquitous).** A one-way change shall reach `main` only by a merge after the person locks it;
  a two-way change may be committed to `main` directly.
- **R7 (Event).** WHEN a branch is merged into `main`, it shall be deleted, locally and on GitHub.
- **R8 (Ubiquitous).** calm shall carry a `CONTRIBUTING.md` and one issue template that state there is
  no promise of a reply or a merge.
- **R9 (Ubiquitous).** A downstream report-drop shall be written to the private inbox; it shall be filed
  as a public issue only on the person's say, once it holds no private detail.
- **R10 (Optional; draft proposal, 2026-11-28).** WHERE the private skip list names a repo and a path
  pattern, the guard shall not check added lines in matching files of that repo. Commit messages are
  always checked. A pattern matches one path segment per part, and `*` never crosses `/`, so a broad
  pattern can't switch the guard off for a whole repo by accident.
  The skip list lives beside the term list, in the private notes repo, so what is skipped stays private.
  Why (from a false positive in a downstream catalogue): some files are third-party data, such as book
  titles, that can't be reworded. The subtract-first options were weighed and declined. Rewording would
  change the data. Leaving the file out would drop a public record the repo needs. Removing the term
  from the list would weaken the guard everywhere, to fix one file.

## Not this (non-goals)

- **No CI, no required reviews, no branch protection.** One maintainer; the Build Gate is the review.
- **No version tags or releases** until someone besides the maintainer actually depends on calm.
- **No triage rota, labels, bots or response targets.** An issue waits without a sound.
- **Not a scanner for everyone.** The guard protects one person's private life on their own machine;
  it isn't a general secrets scanner and doesn't pretend to be.
- **No notifications by default.** The maintainer's watch setting for calm is "participating and
  @mentions" or quieter; glancing at issues is a choice, not a ping.

## Research

Reasoned, not sourced — a working-practice call from the 2026-11-26 debate (this session), mark to verify:
whether GitHub now allows a public repo to turn pull requests off (if so, R8's stance could go further).
Related: Amendment 4 (calm tooling — silent, frugal, a `command` hook over an agent),
[`008-downstream-contributions.md`](./008-downstream-contributions.md), [`013-calm-check.md`](./013-calm-check.md)
(the same hook pattern, applied to tokens).

## How (the plan)

- **The guard:** `scripts/privacy-guard.py`, stdlib only, run by a Claude Code `PreToolUse` hook on Bash
  in the maintainer's **global** `~/.claude/settings.json` — sessions rarely start inside calm, and a
  push from any public repo can leak, so it covers them all (private repos are skipped by asking GitHub
  for the visibility; unknown counts as public). It reads the term list from
  `~/Projects/calm-private/privacy-terms.txt` (one term per line, word edges, `#` comments), checks every
  commit not yet on a remote (`--branches --not --remotes`), and exits 2 with the note on a match.
  Any internal error exits 0 — except a match, which always blocks.
  The skip list (R10) is `~/Projects/calm-private/privacy-skip.txt`: one `owner/repo glob` per line,
  `#` comments, each glob matched segment by segment against the file's path in the repo.
- **The landing rule:** written into calm's `CLAUDE.md` beside "always autopush".
- **Others:** `CONTRIBUTING.md` (a few lines) and `.github/ISSUE_TEMPLATE/note.md`.
- **Spec 008:** its non-goal "no external contributors" and its report-drop fallback are updated to point
  here.

## Open questions

- **The term list itself.** Drafted from what the go-public scrub removed (31 terms); every public repo's
  full history checks clean against it. The person reviews and edits it freely.
- **Watch setting.** Set to "participating and @mentions" (quietest that still hears a direct reply);
  "Ignore" is one click away.

## Tasks

- [x] The term list, private (R3); checked against every public repo's history.
- [x] The guard and its global hook (R1, R2, R4, R5); tested clean, blocking, and silent without a list.
- [x] `CONTRIBUTING.md` + `.github/ISSUE_TEMPLATE/note.md` (R8); watch set to participating.
- [x] The landing rule in `CLAUDE.md`; merged branches deleted (R6, R7).
- [x] Spec 008's report-drop goes to the private inbox first (R9).
- [ ] The private skip list (R10). Built on the branch and tested by hand 2026-11-28 (a listed file is
      skipped, the same file blocks without the list, a term in a commit message still blocks, a bare
      `*` matches no nested file). Ticked when the person locks R10.

## Constitution Check

1. **Serves:** X (the private life stays private, by machine not by memory), IX (no CI, no ceremony, one
   stdlib script), I and IV (issues never become an accusing inbox; no promise means no debt), VII (the
   guard blocks and explains; it never rewrites a commit itself).
2. **Violates:** none — confirmed against the Articles and banned patterns. No notifications, no counts.
   R10 is a bypass of the guard X rests on. It stays within X because it is private, opt-in per repo
   and per file, path-aware (no repo-wide skip by accident), and never skips commit messages.
3. **Subtracts:** the per-commit worry of "did that just publish something private"; the expectation that
   an issue is owed a reply; spec 008's public-issue default. R10 subtracts the choice between
   weakening the term list and leaving third-party data out of a public repo.
4. **Calm:** silent when clean, silent on machines without the list, one plain note when it catches
   something; the quiet path (no issues, no reports) is the normal one.
