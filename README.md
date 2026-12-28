<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/logo/calm-mark-dark.svg">
  <img src="./assets/logo/calm-mark.svg" alt="calm" height="96">
</picture>

# calm

A small, strict way of building software that leaves people alone.

It's a set of rules, a look and a voice, for a person or an AI assistant to follow.
No streaks, no badges, no red, no infinite anything.
You look, and you leave.

| Loud | Calm |
| :-- | :-- |
| 3 tasks overdue! | A few things have been waiting; none of them are on fire. |
| Error: sync failed | That didn't come together this time. It'll try again later. |
| You haven't opened this in 5 days | Nothing at all. Silence is kinder than a counter. |

You can see it on [Firefox](https://github.com/therealshakil/calm-firefox),
[GitHub](https://github.com/therealshakil/calm-github),
[Hacker News](https://github.com/therealshakil/calm-hackernews)
and [a whole Linux desktop](https://github.com/therealshakil/calm-desktop).
The rest are in [`CALMED.md`](./CALMED.md).

## Install

There are two ways in, and both are easy to undo.

**For one project.**
Add an `AGENTS.md` that points here.
Take all of calm, or name the parts you want and keep your own look for the rest.
The text to copy is in [`ADOPTING.md`](./ADOPTING.md).

**For everything you do with an AI assistant.**
Paste [`ONBOARDING.md`](./ONBOARDING.md) into Claude Code or Antigravity CLI and say "set me up".
It goes one step at a time, and you can stop after any of them.

## Use

You work as normal. A few things change.

- Work that's easy to undo goes ahead, and you hear about it after.
- Work that's hard to undo waits.
  You get one question, then a short spec that only you can lock.
- Anything visual comes out in calm's look, in light and dark.
- Say "council this" before a hard decision, and independent advisors argue it out.

## What's here

- [The Constitution](./CONSTITUTION.md), the rules everything else answers to
- The look: [identity](./docs/identity.md), [colours and type](./tokens.css), [logo](./assets/logo/001-logo.md)
- [The voice](./docs/calm-language.md), with more rewrites like the ones above
- The way of working: [day to day](./AGENTS.md), [research](./docs/research-method.md), [specs](./docs/specs/README.md)
- [Skills](./.agents/skills/) for your assistant
- [A terminal theme](./assets/terminal/README.md) and [ASCII art](./assets/drift/)
- [Apps](./apps/), still in progress

## Licence

MIT, see [`LICENSE`](./LICENSE).
The bundled fonts keep their own [SIL Open Font Licence](./assets/fonts/OFL.txt).
