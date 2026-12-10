# 17: An empty labeled name part is Flagged as missing

**What to build:** A first or last name the document labels but leaves blank is null and Flagged, not stored as an empty value.

**Blocked by:** None. Held until every spec ticket has merged, per the frontier rule for non-Must findings.

**Status:** ready-for-agent

Source: /pr-grade on frontier 3 (923caf3..6fd611f), app/fields.py:51. A labeled first name "" is saved unflagged, and the name characters Check passes an empty string.

- [ ] [Later] An empty or whitespace-only labeled part is treated as no Occurrence. Cut because Claude has not been seen returning one
