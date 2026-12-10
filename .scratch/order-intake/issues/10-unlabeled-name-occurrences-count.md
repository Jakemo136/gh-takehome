# 10: Unlabeled name Occurrences still count toward agreement

**What to build:** When the document labels the patient's first and last name in one place and prints a different full name elsewhere, the name Fields are Flagged as a conflict instead of saved clean.

**Blocked by:** None. Held until every spec ticket has merged, per the frontier rule for non-Must findings.

**Status:** ready-for-agent

Source: /pr-grade on frontier 2 (b8b5ee3..3acffee), app/fields.py:45-46. `_name_part` keeps only labeled parts, so "Marie Curie" labeled plus "Pierre Curie" unlabeled saves first name "Marie" unflagged. Ticket 05 compares labeled parts only and would not catch it.

- [ ] [Should] A labeled name plus an unlabeled Occurrence whose full text disagrees leaves both name Fields null and Flagged, quoting each printed name
