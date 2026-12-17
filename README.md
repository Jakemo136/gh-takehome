# Order intake

An API that reads a faxed DME order PDF with Claude, checks what it read, and saves it as an Order only its owner can see.

Live: https://gh-takehome.vercel.app/docs

The hard part of this brief isn't reading a PDF. Claude does that well. It's what to do when the document is wrong, unclear or contradicts itself, which the sample does on purpose: the patient is 126 years old, the NPI fails its own check digit, and the signature is dated February 30th. This service never fixes a value and never fills one in. It saves what is printed, Flags anything that fails a Check or disagrees with itself, and says why in a plain sentence. A person decides what to do about it.

**Agent session transcripts live in `docs/sessions`**

## Install

You need Python 3.12 via [uv](https://docs.astral.sh/uv/), a Postgres database, and an Anthropic API key.

```
git clone https://github.com/Jakemo136/gh-takehome.git
cd gh-takehome
cp .env.example .env
# fill in ANTHROPIC_API_KEY, DATABASE_URL and JWT_SECRET in .env
uv sync
uv run --env-file .env uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000/docs. Tables are created on first start.

Tests run against a real Postgres. The only fake is the Claude call:

```
TEST_DATABASE_URL=postgresql+psycopg://postgres@localhost:5432/order_intake_test uv run pytest
```

`RUN_LIVE=1` adds one test that sends the sample PDF to real Claude, which costs about $0.04.

## What it does

Try it at https://gh-takehome.vercel.app/docs:

(Click "Try it out" to interact with any endpoint)
1. `POST /auth/register` with an email and password.
2. Click **Authorize** and log in with the same email and password.
3. `POST /orders/upload` with a PDF. The response is the saved Order: five Fields, each with its value, whether it is Flagged, the Reasons, and every Occurrence Claude found with its page, label and Confidence.
4. `GET /orders`, `GET /orders/{id}`, `PATCH /orders/{id}` and `DELETE /orders/{id}` work on your own Orders. Another user's Order id returns 404.

On the sample fax, the five Fields come back like this:

| Field | Value | Flagged because |
|---|---|---|
| Patient first name | null | The name is printed as "Marie Curie" with no first or last label |
| Patient last name | null | Same |
| Date of birth | `12/05/1900` | The patient would be over 120 |
| Ordering provider name | `Arjun Raj D.P.M` | Not Flagged |
| Ordering provider NPI | `9182734556` | The check digit is wrong and the first digit is outside the issued range |

## How it works

1. The upload is accepted only if its bytes start with `%PDF-`, whatever content type the client sends.
2. The PDF goes to `claude-opus-5-5` as a document, with a JSON schema as the required output. Claude returns every place each value appears, exactly as printed, with a 0 to 1 Confidence for each.
3. Pydantic validates the reply against the same schema.
4. Plain Python turns Occurrences into Fields. No Occurrence means null and Flagged. Occurrences that disagree mean null and Flagged, quoting each one. Agreement ignores what doesn't change meaning: case, punctuation, titles and credentials in names, date format, and dashes in an NPI. An agreeing Field keeps the first Occurrence's text as printed. A patient name is split into first and last only where the document labels the parts.
5. Deterministic Checks run on every value: NPI length, Luhn with the `80840` prefix and issued range; date of birth format, real calendar date, not in the future, age 120 or under. A failed Check Flags the Field with a Reason and leaves the value as printed. An Occurrence Claude scores under 0.7 Confidence Flags its Field too, with Claude's own note on what made it unsure as the Reason.
6. The Order is saved with `needs_review` set when any Field is Flagged. If Claude refuses, times out or returns something invalid, the Order is still saved with all five Fields Flagged, so nothing uploaded disappears.
7. A reviewer fixes a value with `PATCH`. The Field becomes `source: user`, its Checks rerun on the new value, and its other Flags clear, so a typed value that passes leaves review and a mistyped NPI stays Flagged.

## Config

| Variable | What it is |
|---|---|
| `ANTHROPIC_API_KEY` | Key for the extraction call; without it an upload returns a 500 that names this variable and saves nothing |
| `DATABASE_URL` | Postgres connection string. Neon's pooled URL in production |
| `JWT_SECRET` | Signs the HS256 login tokens, which last 60 minutes |
| `EXTRACTION_EFFORT` | Claude effort level. Defaults to `medium`, messy PDFs may necessitate `high` pending tests |

## Decisions

- **Claude reads the PDF directly, with no OCR step.** One call handles scans, rotated pages and layout. The cost is that there is no independent second reading to catch a misread.
- **The model transcribes, code decides.** Claude only reports what is printed and where. Agreement, Checks and Flags are plain Python, so every Flag is reproducible and testable without a model. It costs a larger output schema than asking for five values.
- **A Flag is a yes/no plus a sentence, not a code.** New edge cases need no new enum, and the reviewer reads why. The cost is that you can't filter Orders by kind of problem.
- **No guessing at name order.** "Marie Curie" is not split into first and last unless the document labels them. Convention says two bare words are usually First Last, and a comma ("Curie, Marie") almost always means Last, First. That is reasonable, but it is still an assumption about a document that didn't say, and EHR fax headers that print `CURIE MARIE` break it. So both name Fields stay null and Flagged, quoting the printed name. Most real faxes will need a human for the name Fields, which is the price of never saving a swapped name. Treating a comma as a label is the first rule I'd add.
- **Opus 5.5 at medium effort.** On the sample, medium and high returned identical extractions; medium took 6.9 s and $0.041 against 8.6 s and $0.046. That is one document, so the setting is an env var.
- **Another user's Order is a 404, not a 403.** An id reveals nothing about whether it exists.

## Cut from MVP

- **NPPES registry lookup.** It is the only way to catch a wrong NPI that passes every Check, and the first thing I'd add. Cut because it adds a network dependency.
- **Storing the PDF for review.** Needs private blob storage and an authorized download route. Each Occurrence carries its page number meanwhile.
- **Signature date as a sixth Field.** Not one of the brief's five Fields.
- **Listing other clinicians, such as the referring physician.** Context for the reviewer, not a Field the brief asks for.
- **`POST /orders` with a JSON body.** Upload already creates Orders.
- **A frontend.** The brief makes it optional, and `/docs` covers login and upload.
- **Migrations.** `create_all` covers a schema that won't change before hand-in.
- **A Codex code review.** It would've run concurrently at the last step but I missed it - cross-model-family reviews are very useful though.

## Known gaps

- **A plausible misread passes clean.** A smudged `12/06/1900` read confidently is a real date that agrees with itself. Luhn catches nearly all NPI misreads; nothing catches a wrong name or birth date without a second source.
- **Claude can still normalize or invent a value** despite the prompt, and nothing re-reads the document to check. A prompt injection that plants an NPI passing Luhn would be saved.
- **One Order per PDF.** A fax batching two patients becomes one Order with conflicting names.
- **Files over 4.4 MB are refused,** because Vercel caps a request at 4.5 MB. Large phone scans can hit this.
- **Uploading the same PDF twice creates two Orders.**

## What I'd build next

The NPPES lookup first, then PDF storage so a reviewer can see the page an Occurrence came from. Everything else that was found and not built is in [the issues folder](.scratch/order-intake/issues/).
