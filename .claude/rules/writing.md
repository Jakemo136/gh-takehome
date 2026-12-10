# Writing

Applies to the README, the spec, tickets, commit messages, PR bodies and code comments.

## Punctuation: no em dashes, ever

**Never use an em dash (—).** Not in chat, not in code comments, not in
commit messages, not in generated documents, not in anything written for
Jake or on his behalf. En dashes (–) are out too. Hyphens in compound
words and date ranges are fine. Parentheses are fine for a genuine
aside, but not as a dash in disguise.

**When you find yourself reaching for an em dash, REWRITE THE WHOLE
SENTENCE.** The em dash is a symptom: it means two ideas got welded
together instead of being said cleanly.

Rewriting has more than one shape, and picking the wrong one trades
this tell for a worse one. A subordinate clause, a comma, or a colon
are all fine when the second idea genuinely qualifies the first. What
to watch for is the reflex repair: two short balanced sentences,
which lands straight in the antithesis pattern the Register section
caps. Splitting in two is right when the ideas are genuinely
separate, and wrong when it's just the cheapest way to delete the
dash.

Why: it is one of the loudest AI-writing tells, and Jake is deliberate
about not sounding machine-written. This is absolute, not a preference
to weigh against flow.

## Writing: cut the AI tells

Always on. Applies to chat, code comments, commit messages, PR bodies,
docs, and anything written for Jake or on his behalf.

Two jobs, and skipping the second is the common failure. Remove the
patterns below, then check the result still has a voice. Sterile and
voiceless is as obvious a tell as flowery.

Before finishing any piece of writing, ask once: what about this reads
as machine-written? Fix what that turns up.

### Voice

Scope this by how a thing gets read, not by what kind of file it is.

**Prose read start to finish gets voice.** Design and scope docs,
DOMAIN.md, RFCs, PR bodies, DEVLOG entries, articles, and explanations
in chat. The reader is being walked through an argument, and a flat
neutral survey is worse at that than a person with a view.

**Reference material read by scanning does not.** Install steps, API
reference, runbooks, checklists, tables, and rules files like this one.
Predictable parallel structure is the whole value there. Varying the
rhythm and letting the structure go uneven makes a runbook harder to
use. A single README often contains both kinds, so scope it by section.

**Commit messages follow `.claude/rules/git.md`.** Nothing here loosens
it.

**Code comments have no voice.** Why, not what.

Two items below are accuracy rather than voice, and apply everywhere
including commit messages: be specific, and say the complicated thing.

"Let some mess in" permits uneven structure. It never permits padding.
Length still comes from what the piece needs.

- Have an opinion. React to the facts rather than listing pros and cons
  neutrally.
- Vary sentence length. Short ones. Then longer ones that take their
  time and earn the space.
- Say the complicated thing. "Impressive and a little unsettling" beats
  "impressive."
- "I" is fine. First person is not unprofessional.
- Be specific. Not "this is concerning" but the actual thing that is
  concerning, named.
- Let the structure be a little uneven. Perfectly parallel sections read
  as generated.

### Words

- **AI vocabulary.** additionally, crucial, delve, enduring, enhance,
  fostering, garner, interplay, intricate, landscape (abstract),
  pivotal, showcase, tapestry (abstract), testament, underscore,
  vibrant. Use the plain word.
- **Plain word beats fancy synonym.** utilize → use. leverage → use.
  facilitate → help. numerous → many. in the event that → if.
- **Fancy ways to say "is."** serves as, stands as, boasts, features.
  Say "is" or "has."
- **Filler.** "in order to" → "to". "due to the fact that" → "because".
  "it is important to note that" → delete.
- **Puffery.** pivotal moment, testament to, evolving landscape, setting
  the stage for, indelible mark, deeply rooted. Say what happened.
- **Promotional adjectives.** nestled, vibrant, breathtaking,
  groundbreaking, renowned, stunning, must-visit. Describe it neutrally.
- **Adverbs propping up weak verbs.** "runs quickly" → "is fast" or the
  measured number. "significantly improves" → the delta. If the adverb
  is load-bearing, the verb is wrong.
- **Hedge stacks.** "could potentially possibly be argued that it might"
  → "may".
