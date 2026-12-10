---
paths:
  - "**/*.{py,ts,tsx,js,jsx,mjs,css}"
---

# Code Economy

Write the shortest implementation that fully solves the problem and
stays readable, extensible, and maintainable. Short is the *result* of
choosing well, not a thing to optimize directly.

## What is being minimized

**Moving parts, not characters.** Count:

- files a reader must open to understand the change
- new abstractions, layers, and indirections introduced
- new dependencies added
- pieces of state that can drift out of sync
- concepts someone must hold in their head to modify it safely

A 40-line function with no stored state beats a 15-line function plus
a database column, a save hook, and a backfill script.

## Not economy

These trade the reader's time for the author's. They are not economy:

- single-letter or cryptic names
- dense one-liners, clever operators, nested ternaries
- removing error handling, validation, or types
- removing tests
- stripping comments that explain *why*
- collapsing distinct concerns onto one line to lower the line count

If a change makes the diff shorter but the code harder to read, it is
the wrong change.

## Order of preference

Work down this list. Stop at the first level that solves it:

1. **The platform already does this.** Check before building. Query
   arguments, built-in blocks, stdlib functions, framework hooks.
2. **This codebase already does this.** Search for an existing helper
   before writing a new one.
3. **Configuration or data expresses it**, not code. A table, a map,
   a schema entry.
4. **New code**, and then the smallest amount that fits the seams
   already there.

Level 1 is skipped most often and pays the most. Verify what the
platform actually does rather than assuming it can't.

## Extensible does not mean speculative

The most extensible code is small and obvious, because small obvious
code is cheap to replace. A generic system built for futures nobody
requested is *more* code and *harder* to change than the direct
version.

Build for the case in front of you. Leave clean seams. Do not build
the plugin architecture until there is a second plugin.

## Signals you are over-building

- a wrapper whose only job is to call one other thing
- an interface or base class with exactly one implementation
- a configuration option nobody asked for
- a helper called from exactly one place
- a new dependency for something the platform already does
- parallel state that must be kept in sync with the real state

## Deletion counts as delivery

When a simpler approach makes existing code redundant, removing it is
part of the task, not a follow-up. Report it as work done.

Inside a git repo with the work committed, deleting is a normal edit.
Outside one, the removal rule in `behavior.md` applies. Ask first.

## Reporting an implementation

When proposing or delivering, state what it reuses and what it adds:
"one filter function, no stored state" or "three files, adds a
dependency." This makes the cost visible and comparable, and surfaces
over-building before it lands rather than at review.

## When a smaller design and a correct one conflict

- Check what the platform already does before adding a layer.
- **Fewest moving parts is the goal; correctness is the gate.** When a
  smaller design and a correct one conflict, correctness wins and the
  extra parts are earned.
- Test your own economy claims against real data. The appealing
  conclusion there was the wrong one.
