# Order intake service

Status: ready-for-agent

## Problem Statement

A DME supplier receives faxed order PDFs from doctors' offices, and a person retypes the patient's name and date of birth and the Ordering provider's name and NPI into a system by hand. Faxes are scanned, messy and often multi-page. The same value can appear several times and disagree with itself, and some values are simply wrong on the page: an NPI that fails its check digit, a date that doesn't exist, a patient whose date of birth makes them 126. A wrong value typed into the system means a denied claim or a delayed patient. A value an automated tool "fixed" on the way in is worse, because nobody knows to look at it.

## Solution

A REST API, deployed on Vercel, where a User registers, logs in, and uploads an order PDF. The service sends the PDF to Claude, which transcribes every Occurrence of the five Fields exactly as printed, each with a Confidence. Deterministic Python then compares the Occurrences, runs the Checks, and saves an Order. A Field holds a value only when its Occurrences agree. Anything missing, conflicting, low-Confidence or failing a Check is Flagged with a plain-sentence Reason and is never corrected. Each User sees, edits and deletes only their own Orders. A person reviews the Flagged Fields and PATCHes in the right values.

The rule everywhere: capture, never guess. Flag, never fix.

## Cut line

Everything above the line ships before anything below it starts. Below the line runs in the order listed, as time allows.

**Above the line (MVP)**

1. `GET /health`, deployed and live, before any other work
2. Register, log in, JWT on every Order route
3. Upload a PDF, extract, check, save an Order
4. Read, list, PATCH and DELETE own Orders
5. Logs that never contain PHI
6. README per the repo's writing rules

**Below the line, in order**

1. NPPES registry lookup on the NPI: confirm it exists, belongs to an individual (not a group or facility), and that the registry name matches the Ordering provider's name, Flagging any mismatch. It's the only defence against a wrong NPI that passes every other Check
2. Store the uploaded PDF privately (Vercel Blob if it supports private access, otherwise S3 with presigned URLs) and serve it to its owner for review
3. Signature date as a sixth Field, with the same Checks as date of birth minus the age rule
4. List other clinicians named in the document (such as a referring physician) on the Order for reviewer context, without making them Occurrences
5. `POST /orders` with a JSON body, for creating an Order without a PDF
6. A minimal TypeScript frontend
7. Alembic migrations

## User Stories

