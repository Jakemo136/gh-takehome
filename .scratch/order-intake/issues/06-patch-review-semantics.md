# 06: PATCH review semantics

**What to build:** A reviewer PATCHes the right value into a Flagged Field, and the Order's review state reflects what's still wrong.

**Blocked by:** 04, 05

**Status:** resolved

- [x] [Should] A PATCHed Field's `source` becomes `user`, and its Occurrences stay unchanged
- [x] [Should] PATCH clears missing, conflict and low-Confidence Flags on that Field
- [x] [Should] The Checks run on the PATCHed value; a bad NPI typed by hand is still Flagged
- [x] [Should] `needs_review` is recomputed, and PATCHing all five Fields of a failed extraction with clean values clears it
- [x] [Should] A PATCH body with an unknown Field name or an empty value returns 422
