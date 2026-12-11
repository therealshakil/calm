# Inherited surface

The canonical list of files that downstream adopters depend on from calm.
[calm-sync](../.agents/skills/calm-sync/SKILL.md) reads this table as its watch-list,
and [ADOPTING.md](../ADOPTING.md) is verified against it ([Spec 009](./specs/009-calm-sync.md)).

## Surface

| path | role | note |
| --- | --- | --- |
| `CONSTITUTION.md` | link | Articles, banned patterns, working principles, Amendments. |
| `AGENTS.md` | link | Canonical working rules (`CLAUDE.md` remains a 1-line `@AGENTS.md` alias). |
| `docs/identity.md` | link | Palette, typefaces, voice tone, and the hand-made test. |
| `docs/calm-language.md` | link | Shared calm voice and writing patterns. |
| `docs/research-method.md` | link | How calm researches decisions before locking specs. |
| `docs/spec-template.md` | link | Spec structure and EARS requirement template. |
| `docs/readme-template.md` | link | Copy skeleton for calm tool READMEs. |
| `docs/specs/002-calm-markdown.md` | link | Eight authoring rules for calm Markdown. |
| `docs/specs/004-readme-standard.md` | link | Standard shape for calm tool READMEs. |
| `docs/specs/007-cli-conventions.md` | link | CLI and dev-surface conventions. |
| `docs/specs/008-downstream-contributions.md` | link | Promoting calm-worthy patterns upstream mid-flow. |
| `tokens.css` | copy | Canonical CSS tokens; mark `calm-sync: ours` to keep local overrides. |
| `ADOPTING.md` | kit | Adoption guide and pointer templates. |
| `CALMED.md` | kit | Registry of real adopters by kind. |

## Roles

- **link:** read live from upstream by reference.
  Only a path rename, move, or removal causes drift; content edits are non-events.
- **copy:** copied into an adopter repo (self-exempting if absent).
  Refreshed only when clean, unmarked, and matching a historical upstream revision.
- **kit:** the adoption documentation itself, kept in sync with this table via `--check-upstream`.