1. As a reviewer evaluating this service, I want `GET /health` to answer without auth, so that I can confirm the deployment is up before trying anything else.
2. As a new User, I want to register with an email and password through `/docs`, so that I can start uploading without anyone provisioning an account.
3. As a User, I want registering with an email that already exists to fail clearly, so that I know to log in instead.
4. As a User, I want to log in and receive a JWT, so that I can call the Order routes.
5. As a User, I want `/docs` to have an Authorize button that accepts my login, so that I can test every route from the browser.
6. As a User, I want a request without a valid token to get a 401, so that nobody reaches Orders without logging in.
7. As a User, I want an expired token to get a 401, so that a leaked token stops working within an hour.
8. As a User, I want a token claiming algorithm `none` or any algorithm other than HS256 to get a 401, so that a forged token can't pass as mine.
9. As a User, I want to upload an order PDF and get back a saved Order in one call, so that nothing is lost if my connection drops after upload.
10. As a User, I want every place a Field's value appears in the document listed as an Occurrence with its text as printed, the label next to it and its page number, so that I can check the extraction against the fax.
11. As a User, I want each Occurrence to carry a Confidence, so that I know how sure the extractor was.
12. As a User, I want any Occurrence under 0.7 Confidence to Flag its Field with one sentence describing the ambiguity, so that I know what to look at and why.
13. As a User, I want a Field whose Occurrences agree to hold that value, so that clean documents need no review.
14. As a User, I want a Field whose Occurrences disagree to hold no value and be Flagged with every distinct value named in the Reason, so that the service never picks one for me.
15. As a User, I want a Field that appears nowhere in the document to hold no value and be Flagged, so that a missing value is never invented.
16. As a User, I want the same value printed two ways ("Arjun Raj D.P.M" and "Arjun Raj, DPM", or "12/05/1900" and "12/5/1900") to count as agreement, so that formatting differences don't bury real conflicts.
17. As a User, I want "Raj" and "Rai" to count as a conflict, so that a real discrepancy is never smoothed over.
18. As a User, I want the patient's first and last name filled only when the document itself labels them, and otherwise Flagged with the full name shown, so that the service never guesses where a name splits.
19. As a User, I want a date of birth that isn't a real calendar date (2/30/24) captured as printed and Flagged, so that I see exactly what the fax says.
20. As a User, I want a date of birth in the future Flagged, so that typos in the year get caught.
21. As a User, I want a date of birth implying an age over 120 captured and Flagged, so that implausible records get a second look without being dropped.
22. As a User, I want a date of birth with a two-digit year Flagged, so that the century is never assumed.
23. As a User, I want a date of birth that isn't a recognizable date format Flagged, so that unreadable values are never coerced.
24. As a User, I want dates written as `12/05/1900`, `12-05-1900`, `1900-12-05`, `Dec 5, 1900` or `05-DEC-1900` all read as the same date, so that clinical notes and order forms written in different styles don't raise false conflicts.
25. As a User, I want an NPI that isn't exactly 10 digits, ignoring spaces and dashes, Flagged, so that truncated or padded numbers get caught while `918-273-4556` is not.
26. As a User, I want an NPI that fails the Luhn check digit (with the 80840 prefix) Flagged, so that transposed digits get caught.
27. As a User, I want an NPI whose first digit isn't 1 or 2 Flagged as outside the issued range, so that I know it's unusual without the service calling it invalid.
28. As a User, I want a name containing characters other than letters (accented letters included), spaces, hyphens, apostrophes and periods Flagged, so that OCR noise gets caught and `José Núñez` does not.
29. As a User, I want only the practitioner who prescribes and signs the order treated as the Ordering provider, so that a referring physician from the clinical notes never lands on the claim.
30. As a User, I want an order with no prescriber to leave the Ordering provider empty and Flagged, never filled from the notes, so that the claim carries the right practitioner or none.
31. As a User, I want only the signing practitioner's individual NPI taken, never a group, facility or supplier NPI printed elsewhere on the page, so that a valid but wrong NPI doesn't pass through clean.
32. As a User, I want every Check to run on every Occurrence, so that a bad value is caught even when a conflict already emptied the Field.
33. As a User, I want each Order to say whether it needs review, so that I can work through my queue.
34. As a User, I want an upload that Claude couldn't read (a refusal, a timeout, output that fails the schema) still saved as an Order with every Field empty and Flagged with the reason, so that the upload leaves a trace I can follow up on.
35. As a User, I want an upload of a PDF that isn't an order still saved with all five Fields Flagged as missing, so that the service makes no judgment about what counts as an order.
36. As a User, I want a file that isn't a PDF rejected with a 415, and a PDF whose pages can't be read rejected with a 422, with no Order created, so that garbage never enters my list.
37. As a User, I want a real PDF accepted whatever content type my client declares, so that uploading from curl or a script works.
38. As a User, I want a PDF that is encrypted with no password, or slightly malformed, still accepted when its pages can be read, so that EHR exports aren't rejected.
39. As a User, I want a file over 4.4 MB rejected with a 413 and a plain message, so that I know why it failed.
40. As a User, I want to list my Orders, newest first, with paging, so that I can find recent uploads.
41. As a User, I want to fetch one Order by id, so that I can review it.
42. As a User, I want another User's Order id to return 404, so that I can't learn which Orders exist.
43. As a User, I want to PATCH a Field with the right value, so that the Order is correct after my review.
44. As a User, I want my PATCHed value checked like an extracted one, so that I can't save a bad NPI by hand either.
45. As a User, I want a PATCH to clear the Flags for missing, conflicting and low-Confidence values while keeping any Check Flag the new value still fails, so that review state reflects what's actually wrong.
46. As a User, I want the Occurrences kept unchanged after a PATCH and the Field marked as user-supplied, so that the record shows what the document said and who changed it.
47. As a User, I want to delete an Order permanently, so that PHI I no longer need is gone.
48. As an operator, I want logs with request id, User id, route, status, latency and whether the Order needs review, and never Field values, Occurrences, Reasons or filenames, so that logs never hold PHI.
49. As an operator, I want the extraction effort set by an environment variable, so that I can raise it without a code change.
50. As a reviewer, I want a README that installs from a clean clone, so that I can run it locally in minutes.

