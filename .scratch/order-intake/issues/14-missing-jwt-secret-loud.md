# 14: Missing JWT_SECRET fails loudly

**What to build:** A deploy without JWT_SECRET errors at startup instead of answering every request with 401.

**Blocked by:** None. Held until every spec ticket has merged, per the frontier rule for non-Must findings.

**Status:** ready-for-agent

Source: /pr-grade on frontier 2, app/auth.py:70-73. The secret is read inside the try that maps KeyError to 401.

- [ ] [Later] The app refuses to start without JWT_SECRET. Cut because the secret is set in every environment we deploy
