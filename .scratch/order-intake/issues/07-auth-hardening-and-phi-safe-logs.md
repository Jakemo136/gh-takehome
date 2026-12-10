# 07: Auth hardening and PHI-safe logs

**What to build:** Tokens that are expired, forged or algorithm-swapped are refused, and logs never hold PHI.

**Blocked by:** 02

**Status:** ready-for-agent

- [ ] [Should] Registering an email that already exists returns 409
- [ ] [Should] An expired token, a token with a wrong signature and an `alg: none` token each return 401; decode pins `algorithms=["HS256"]`; tokens expire after 60 minutes
- [ ] [Should] Each request logs request id, User id, route, status, latency, `needs_review` and on failure the failure type
- [ ] [Should] A test uploads the sample and asserts that none of its values, Reasons or the filename appear in the captured logs
