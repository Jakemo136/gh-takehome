# Git

## Conventions

- Conventional Commits: `type(scope): description`
  - Types: `feat`, `fix`, `refactor`, `docs`, `chore`, `test`, `ci`, `perf`
  - Subject line imperative mood, max 50 characters
  - Body wraps at 72 characters, explains why not what
- Keep commits atomic. One logical change per commit
- Branch naming: `type/short-description`
- NEVER use `cd /path && git`. ALWAYS use `git -C /path/to/repo`
- Give each parallel agent its own branch or worktree, and check its
  branch name afterward. Do not switch branches or push while agents
  have uncommitted edits in a shared tree
- **Never edit in a checkout that is on `main`.** Branch or enter a
  worktree first

## Commit message length

- **One body paragraph is usually right. Three is the hard ceiling.**
  If a change needs more, it is more than one commit.
- **Do not narrate the investigation.** How the defect was found, what
  was tried first, which insight made it click, and what a review
  caught: none of it belongs here. A reader running `git log -1` wants
  the change, not its biography.
- **Cut any sentence arguing the change is clever.** The diff makes
  that case or it does not.
- Before writing the body, ask what a reader needs in order to *use*
  this commit: revert it, bisect onto it, or understand why the line
  they are reading exists. Nothing else earns space.

## Workflow

- Work on a branch off `main`. `main` changes only by a merge Jake
  asks for
- Commit after every passing test and every self-contained change.
  Never batch
- A failing test goes in its own commit (`test: ...`), then the code
  that passes it (`feat: ...` or `fix: ...`)
- Put the ticket ID in the commit that closes a ticket
- Run each `git commit` as its own command, with nothing chained after
  it
- Before any claim about remote state, check it with `gh`. Never infer
  it from local git state
