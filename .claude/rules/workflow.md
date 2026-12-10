---
paths:
  - "**/*.{py,ts,tsx,js,jsx,mjs,css}"
---

# Workflow

For every task:
1. Write or update the test, and watch it fail
2. Implement the change
3. Run the relevant test suite
4. Fix any failures
5. Confirm tests pass before marking the task complete

A feature is done when its round trip works: UI to mutation to server to
database and back. Every input persists and reloads, and no UI is left
unwired.

In a worktree, trust the project's typecheck command over an LSP
diagnostic. Editor diagnostics there can name removed worktrees or miss
installed types.