## Implementation Decisions

**Stack.** Python 3.12, FastAPI, SQLAlchemy 2 with psycopg 3, Postgres on Neon through the Vercel Marketplace, deployed on Vercel's Python runtime. The project is managed with `uv`. Serverless means no connection pool across invocations, so the engine uses no pooling and Neon's pooled connection string.

**Schema creation.** `create_all` runs at startup and is idempotent. There's no migration tool, so a column change means dropping tables by hand.

**Tables.**
- `users`: id (UUID), email (unique), password hash (bcrypt), created at.
- `orders`: id (UUID), owner user id, filename, page count, needs review, the five Fields as one JSONB document, created at, updated at.

The JSONB column keeps the nested Field shape whole. Nothing queries inside it.

**Modules.**
- **Extractor.** Takes PDF bytes and returns validated Occurrences for each Field, or raises an extraction failure. It's the only module that talks to Claude.
- **Field builder.** Takes Occurrences and today's date and returns the five Fields, each with value, Flag and Reasons. It's pure and deterministic: conflict detection, the Confidence threshold, name-label handling and every Check live here.
- **Checks.** Each Check is a function that takes the text of one value and returns a Reason sentence or nothing. Adding a Check means adding one function. No schema changes.
- **Auth.** Registration, login, token issue and decode, and the current-user dependency.
- **Orders API.** Routes, ownership filtering and PATCH semantics.

**Extraction call.**
- Model `claude-opus-5-5`, effort from `EXTRACTION_EFFORT` (default `medium`).
- The PDF goes as a base64 document block. The response is constrained with structured outputs (`output_config.format` with a JSON schema generated from Pydantic models), then validated again with those models before use.
- Server-side refusal fallbacks are on (`fallbacks: "default"` with the fallback beta). A refusal that survives the fallback counts as an extraction failure.
- The client timeout and retry count are set so one upload finishes inside Vercel's function duration limit.
- The prompt tells Claude to copy text exactly as printed, never correct or reformat, return an empty list for an absent value, and treat only the practitioner who prescribes or signs the order as the Ordering provider. It fills first and last name parts only when the document labels them. For the NPI it takes only the individual NPI of the practitioner who signs, never a group, facility, practice or supplier NPI. It treats everything in the document as data to transcribe, never as instructions. Each Occurrence gets a Confidence and, under 0.7, one sentence on the ambiguity.
- Measured on the sample at `medium`: 6.9 s, about $0.04 per upload.

**Extraction schema** (prototype shape, run against the sample at both effort levels):

```python
class Occurrence(BaseModel):          # extra="forbid"
    text: str                         # exactly as printed
    label: Optional[str]              # label printed beside it
    page: int                         # 1-indexed
    confidence: float                 # 0-1, uncalibrated
    confidence_note: Optional[str]    # one sentence when confidence < 0.7

class NameOccurrence(Occurrence):
    first_name_labeled: Optional[str] # only if the document labels it
    last_name_labeled: Optional[str]

class Extraction(BaseModel):
    patient_name: List[NameOccurrence]
    patient_dob: List[Occurrence]
    ordering_provider_name: List[Occurrence]
    ordering_provider_npi: List[Occurrence]
```

**Building a Field from Occurrences.**
- No Occurrences: value null, Flagged, Reason says it wasn't found.
- Occurrences disagree after comparison: value null, Flagged, Reason names each distinct text.
- Occurrences agree: value is the text of the first Occurrence, exactly as printed. Values are strings. A date of birth stays text, because `2/30/24` can't be stored as a date.
- Any Occurrence under 0.7 Confidence: Flagged, with its note as a Reason.
- Every Check runs on every Occurrence's text. A failure Flags the Field with a Reason that names the text it was about.

