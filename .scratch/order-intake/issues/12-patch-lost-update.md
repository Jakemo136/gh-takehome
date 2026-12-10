# 12: Overlapping PATCHes do not lose an edit

**What to build:** Two PATCHes to different Fields of one Order, arriving together, both land.

**Blocked by:** None. Held until every spec ticket has merged, per the frontier rule for non-Must findings.

**Status:** ready-for-agent

Source: /pr-grade on frontier 2, app/orders.py:108-111. PATCH copies, edits and rewrites the whole JSONB with no row lock or version check.

- [ ] [Later] PATCH locks the Order row (SELECT ... FOR UPDATE) before editing its Fields. Cut because one reviewer edits one Order at a time
