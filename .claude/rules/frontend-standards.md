---
paths:
  - "**/*.tsx"
  - "**/*.jsx"
  - "**/*.css"
---

# Frontend Standards

- CSS Modules + CSS Variables only. No runtime CSS-in-JS
- All tokens defined in `src/styles/tokens.css`; use them
  **exclusively** (see "Design tokens (enforced)" below)
- E2E tests are immutable. Fix components, never tests
- Update `/docs/BUILD_STATUS.md` after any build activity
- Update `DEVLOG.md` with any significant architectural decision
- No emoji in shipped UI. Use the project's SVG icons or type
- Screenshot a visual or responsive change at both breakpoints before
  calling it done, resizing only the dedicated automation window (see
  `browser-automation.md`). If you could not look, say so
- A native `<select>` popup pinned to the viewport's top-left is usually
  Chrome's device toolbar. Check with the toolbar off before building a
  custom dropdown

## Design tokens (enforced)

This applies to **every** CSS edit in this repo, regardless of
which skill or tool is driving (`impeccable`, hand-edits, anything).

When you write or edit a value in any styling property:

- **Tokens only, no raw values.** Spacing, sizing, font-size,
  font-weight, line-height, radius, color, shadow, and z-index resolve
  through a token (`var(--…)`), never a literal. A `gap: 13px` or
  `font-size: 15px` written directly is a defect, not a shortcut.
- **Missing token → add it, don't inline it.** If the value you need
  has no token, add it to `src/styles/tokens.css` with a comment
  explaining the step on the scale, then reference it. Never paste the
  literal into the component as a "just this once."
- **Naming:** `--color-[intent]`, `--spacing-[size]`, `--font-[property]`,
  `--radius-[size]`, `--shadow-[level]`, `--z-[layer]`. Intent-named,
  not value-named (`--spacing-md`, not `--spacing-16`).
- **Scale, don't sprinkle.** New spacing/size values snap to the
  existing scale's rhythm. If you're reaching for a one-off between two
  rungs, that's the signal the design wants an existing rung, not a new
  token.
- **Units are chosen, never defaulted.** Every literal that *does*
  appear (inside a token definition, a `clamp()`, or a fluid `calc()`)
  must be the *intentional* unit for the job per the "Responsive
  sizing" rules below: `rem` for type and token-scale spacing, `em`
  for breakpoints, `%`/`vw`/`vh` for fluid/viewport-relative, `px` only
  for true hairlines (borders, 1px rules). A smorgasbord of mixed units
  with no rationale is the thing this rule exists to prevent.
- **Self-check before finishing a CSS pass:** scan your diff for any
  bare integer/length in a spacing/sizing/typography/color property. If
  one survived, it's either a missing token (add it) or a unit you
  didn't choose on purpose (fix it).

## Responsive sizing: the layout algorithm comes first

Before writing any fluid value, name the thing that is already
negotiating that space. Flex and grid distribute free space on their
own: `justify-content: space-between`, `1fr`, `flex-grow`, and `auto`
margins all resolve at render time using the real content at the real
width, which is information a hand-written formula does not have.

**A `gap` on a `space-between` row is a floor, not the spacing.** At any
width where the row fits, `space-between` is handing out more than the
gap, so the value is invisible; at narrow widths it is pure overhead and
can be what forces a wrap. Enforced by the
`no-unjustified-fluid.py` PostToolUse hook, which blocks a new
`clamp()` on a layout property until it carries a `fluid-ok:` marker
naming the width where deleting it changes the render.

**The delete-test, before the value goes in:** remove it, render, diff
the positions across widths. If nothing moves, it is not load-bearing.
This is cheap — Playwright and the Chrome tools are right there — and
skipping it is how dead `clamp()`s accumulate and make later hand-tuning
miserable.

`clamp()` earns its place on values nothing else is negotiating:
`font-size` above all, `line-height`, and a fixed element's own
dimension. Reach for `ch`/`em` when the value should track content
(`max-width: 65ch`), and a container query when a component should adapt
to its own box.

## Responsive sizing: prefer CSS to JS

For responsive layout and sizing, reach for pure CSS before any JS
measurement. A `ResizeObserver` / `resize` listener that reads
`getBoundingClientRect()` and writes back inline styles to position or
size an element is almost always overpowered for what CSS already does
natively, and it costs a measure/layout/paint cycle per resize plus a
flash of the wrong layout on first paint.

This section is about not reaching for **JS**. It is not a licence to
reach for `clamp()` ahead of the layout algorithm; see above.

- **Once the layout algorithm genuinely cannot express it, use**
  `clamp()`, `min()`, `max()`, and `calc()` mixing units
  (`%`, `vw`, `vh`, `rem`, `px`) for fluid sizes and positions, with
  `@media` for genuine layout *changes* (reflow, reorder, show/hide).
  A value that should track the viewport continuously belongs in a
  single fluid expression, not a stack of breakpoint steps.
- **Mix units to interpolate**: `calc(35% + 8.2vw - 98px)` rides between
  two anchor values across widths; wrap in `clamp()`/`min()`/`max()` to
  pin the endpoints. This collapses a desktop value + a tablet `@media`
  override into one continuous law.
- **Breakpoints in `em`, not `px`.** `em` in a media query resolves
  against the browser default (16px), so the layout also adapts to users
  who raise their default font size, not just page zoom. (768px = 48em,
  1024px = 64em.)
- **Only reach for JS** when the thing you need genuinely isn't
  expressible in CSS: container-relative behavior no `@container` query
  covers, measuring intrinsic content size to feed an animation, or
  syncing to scroll/element geometry that has no CSS equivalent. When you
  do, justify it in the PR: "CSS can't express this because …".
- If you catch yourself adding a resize listener to nudge a value that a
  `calc()` could compute, that's the signal to stop and write the CSS.


## Images: never hairline border + wide shadow

**Do not pair a thin border with a large blurred drop shadow on an image.**
Pick one:

- a hairline border and no shadow (framed artwork, gallery treatment), or
- a soft shadow and no border (a floating object, a card lifting on hover), or
- neither, and separate the image from its ground with the surface ramp.

`border: 1px solid …` plus `box-shadow: 0 20px 50px -25px …` is the default
card treatment that AI-generated layouts reach for by reflex. It reads as a
component library's stock card, not as a deliberate frame, and it shows up on
hero images, testimonial portraits, and product shots across every generated
site. Reviewers spot it immediately.

Shadows on images are legitimate as a **response to state** (hover, drag,
focus), not as default decoration.
