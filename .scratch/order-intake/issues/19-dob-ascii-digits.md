# 19: DOB formats accept only ASCII digits

**What to build:** A date of birth printed with non-ASCII digits is Flagged as unreadable instead of passing clean.

**Blocked by:** None. Held until every spec ticket has merged, per the frontier rule for non-Must findings.

**Status:** ready-for-agent

Source: /pr-grade on frontier 3 (923caf3..6fd611f), app/checks.py:20-24. The DOB patterns use \d, so a fullwidth date passes every Check.

- [ ] [Later] DOB patterns match [0-9] only. Cut because no real fax has shown non-ASCII digits
