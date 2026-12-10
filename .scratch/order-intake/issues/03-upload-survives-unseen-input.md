# 03: Upload survives unseen input

**What to build:** Upload accepts every real PDF a reviewer's client or harness might send and fails clearly on everything else. A PDF Claude can't process still leaves a reviewable Order.

**Blocked by:** 02

**Status:** ready-for-agent

- [ ] [Must] A file whose bytes start with `%PDF-` is accepted whatever content type the client declares (`application/octet-stream` included); anything else returns 415 and creates no Order
- [ ] [Should] A file over 4.4 MB returns 413 with a plain message and creates no Order
- [ ] [Should] The PDF opens leniently (non-strict, empty password when encrypted); only a file whose pages still can't be read returns 422 and creates no Order
- [ ] [Should] When Claude refuses, times out, or returns output that fails validation, the Order is saved with all five Fields null and Flagged with a Reason saying extraction failed, and the response is 201
- [ ] [Should] Server-side refusal fallbacks are on, and the client timeout and retry count fit inside Vercel's function duration
- [ ] [Later] Store the PDF privately and serve it to its owner. Cut because it needs Blob or S3 plus an auth-checked download route; reviewers have Occurrence page numbers meanwhile