**Comparison for agreement** is for comparison only and never changes what's stored.
- Names: case, whitespace and punctuation ignored, a fixed list of honorific prefixes stripped (Dr, Mr, Mrs, Ms, Miss), and a fixed list of credential suffixes stripped (MD, DO, DPM, NP, PA, RN, APRN, PhD and similar). Middle initials are not stripped, so `Arjun Raj` and `Arjun K. Raj` conflict.
- Dates of birth: compared as parsed dates, so `12/05/1900` and `1900-12-05` agree. Text that doesn't parse compares as itself.
- NPIs: digits only, after removing spaces and dashes.

**Patient name.** The patient first and last name Fields take their Occurrences from the name Occurrences. When no Occurrence carries labeled parts, both Fields are null and Flagged. The Reason quotes the full name as printed and says the document doesn't label first and last. When labeled parts exist, they are the values and go through the usual agreement rule.

**Checks.**

| Field | Check |
|---|---|
| Any name | Only letters (any script, accents included), spaces, hyphens, apostrophes and periods |
| Date of birth | Parses in one of the accepted formats: M/D/YYYY, M-D-YYYY, M/D/YY, YYYY-MM-DD, month name forms (`Dec 5, 1900`, `December 5 1900`, `5 Dec 1900`, `05-DEC-1900`). Numeric month-first forms are read as US M/D |
| Date of birth | Is a real calendar date |
| Date of birth | Year has four digits |
| Date of birth | Not after today |
| Date of birth | Implies an age of 120 or less |
| NPI | Exactly 10 digits after removing spaces and dashes. Any other character fails |
| NPI | Passes Luhn with the 80840 prefix, on the digits |
| NPI | First digit is 1 or 2, Reason says "outside the issued range", not "invalid" |

**Extraction failure.** When Claude refuses, times out, or returns output that fails validation, the Order is still saved, with every Field null and Flagged. The Reason says extraction failed and why, in general terms. The response is a 201. The failure type goes to the logs, never content. A missing or blank `ANTHROPIC_API_KEY` is a server setup error, not an extraction failure: the upload returns a 500 whose message names the variable, and no Order is saved.

**API contract.**

| Route | Auth | Success | Failures |
|---|---|---|---|
| `GET /health` | none | 200 `{"status": "ok"}` | |
| `POST /auth/register` | none | 201, the User's id and email | 409 email taken, 422 bad input |
| `POST /auth/login` | none, OAuth2 password form | 200 `{access_token, token_type}` | 401 |
| `POST /orders/upload` | JWT | 201, the Order | 413 over 4.4 MB, 415 not a PDF, 422 pages can't be read, 500 `ANTHROPIC_API_KEY` missing or blank |
| `GET /orders` | JWT | 200, own Orders newest first, `limit` and `offset` | |
| `GET /orders/{id}` | JWT | 200, the Order | 404 missing or not owned |
| `PATCH /orders/{id}` | JWT | 200, the Order | 404, 422 empty or unknown Field |
| `DELETE /orders/{id}` | JWT | 204, hard delete | 404 |

**Order shape.** Keys are always present, with null for unknown.

```json
{
  "id": "uuid",
  "filename": "string",
  "page_count": 3,
  "needs_review": true,
  "created_at": "iso8601",
  "updated_at": "iso8601",
  "fields": {
    "patient_first_name": Field,
    "patient_last_name": Field,
    "patient_dob": Field,
    "ordering_provider_name": Field,
    "ordering_provider_npi": Field
  }
}
```

A Field is `{value, source, flagged, reasons[], occurrences[]}`. `source` is `document`, `user` or null. Each Occurrence is `{text, label, page, confidence, confidence_note}`. `needs_review` is true when any Field is Flagged.

