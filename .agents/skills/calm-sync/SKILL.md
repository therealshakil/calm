---
name: calm-sync
description: >-
  Check a calm adopter repo's existing upstream links and copied files against calm's inherited-surface
  manifest (read-only dry-run by default), summarize what changed upstream and why, and write safe fixes
  to the working tree only on confirmation. Use on /calm-sync or when the user says "calm-sync", "sync
  this repo with calm", or "check if this repo is in step with calm".
---

# calm-sync

On-demand reconciliation for calm adopters: repairs renamed or moved links already in the adopter's
pointer (`AGENTS.md`, or legacy `CLAUDE.md`) and refreshes clean, unmarked stale copies (`tokens.css`).
Never migrates `CLAUDE.md`-only adopters, never flags unlinked or newly added upstream files, and never
commits, pushes, or opens a PR.

Governed by [`docs/specs/009-calm-sync.md`](../../../docs/specs/009-calm-sync.md) (locked).
Watch-list: [`docs/inherited-surface.md`](../../../docs/inherited-surface.md).

## How to run

1. **Dry-run first (always, read-only).** Run `scripts/sync.py` against the adopter directory:

   ```sh
   python3 ~/.local/share/calm/live/.agents/skills/calm-sync/scripts/sync.py --adopter <adopter-dir>
   ```

   Pass `--upstream <calm-dir>` if checking against a local checkout instead of `~/.local/share/calm/live`.

2. **Quiet when clean.** If `status` is `"in_step"`, write nothing, reply only `In step.`, and stop.
   Content-only edits inside already-linked upstream files, absent copies, `calm-sync: ours` copies,
   and unlinked manifest files are non-events.

3. **Report drift with context (R5).** If `status` is `"drift"`:
   - Summarize each proposed link rewrite (`from` -> `to`) and each proposed copy refresh with the
     upstream commit(s) / Amendment explaining why it changed.
   - Report any `unsafe` item plainly (removed upstream file, dirty local file, unmarked local edits,
     or ambiguous rename) and state that those files will be left untouched.
   - If there are safe proposed changes, ask once whether to apply them to the working tree.

4. **Apply only on confirmation (R4).** After the person confirms, run:

   ```sh
   python3 ~/.local/share/calm/live/.agents/skills/calm-sync/scripts/sync.py --adopter <adopter-dir> --apply
   ```

   Stop after writing to the working tree so the person can review `git diff` and commit.

5. **When it fails (R11).** If `status` is `"error"` (upstream missing or unreadable), report the plain
   error line and stop without touching any file.

## Upstream consistency check (calm repo only)

Inside the `calm` repo itself, verify `ADOPTING.md` against `docs/inherited-surface.md` (R12) with:

```sh
python3 .agents/skills/calm-sync/scripts/sync.py --check-upstream --upstream /path/to/calm
```

Never run `--check-upstream` during a downstream adopter sync.

## Guardrails

- **Read-only by default:** always run `--dry-run` and confirm before `--apply` (Article VII, Spec 012 Check #4).
- **Working tree only:** never commit, push, open a PR, or merge.
- **No forced migration, no backlog:** leave legacy `CLAUDE.md` pointers and unchosen layers untouched.
- **Never clobber local work:** skip `calm-sync: ours` copies, dirty files, and unmarked local hand-edits.

---

Canonical in `.agents/skills/calm-sync` (bridged via `.claude/skills`). Reachable globally from
`~/.local/share/calm/live/.agents/skills`.
