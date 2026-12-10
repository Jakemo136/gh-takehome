---
paths:
  - "**/*.ts"
  - "**/*.tsx"
  - "**/*.js"
  - "**/*.jsx"
  - "**/*.mjs"
  - "**/*.py"
---

# Code Comments

Keep comments minimal. A comment must earn its place by adding context
the code itself cannot convey.

## Add a comment only when

- **Why, not what.** The reasoning behind a non-obvious choice: a
  workaround, a trade-off, an order-dependency, a deliberate deviation
  from the obvious approach.
- **Non-local context.** A constraint, invariant, or gotcha that isn't
  visible from reading this code alone (e.g. "must match the cascade
  invariant in naps.test.ts", "Firestore rejects undefined").
- **Pointers that aid navigation.** Rule refs (R5.6), ADR links,
  `DOMAIN.md` anchors, ticket/PR refs. These survive; keep them.
- **Surprises.** When behavior contradicts what a reader would assume,
  document the surprise.

## Do NOT comment

- **What the code plainly does.** If reading the line explains it, the
  comment is noise. `// increment counter` above `count++` is deletion-worthy.
- **Restating names.** A comment that paraphrases the function/variable
  name adds nothing. Improve the name instead.
- **Section dividers and narration.** `// --- setup ---`,
  `// now we loop over the items`. Structure the code instead.
- **Commented-out code.** Delete it; git remembers.
- **Explanations inside tests.** The `it(...)` name and descriptive
  fixture names carry the what and the why.

## Default

When unsure, leave it out. Prefer a clearer name or smaller function
over a comment that explains a confusing one. Comments are a last resort
after expressive code, not a substitute for it.

This complements `behavior.md` ("do not add code beyond what was asked").