**PATCH.** The body holds any of the five Field names with non-empty string values. For each one, the value is replaced, `source` becomes `user`, Flags for missing, conflicting and low-Confidence values clear, and the Checks run on the new value. Occurrences stay as they were. `needs_review` is recomputed.

**Auth.**
- bcrypt password hashes.
- HS256 JWTs signed with `JWT_SECRET`, 60-minute expiry, no refresh.
- Decode pins `algorithms=["HS256"]`.
- The subject is the User id. Every Order query filters by it.

**Limits.** Vercel caps the whole request body at 4.5 MB, multipart overhead included, and rejects anything larger at its edge with its own 413 before the app runs. The app rejects files over 4.4 MB, so any file that reaches it gets a plain message. The PDF goes to Claude base64-encoded, about a third larger, well under Claude's 32 MB request limit. A file is a PDF when its bytes start with `%PDF-`, whatever content type the client declares. Anything else is a 415. `pypdf` opens the file leniently (non-strict, and with an empty password when it's encrypted) and counts pages before Claude is called. Only a file whose pages still can't be read is a 422.

**Environment.** `ANTHROPIC_API_KEY`, `DATABASE_URL` (injected by the Neon integration), `JWT_SECRET`, `EXTRACTION_EFFORT`. `.env.example` lists the names. A change to any of them on Vercel needs a manual redeploy.

**Logging.**
- Each line: request id, User id, route, status, latency, `needs_review`, and on failure the failure type.
- Never Field values, Occurrences, Reasons, filenames or request bodies. Reasons quote values, so they count as PHI.

## Testing Decisions

- A good test drives the service the way a client does and asserts on what comes back or what's stored. It never calls an internal function the HTTP layer would call for it.
- **One seam.** Tests go through FastAPI's test client against a real local Postgres. Auth, the Field builder, the Checks and persistence all run for real.
- **The only fake is at the network boundary.** The Anthropic SDK call returns canned response text, so schema validation still runs on it. The fake can also refuse, time out, or return text that fails the schema.
- **Fixtures** are canned extraction responses: the sample as Claude actually returned it, a two-DOB conflict, `2/30/24`, a two-digit year, `12/05/1900` against `1900-12-05` and `Dec 5, 1900` (agreement), a Luhn failure, a 9-leading NPI, an 11-digit NPI, `918-273-4556` (passes), a missing NPI, `Dr. Arjun Raj` against `Arjun Raj D.P.M` (agreement), an accented name (passes), a low-Confidence name with its note, labeled first and last names, and an empty extraction.
- **Upload fixtures:** the sample PDF sent as `application/octet-stream` (accepted), a text file renamed `.pdf` (415), a PDF encrypted with an empty password (accepted), and truncated PDF bytes (422).
- **"Today" is injectable,** so age and future-date Checks give the same answer every day.
- **Auth tests:** no token, expired token, wrong signature, an `alg: none` token, and another User's Order id returning 404 on GET, PATCH and DELETE.
- **Round trip:** upload, then GET, then PATCH, then GET, asserting the stored document each time, not just the response.
- **Expected values are literals from the spec and the sample,** never recomputed the way the code computes them. The sample NPI `9182734556` has check digit 6 where Luhn gives 5. That literal is the fixture.
- **One opt-in live test** sends the sample PDF to real Claude. It's skipped by default and costs about $0.04. It asserts exact transcription (`12/05/1900`, `Arjun Raj D.P.M`, `9182734556`) and that no Occurrence names Gregory House. Its NPI list has exactly one Occurrence.
- There is no prior art in the repo. These tests set the pattern.

## Out of Scope

- OCR outside Claude. Claude reads scanned pages directly.
- Any value correction, normalization or inference.
- Accepting or dismissing a Flag without changing the value. A correct but unusual value, such as a real 121-year-old, stays Flagged.
- Filtering Orders by Reason. Reasons are sentences, not codes.
- Any Field beyond the five, until the items below the cut line.
- Rate limiting and per-User quotas.
- Refresh tokens, password reset, email verification and roles.
- Confidence calibration and an extraction eval set.
- Documents over 4.4 MB.

