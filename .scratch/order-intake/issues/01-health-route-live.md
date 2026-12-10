# 01: Health route live on Vercel

**What to build:** A FastAPI service skeleton deployed on Vercel, answering `GET /health` at a public URL. Everything after this ticket keeps that URL working.

**Blocked by:** None (can start immediately)

**Status:** ready-for-agent

Jake runs `! npx vercel login` and links the GitHub repo to a Vercel project when this ticket reaches deploy.

- [ ] [Must] `GET /health` returns 200 `{"status": "ok"}` at the public Vercel URL, with no auth (brief req 5)
- [ ] [Must] The project installs and runs locally with `uv` on Python 3.12, and an HTTP test for `/health` passes
- [ ] [Must] `.env.example` lists `ANTHROPIC_API_KEY`, `DATABASE_URL`, `JWT_SECRET` and `EXTRACTION_EFFORT`, names only
- [ ] [Should] Vercel's request body cap and function duration limit are checked against Vercel's docs, and stated assumption 14 in the spec is updated with what was found
