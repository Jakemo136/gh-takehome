# 11: First start on an empty database cannot race itself

**What to build:** Two serverless cold starts against a fresh database both create the tables without one of them failing.

**Blocked by:** None. Held until every spec ticket has merged, per the frontier rule for non-Must findings.

**Status:** ready-for-agent

Source: Seen live on the first frontier 2 deploy: concurrent `create_all` raised UniqueViolation on pg_type for `users` and the first register returned 500. Only an empty database is exposed.

- [ ] [Should] Table creation at startup is serialized (for example a Postgres advisory lock), and two concurrent startups on an empty schema both succeed