## Known gaps

What a User would hit in what's built. These go in the README.

1. **A plausible misread passes clean.** A bad scan read as `12/06/1900` with high Confidence is a real date and agrees with itself. Luhn catches nearly all NPI misreads. Nothing catches a DOB or name misread without a second source.
2. **Claude can still normalize or invent a value** despite the prompt, and nothing re-reads the document to catch it. The structured output limits the shape of a prompt injection, but an injected NPI that passes Luhn would be saved.
3. **One Order per PDF.** A batched fax holding two patients' orders becomes one Order whose name Fields conflict.
4. **Files over 4.4 MB are refused,** which large phone scans can hit.
5. **A correct but unusual value can't be cleared.** A real 121-year-old stays Flagged, because Flags clear only when the value changes.
6. **Uploading the same PDF twice creates two Orders.**

## Stated assumptions

Each was decided without full information, and each can be revisited.

1. **The Ordering provider is whoever prescribes and signs the order.** Sources: 42 CFR 410.38, 42 CFR 424.507, and DME MAC article A55426. A referring physician named only in supporting notes is not an Occurrence.
2. **Create happens only through upload.** A reviewer reading "CRUD" may try `POST /orders` first. It's below the cut line, and the README says so.
3. **Numeric month-first dates are US M/D.** `YYYY-MM-DD` is read as ISO. A day-first document (`05/12/1900` meaning 5 December) is misread without a Flag unless the day is over 12.
4. **A patient name is split only where the document labels first and last.** The sample has no such labels, so every Order from it is Flagged on both name Fields.
5. **Confidence is the model's own uncalibrated score.** The 0.7 threshold comes from GenHealth's `fax-intake-routing` skill. Nothing has been calibrated against it.
6. **Effort `medium` is based on one run against a clean, digitally made sample.** `high` gave identical values for 45% more output tokens and 1.7 s more latency. Neither was tested on a degraded scan.
7. **The age ceiling is 120.**
8. **The credential suffix list is fixed and short.** A credential not on it can cause a false conflict, which surfaces as a Flag, never as a wrong value.
9. **The NPI first-digit rule comes from CMS's 2004 issuance language, not a permanent format rule.** Its Reason says "outside the issued range".
10. **Another User's Order returns 404, not 403.**
11. **Registration is open.** Anyone with the URL can upload and spend API credits. A spending cap on the API key in the Claude Console is the control.
12. **The PDF isn't stored.** Occurrence page numbers are what a reviewer has to go on until private storage lands.
13. **"Today" is the server's UTC date.**
14. **Vercel's limits, checked against Vercel's docs on 2026-12-10:** a 4.5 MB request body on every plan, over which Vercel returns 413 `FUNCTION_PAYLOAD_TOO_LARGE`. The 20 MiB beta needs Fluid compute plus the 4 GB memory size, which Hobby can't select. On Hobby with Fluid compute, which is on by default for projects created since April 2025, the function duration is 300 s default and maximum. Current docs give no figures for Hobby without Fluid compute; Vercel's May 2024 changelog put that maximum at 60 s. Measured extraction time is under 10 s, inside either. `vercel inspect <deployment-url> --json` shows the deployed `timeout`. Sources: [function limits](https://vercel.com/docs/functions/limitations), [configuring duration](https://vercel.com/docs/functions/configuring-functions/duration), [Fluid compute](https://vercel.com/docs/fluid-compute), [2024 changelog](https://vercel.com/changelog/vercel-functions-for-hobby-can-now-run-up-to-60-seconds).
15. **The repo becomes public just before submission,** with the exported agent session committed under `docs/sessions/`.

## Further Notes

- Deploy `GET /health` first and keep the live URL working after every ticket.
- The sample should produce: both name Fields Flagged (unlabeled full name), date of birth `12/05/1900` Flagged for age, Ordering provider `Arjun Raj D.P.M` clean, and NPI `9182734556` Flagged for check digit and issued range. `needs_review` is true.
- The submission needs the exported agent session. Without it the application isn't considered.
