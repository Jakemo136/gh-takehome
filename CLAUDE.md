# CLAUDE.md

Rules for agents working in this repo. Topic rules live in
`.claude/rules/`. A rule file with `paths:` frontmatter loads when a
matching file is touched, and the rest load in every session.

## How work happens here

- Work from the spec and the tickets. Add no scope beyond them
- Test first: write the failing test, watch it fail, then write the
  code that passes it
- Before changing an existing test, or loosening a check so a test
  passes, stop. Say what you want to change and why, and wait for a yes
- One ticket at a time. A ticket is done when its round trip works and
  its tests pass
- Read code before changing it, and keep it readable: the author has
  to explain and extend this code afterwards

## Secrets

- Never read, print or copy `.env`. Variable names come from
  `.env.example`
- Never write a key, token or password into code, tests, logs or chat

## Subagents

- Use a subagent only for work that is independent of the main thread
- Pick the model for the job: Sonnet to find, Opus to decide

## Agent skills

### Issue tracker

Issues and specs live as local markdown under `.scratch/<feature>/`. See `docs/agents/issue-tracker.md`.

### Triage labels

The five default triage roles, recorded as a `Status:` line in each issue file. See `docs/agents/triage-labels.md`.

### Domain docs

Single-context: `GLOSSARY.md` and `docs/adr/` at the repo root. See `docs/agents/domain.md`.
