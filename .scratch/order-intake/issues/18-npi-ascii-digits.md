# 18: NPI Checks accept only ASCII digits

**What to build:** An NPI printed with fullwidth or other non-ASCII digits fails the length Check with the right Reason.

**Blocked by:** None. Held until every spec ticket has merged, per the frontier rule for non-Must findings.

**Status:** ready-for-agent

Source: /pr-grade on frontier 3 (923caf3..6fd611f), app/checks.py:138 and the other NPI Checks. Python's \d matches any Unicode digit, so a fullwidth NPI passes length and Luhn and is Flagged only for the issued range.

- [ ] [Later] NPI Checks match [0-9] only. Cut because no real fax has shown non-ASCII digits