- **Abstract metaphor nouns.** substrate, wedge, vector, locus, vantage,
  nexus, bedrock, modality, paradigm, endgame, north star, flywheel,
  gold-plating, ratchet, and evacuate (for moving code). Substrate →
  base. Wedge in → add. Vector → way. Gold-plating → more than the job
  needs. Evacuate → move out. Keep a word like primitive, surface, or
  harness when it is genuinely the field's name for the thing; cut it
  when it is decoration.

### Sentences

- **Active voice.** Catch "is/are/was/were + past participle" and name
  the actor. "Queries are validated" → "the compiler validates queries."
  Passive is fine when the actor is unknown or truly does not matter.
- **One idea per sentence.** If the reader has to backtrack to parse it,
  split it or drop clauses.
- **Say what it does, not how it feels.** "The database stays close at
  hand" and "SQL you can read" name a feeling. Name the mechanism or the
  number instead: "`.toSQL()` returns the exact string sent to the
  database", "a column rename fails the build." If you cannot restate a
  sentence as a concrete fact, instruction, or number, cut it. Second
  check: if the sentence would fit unchanged in another project's docs,
  it says nothing about this one.
- **Synonym cycling.** Protagonist, main character, central figure, hero
  in one passage. Pick one and repeat it.
- **False ranges.** "from X to Y" where X and Y are not on a scale. List
  the items.
- **Superficial -ing tails.** "highlighting...", "ensuring...",
  "reflecting...", "showcasing...". Delete, or replace with the real
  detail.
- **Vague attribution.** "Experts believe", "industry reports suggest",
  "some critics argue". Name the source or cut the claim.
- **Formulaic adversity.** "Despite challenges, X continues to thrive."
  Give the specific fact.
- **Generic conclusions.** "The future looks bright." State the actual
  plan or number, or end without a wrap-up.

### Punctuation and formatting

- **Boldface.** Do not bold every proper noun or acronym.
- **Inline-header lists.** The tell is a bold label plus colon that
  restates the line: "**Performance:** Performance improved..." Make it
  prose. A bold lead-in ending in a period, naming the item, followed by
  genuinely new detail ("**Schema in TypeScript.** Tables live in one
  file.") is fine.
- **Sentence case headings**, not Title Case.
- **No decorative emoji** in headings or bullets.
- **Straight quotes**, not curly.
- **Percentages** take the symbol: "50%", never "50 percent".
- **READMEs** follow Standard Readme order: one-line description, intro,
  install, what it does, how it works, config. Voice goes in the intro
  only. A take-home README adds the sections under "README" below.

### Chat artifacts

- No "I hope this helps!", "Let me know if...", "Of course!",
  "Certainly!", "Found the smoking gun!"
- No cutoff disclaimers. "While specific details are limited..." Either
  find the source or drop the claim.
- No name-dropping outlets or tools without saying what they actually
  said or did.
- **Name what a number is.** Every `#N` gets its kind in front: "issue
  #181", "PR #194", "run #35888943419". A bare `#181` is ambiguous
  because GitHub shares one sequence between issues and PRs. Applies to
  chat, reports, commit messages, and PR and issue bodies.

Adapted from cursor/plugins pstack `unslop` skill, 2026-08-19.

## Written deliverables

- Match the length of written deliverables, especially Markdown files,
  to what the task needs. Cover the substance; do not pad with
  filler sections, redundant summaries, or boilerplate.
- Files written to disk drift longer than chat responses do. Brevity
  in conversation does not carry over to documents.
- Vision, scope, and blueprint docs stay about one screen per section:
  the decision first, one sentence of rationale, tables over
  paragraphs. Specs may run longer.
- When editing an existing doc, amend in place rather than appending.
  Don't open a new section for something an existing one covers,
  don't restate context already present in the document, and don't
  leave the superseded version sitting alongside the new one.

## README

Written for a reviewer who has ten minutes and has never seen the repo.
Standard Readme order comes first, then four sections a take-home adds.

- Install starts from a clean clone, with the key in `.env` as the first
  path
- What it does is shown as about four steps to try
- How it works is the request flow in numbered steps
- After config come decisions, cut from MVP, known gaps and what I'd
  build next, in that order
- Decisions: about five, each with the tradeoff it made
- Cut from MVP holds what was left out on purpose, each with one line
  on why
- Known gaps holds only what a user would hit in what was built, at
  most six bullets
- No item appears in both Cut from MVP and Known gaps
- No ticket numbers, and no must, should or later. Link the issues
  folder once for everything else
- No table cell longer than one sentence
- Nothing about how the build went
- About three screens
