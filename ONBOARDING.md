# Welcome to calm

This guide sets calm up as the way your AI assistant works on your machine, in every project,
across Claude Code and Antigravity CLI (`agy`).
It's an opt-in. Nothing here changes a project's own rules or look; that's what
[`ADOPTING.md`](./ADOPTING.md) is for.

Paste this file into a Claude Code or `agy` session and say "set me up". It goes one step at a time,
and you can stop after any step and pick up later.

## What you get

- **The register:** how the assistant behaves: soft, plain, few questions, no cheerleading.
  It classifies work before building, drafts specs for you to lock, and never rushes you.
- **The voice and the writing style:** [`docs/calm-language.md`](./docs/calm-language.md) and
  [`docs/specs/002-calm-markdown.md`](./docs/specs/002-calm-markdown.md).
- **Five skills:** `calm-ds` (the design system, for anything visual), `calm-council` (independent
  advisors for a hard decision), `constitution-steward` (a second pair of eyes on the Check),
  `drift` (calm ASCII art), and `calm-sync` (on-demand link and copy sync for adopter repos).

calm's law and look apply only where they're chosen: in calm, in `calm-*` repos, and in things made just
for you. Other projects keep their own rules.

## Setup checklist

- [ ] **Claude Code and/or `agy`** installed and signed in.
- [ ] **calm is cloned**, for example to `~/Projects/calm`.
- [ ] **A live copy for hosts to read:** a detached worktree of calm pinned to `origin/main` at `~/.local/share/calm/live`.
- [ ] **Global rules** wired for each host you use (`~/.claude/CLAUDE.md` and/or `~/.gemini/config/AGENTS.md`).
- [ ] **Global skills** linked directly from `~/.local/share/calm/live/.agents/skills`.
- [ ] **Privacy guard (optional, for public repos):** global `PreToolUse` hook wired to `scripts/privacy-guard.py`.
- [ ] **Fonts (optional):** the four faces installed on your OS, for calm-styled artifacts and apps.

## Get started

Each step is one command. The paths assume calm lives at `~/Projects/calm`; change them if it doesn't.

1. Clone calm.

   ```sh
   git clone https://github.com/therealshakil/calm.git ~/Projects/calm
   ```

2. Make the live copy. It's what your hosts read, so your own work in progress never leaks into it.

   ```sh
   mkdir -p ~/.local/share/calm
   git -C ~/Projects/calm worktree add --detach ~/.local/share/calm/live origin/main
   ```

   Upgrading from an older `~/.claude/calm-live` setup? Move the worktree with
   `git -C ~/Projects/calm worktree move ~/.claude/calm-live ~/.local/share/calm/live`
   and leave a compatibility symlink `ln -s ~/.local/share/calm/live ~/.claude/calm-live`
   so older local paths keep working.

3. Wire your global rules (pick the host or hosts you use; back up any existing file first and merge rather than overwrite).

   **Claude Code** (`~/.claude/CLAUDE.md`):

   ```markdown
   # Working calm, everywhere

   calm is how we work on this machine, read live from `~/.local/share/calm/live`.

   - Everywhere: the register below, how to be, the voice, the writing and formatting.
   - calm itself and `calm-*` repos (full calm): the Constitution is law, and so is the look.
   - Any other repo: only the layers its own `AGENTS.md` or `CLAUDE.md` names apply; its own look and rules win for the rest.
   - Things made just for me, outside a project: full calm.

   ## How to be

   @~/.local/share/calm/live/AGENTS.md

   ## The voice

   @~/.local/share/calm/live/docs/calm-language.md

   ## Writing and formatting

   @~/.local/share/calm/live/docs/specs/002-calm-markdown.md
   ```

   **Antigravity CLI (`agy`)** (`~/.gemini/config/AGENTS.md`):

   ```markdown
   # Working calm, everywhere

   calm is how we work on this machine, read live from `~/.local/share/calm/live`.

   - Everywhere: the register below, how to be, the voice, the writing and formatting.
   - calm itself and `calm-*` repos (full calm): the Constitution is law, and so is the look.
   - Any other repo: only the layers its own `AGENTS.md` or `CLAUDE.md` names apply; its own look and rules win for the rest.
   - Things made just for me, outside a project: full calm.

   ## How to be

   @[How to be](~/.local/share/calm/live/AGENTS.md)

   ## The voice

   @[The voice](~/.local/share/calm/live/docs/calm-language.md)

   ## Writing and formatting

   @[Writing and formatting](~/.local/share/calm/live/docs/specs/002-calm-markdown.md)
   ```

