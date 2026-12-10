# 08: Submission

**What to build:** Everything the brief requires at hand-in: a live URL, a public repo, the exported agent session, and a README a reviewer can use in ten minutes.

**Blocked by:** 01, 02, 03, 04, 05, 06, 07

**Status:** ready-for-agent

- [ ] [Must] The agent session is exported and committed under `docs/sessions/` (the brief disqualifies without it)
- [ ] [Must] The repo is public, and `.env` and the PDFs are not tracked
- [ ] [Must] After the final deploy, the live URL passes `/health` and a sample upload round trip
- [ ] [Should] The README follows `.claude/rules/writing.md`: install, what it does, how it works, config, decisions, Cut from MVP (every Later ticket item with its reason, plus NPPES first), Known gaps (the spec's six), what I'd build next
- [ ] [Later] A frontend. Cut because the brief makes it optional and `/docs` covers auth and upload
- [ ] [Later] Alembic migrations. Cut because `create_all` covers a schema that won't change before hand-in
