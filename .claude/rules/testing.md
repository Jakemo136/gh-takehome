---
paths:
  - "**/*.test.*"
  - "**/*.spec.*"
  - "**/tests/**"
  - "**/__tests__/**"
  - "**/test_*.py"
---

# Testing Discipline

Tests are only valuable when they produce signal that the system
works. The fastest way to make a test produce NO signal is to mock
the thing being tested, or assert things the type system or React
already guarantees.

## Anti-patterns: do not do these

### Never mock the unit under test
If a test file is named for a function or component, that function or
component MUST run for real. The audit's P0 example: `page.test.tsx`
mocked `startNewDay` and asserted on render only. The click handler
that calls `startNewDay` was never triggered. Any wiring bug between
click and call was invisible.

### Never mock critical-path functions you control
Critical-path = writes to persistent storage, defines a rule the
engine consumes, carries security/auth state, or contains business
logic the test claims to verify. Mock these only at TRUE external
boundaries (network SDK calls, browser APIs). Inside your own
codebase, mocking a repository function in a hook test means the
hook→repo wiring is silently untested.

### Never assert things the type system or React guarantee
| Anti-pattern | What it proves | What it doesn't |
|---|---|---|
| `expect(out.daycare).toBeDefined()` | typed object is present | nothing; TS already said so |
| `expect(out.daycare.enabled).toBeDefined()` | typed boolean is present | nothing; `false` is defined |
| `expect(result.current !== first).toBe(true)` after `rerender()` | React re-rendered | nothing; guaranteed by state semantics |
| `expect(mockFn).toHaveBeenCalled()` without `toHaveBeenCalledWith` AND without a downstream assertion | something fired | nothing about what fired |

Replace with concrete value assertions. `expect(out.daycare.enabled).toBe(false)`
is one extra token and proves the default is what you expect.

### Never assert presence when the user sees behavior
Assert what the user sees or what the code did: `toBeVisible()`,
`toHaveTextContent()`, `toHaveBeenCalledWith()`. Never
`.toBeInTheDocument()`, which passes for a hidden element. In Playwright,
`await expect(locator).toBeVisible()`.

### Never set a timeout above 5 seconds
No assertion or `waitFor` timeout above 5,000 ms. If 5 seconds is not
enough, the assertion or the code path is wrong.

### Never recompute the expected value

A value derived the way the code derives it passes by construction and can
never disagree with the code: `expect(add(a, b)).toBe(a + b)`, a hand-worked
snapshot, a constant asserted equal to itself, arithmetic on the fixture's own
literals instead of a call to the thing under test.

Expected values must come from somewhere independent: a known-good literal, a
worked example, the spec. The mock-based recovery below cannot see this,
because none of these mock anything.

### Never mock the engine when testing engine wiring
A hook that composes engine + context belongs in tests that exercise
the REAL engine with REAL inputs. Asserting that the hook called
`projectDay()` with the right shape proves the wiring; asserting on
the MOCKED engine's output proves nothing about either layer. If the
hook passes garbage to the engine, a mock will happily accept it.

## Patterns: do these

### Seam coverage
When A's unit tests pass and B's unit tests pass, the integration
A→B is still untested. Write at least one test that exercises A then
B with REAL implementations of both. Canonical example:
"button click → repo call → hook subscription fires → page re-renders
past gate". Six unit tests can all pass while the chain is broken
anywhere along the way.

### Invariant tests
For system properties that hold across many scenarios (e.g.,
`wake_window(N).endTime === nap(N).startTime` regardless of nap
lifecycle), write one test block that walks multiple scenarios and
asserts the invariant programmatically. Adds high-leverage signal:
any future rule change that breaks the invariant fails CI on the
specific failing scenario.

### The "surprise" loop
When you replace a mock with the real implementation, your first
assertion will probably FAIL because the mock returned something
convenient and reality is more nuanced. **That failure IS the signal.**
The previous mocked assertion was telling you nothing.

Two outcomes:
- The reality is correct, your expectation was naive → update the
  assertion to match reality, document the surprise in the comment.
- The reality is wrong → you just surfaced a real bug. Triage as
  separate PR if substantive, inline fix if trivial-and-related.

### Network-boundary mocking
Mock at the TRUE external boundary (Firestore SDK calls, `fetch`,
browser APIs) using tools designed for that layer:
- MSW for HTTP
- Firebase Rules Test Environment for Firestore (real emulator)
- `vi.useFakeTimers()` + `vi.setSystemTime()` for time
- jsdom for DOM
Don't intercept your own module exports unless you're testing the
INTERCEPTION (rare).

### Round-trip tests for write-path bugs
When fixing a bug in how data is persisted, add a test that walks
the FULL round-trip: function-under-test → write → re-read → assert
downstream invariant. A putdown bug shipped because
`formToEvent` unit tests passed and engine unit tests passed but no
test bridged them. The round-trip would have caught it pre-merge.

## Recovery: auditing an existing suite

When you suspect a suite is theater:

1. List every `vi.fn()`, `vi.mock(`, `vi.mocked(` in the file.
2. For each mocked function defined in this project, ask: is there
   ALSO a real-implementation test for the same flow somewhere? If
   no real-impl test exists, the suite is mocking-only.
3. Replace one mock at a time with the real impl. Run the test:
   - **Passes immediately** → previous assertion was probably theater;
     tighten it to mean something specific.
   - **Fails** → you found a real seam. Triage per "surprise loop"
     above.
4. Repeat per mock until the suite tests real behavior or you've
   reached a real external boundary.

## A new test does not count until you have seen it fail

The recovery above catches mock theatre. It does not catch a test that mocks
nothing and still proves nothing.

Four shipped in one session, none involving a mock: arithmetic on the
fixture's own literals; a test that re-implemented the function and asserted on
that; a source scan whose marker named a renamed method, widening the slice to
the whole file; a timing test that passed with the defect reinstated.

The rule: break what the test is meant to catch, run it, watch that test fail,
restore, watch it pass. If it passes both ways it is not coverage.

It gets skipped exactly when confidence is highest. A reviewer finds these
eventually, which is an expensive way to learn what thirty seconds would have
told you.

Never skip it for a test pinning one defect: pinning what you cannot
demonstrate is the whole failure.

## When mocking IS correct

Not all mocking is bad. Legitimate uses:
- **External APIs.** Third-party HTTP, browser navigation, real
  Firestore in prod context.
- **Time.** `vi.useFakeTimers()` for deterministic wall-clock tests.
- **Logging / telemetry.** When the test is about behavior, not the
  side effect of "did we log it."
- **The opposite layer of a deliberate unit test.** Testing a
  rendering component in isolation by mocking its data hooks IS
  legitimate IF a separate test covers the unmocked combination.

The discriminator: are you mocking to isolate the unit, OR to avoid
exercising the thing the test claims to verify? The first is fine;
the second is theater.