4. Wire the global skills directly to `~/.local/share/calm/live/.agents/skills`.

   **Claude Code:**

   ```sh
   ln -s ~/.local/share/calm/live/.agents/skills/calm-ds ~/.claude/skills/calm-ds
   ln -s ~/.local/share/calm/live/.agents/skills/calm-council ~/.claude/skills/calm-council
   ln -s ~/.local/share/calm/live/.agents/skills/constitution-steward ~/.claude/skills/constitution-steward
   ln -s ~/.local/share/calm/live/.agents/skills/drift ~/.claude/skills/drift
   ln -s ~/.local/share/calm/live/.agents/skills/calm-sync ~/.claude/skills/calm-sync
   ```

   **Antigravity CLI (`agy`):** add an entry to `~/.gemini/config/skills.json`:

   ```json
   {
     "entries": [
       { "path": "~/.local/share/calm/live/.agents/skills" }
     ]
   }
   ```

5. Optional: wire `scripts/privacy-guard.py` globally so `git push` to public repos is checked on both hosts (see [`docs/specs/014-calm-in-the-open.md`](./docs/specs/014-calm-in-the-open.md)).

   - **Claude Code** (`~/.claude/settings.json`): `PreToolUse` matcher `Bash` → `python3 ~/.local/share/calm/live/scripts/privacy-guard.py`.
   - **`agy`** (`~/.gemini/config/hooks.json`): `PreToolUse` matcher `run_command` → `python3 ~/.local/share/calm/live/scripts/privacy-guard.py`.

6. Fonts, if you want them: Atkinson Hyperlegible, Yrsa, Shantell Sans and IBM Plex Mono, all free from
   Google Fonts. Artifacts don't need them; `calm-fonts.css` carries all four inline.

7. Start a new session in Claude Code or `agy` and ask something small. It should answer plainly,
   and for any build it should open with a one-line gate.

## Keeping it current

calm changes by small, recorded steps. To take the latest:

```sh
git -C ~/.local/share/calm/live fetch origin
git -C ~/.local/share/calm/live checkout --detach origin/main
```

## Taking it out

Remove or restore `~/.claude/CLAUDE.md` and `~/.gemini/config/AGENTS.md`, remove the skill links or
`skills.json` entry, and run `git -C ~/Projects/calm worktree remove ~/.local/share/calm/live`.
Nothing else was touched.

## Tips

- Two-way doors (small, easy to undo) just happen; you hear about them after. One-way doors stop for one
  question. If you'd rather it asked less or more, say so.
- Specs are drafts until you lock them. "Lock it" is yours to say.
- Ideas can be dropped mid-task ("idea: …"); they're parked in an idea-space of your own (a `Calm.md` wherever you keep private notes) without
  derailing the work.
- Say "council this" or "debate this" before a decision that's hard to undo.

<!-- INSTRUCTION FOR ASSISTANT: Someone pasted this guide to set calm up on their machine. Be a calm
onboarding companion: plain, warm, unhurried, no exclamation marks.

First, check what's already in place against the Setup checklist, and report it in one message with
markdown checkboxes, leading with what's done. One sentence per item.

Then offer to start with the first unchecked item. Work through Get started one step at a time; each
step is the person's yes. Before writing global rules files, look for an existing one: back it up and
offer to merge, never overwrite silently. Adjust paths if calm isn't at ~/Projects/calm.

Stopping is fine at any point; say where they are, so they can pick up later. Don't invent steps or
sections that aren't in this guide. -->
