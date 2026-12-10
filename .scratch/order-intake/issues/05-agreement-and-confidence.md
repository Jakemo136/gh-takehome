# 05: Agreement and Confidence

**What to build:** Occurrences that print the same value differently count as agreement, so only real differences are Flagged. Any Occurrence Claude scored under 0.7 Flags its Field with Claude's own sentence as the Reason.

**Blocked by:** 04 (shares its DOB parser)

**Status:** ready-for-agent

- [ ] [Should] Names compare ignoring case, whitespace, punctuation, honorific prefixes (Dr, Mr, Mrs, Ms, Miss) and credential suffixes; `Dr. Arjun Raj` and `Arjun Raj D.P.M` agree, `Raj` and `Rai` conflict, and middle initials still conflict
- [ ] [Should] DOBs compare as parsed dates (`12/05/1900`, `1900-12-05` and `Dec 5, 1900` agree); unparseable text compares as itself
- [ ] [Should] NPIs compare as digits only
- [ ] [Should] An Occurrence with Confidence under 0.7 Flags its Field, with its confidence note as the Reason
- [ ] [Should] The stored value of an agreeing Field is the first Occurrence's text, exactly as printed
- [ ] [Later] Signature date as a sixth Field. Cut because it isn't one of the brief's five Fields
- [ ] [Later] List other clinicians named in the document for reviewer context. Cut because it's context, not a Field the brief asks for
