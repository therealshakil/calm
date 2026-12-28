# Spec — The desk light, calm's logo
<!-- filename: 001-logo.md — numbered per collection, in introduction order -->

**Status:** locked by the person (2026-12-28); in force · **Date:** 2026-12-28 · **Scope:** suite-wide (calm and the `calm-*` repos)

A desk lamp that is also the letter c, drawn in one ink.

## Why

calm had a look, a voice and a plain-text wordmark, but no drawn mark.
Its README, its sites and the calm desktop each needed one, and would otherwise borrow someone else's.

The person's brief, in their words: focused, but soft.
One light is on, over the thing in front of you, and the rest of the room is quiet.
Two other ideas were drawn and set aside: a snail was too slow, and a power sign on its side too binary.

Advances VI (low-arousal) and XI (made by a hand).

## What it does

- **Happy:** a reader sees the lamp and knows they're somewhere calm. In the full logo, the lamp is the c of the word.
- **Quiet & empty:** most surfaces carry no logo at all. One, once, at the top, is plenty.
- **When it fails:** if the image doesn't load, the alternative text says "calm" and the heading is still there.

## The files

| File | For |
| --- | --- |
| `calm-logo.svg`, `calm-logo-dark.svg` | the word, with the lamp as its c |
| `calm-mark.svg`, `calm-mark-dark.svg` | the lamp alone, above 24 px |
| `calm-mark-small.svg` | browser tabs; heavier, and follows light and dark itself |
| `calm-symbolic.svg` | panels and icon sets; the small drawing in the surrounding text's colour |

Each `-dark` file is bone ink, for dark grounds.

## Requirements

- **R1 (Ubiquitous).** The logo shall be one flat ink: `--calm-fg` for the ground it sits on.
  No clay, gradient, shadow or outline.
- **R2 (State).** WHILE the lamp is shown at 24 px or less, the surface shall use the small drawing.
- **R3 (Ubiquitous).** The logo shall keep clear space around it, at least a quarter of its own height.
- **R4 (Ubiquitous).** A page shall show the logo at most once, and it shall not move.
- **R5 (Event).** WHEN the logo is an image that carries meaning, its alternative text shall be "calm".
- **R6 (Ubiquitous).** On a public site or a README, the logo shall be the lamp alone. The full word is for places
  where the name isn't already beside it. Many things are called calm; the lamp is the part that's ours.
- **R7 (Optional).** WHERE a surface is text only, it shall use
  [drift's plain wordmark](../drift/docs/specs/001-drift.md) and never an ASCII copy of the lamp.

## Not this (non-goals)

- **Not a badge for adopters.** A project built on calm keeps its own mark.
- **Not a family of logos.** `calm-*` repos share this one; there's no variant for each.
- **Not a replacement for drift's wordmark**, which stays the logo in a terminal.
- **Not animated.** The light doesn't switch on.

## Research

- 2026-12-28 · [*A logo for calm*](../../docs/research.md): what was drawn, tested and set aside.

## Decisions & open questions

- **Which mark:** the desk light, chosen by the person from three (2026-12-28).
- **The word:** the lamp stands in for the c, so the logo doesn't say c twice. The other letters are Shantell Sans, calm's hand, as outlines.
- **Open:** which `calm-*` READMEs carry it, and when. Proposed: when each is next touched.

## Tasks

- [x] Draw the mark, the small version and the word, for light and dark (R1, R2).
- [x] Put the lamp at the top of calm's README (R5, R6).
- [x] Point to it from `docs/identity.md` and the `calm-ds` skill.
- [x] Steward review (2026-12-28): no breakages. It found the clear space in R3 was more than the README gives; R3 is now a quarter of the height.
- [x] The person locks (2026-12-28), with the lamp alone in the README.

## Constitution Check

1. **Serves:** VI (one quiet ink, still, shown once) and XI (drawn, a little uneven, in calm's own hand).
2. **Violates:** none. Checked against the Articles and Banned patterns by the steward; it touches no app, so no Budgets apply.
3. **Subtracts:** the boxed text header in calm's README. It adds six small SVG files and no dependency.
4. **Calm:** nothing moves, so reduced motion holds. Light, dark, tiny and image-missing are all covered.
