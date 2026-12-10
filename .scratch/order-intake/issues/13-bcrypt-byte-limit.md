# 13: Long passwords fail cleanly

**What to build:** A password over bcrypt's 72-byte limit gets 422 at register and 401 at login, never 500.

**Blocked by:** None. Held until every spec ticket has merged, per the frontier rule for non-Must findings.

**Status:** ready-for-agent

Source: /pr-grade on frontier 2, app/auth.py:25 and :55. `max_length=72` counts characters, not bytes; "é"*40 returns 500.

- [ ] [Later] Register rejects a password over 72 UTF-8 bytes with 422, and login answers 401. Cut because only multibyte passwords near the limit hit it
