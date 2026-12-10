# 02: Tracer bullet: register, upload, get a saved Order, read it, delete it

**What to build:** The whole path at its simplest, live. A User registers and logs in through `/docs`, uploads a PDF, and gets back a saved Order holding the five Fields and their Occurrences as transcribed by Claude. The User can list, read, PATCH and delete their own Orders and no one else's. Real Claude, real Neon, deployed.

Field building is basic here: no Occurrence means null and Flagged; Occurrences whose text differs exactly means null and Flagged; a patient name without first/last labels leaves both name Fields null and Flagged with the full name quoted. Depth (agreement rules, Confidence, Checks) comes in later tickets.

This is the riskiest ticket: the Anthropic SDK, multipart parsing, Neon from serverless functions and an Opus call inside Vercel's time limit all meet here for the first time.

**Blocked by:** 01

**Status:** ready-for-agent

Jake adds Neon from the Vercel Marketplace and sets `ANTHROPIC_API_KEY` and `JWT_SECRET` in Vercel when this ticket reaches deploy. An env change needs a manual redeploy.

- [ ] [Must] A User registers and logs in through `/docs` and receives an HS256 JWT; every Order route without a valid token returns 401 (brief req 4)
- [ ] [Must] `POST /orders/upload` sends the PDF to `claude-opus-5-5` with structured output at `EXTRACTION_EFFORT`, validates the result with Pydantic, saves an Order owned by the caller and returns 201 with five Fields and their Occurrences (brief reqs 1 and 2)
- [ ] [Must] A Field with no Occurrence is null and Flagged with a Reason; Occurrences that differ leave the Field null and Flagged naming each value; an unlabeled patient name leaves first and last null and Flagged. No value is ever guessed (brief req 3)
- [ ] [Must] `GET /orders`, `GET /orders/{id}`, `PATCH /orders/{id}` (replace a Field value) and `DELETE /orders/{id}` work on the caller's own Orders; another User's Order id returns 404 on each (brief reqs 1 and 4)
- [ ] [Must] Uploading the sample PDF on the live URL returns a saved Order, and reading it back returns the same Order (brief req 5)
- [ ] [Should] An opt-in live test sends the sample to real Claude and asserts `12/05/1900`, `Arjun Raj D.P.M` and `9182734556` exactly as printed, no Occurrence naming Gregory House, and exactly one NPI Occurrence
- [ ] [Later] `POST /orders` with a JSON body. Cut because upload already satisfies create in the brief
