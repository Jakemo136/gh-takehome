# 15: Upload holds no database transaction during the Claude call

**What to build:** An upload in flight does not keep a Neon connection idle in transaction for the length of the model call.

**Blocked by:** None. Held until every spec ticket has merged, per the frontier rule for non-Must findings.

**Status:** ready-for-agent

Source: /pr-grade on frontier 2, app/orders.py:67. The session `current_user` opened stays in a transaction across `extract()`.

- [ ] [Later] The session is closed or committed before the Claude call and reopened to save. Cut because upload volume is one reviewer
