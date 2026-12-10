---
paths:
  - "**/*.tsx"
  - "**/*.ts"
---

# React + TypeScript Best Practices

> **Last verified against current standards: 2026-05-12 via Context7 MCP.**
> When in doubt, re-verify with Context7 (`mcp__plugin_context7_context7__*`)
> and update both the content and this date stamp. Anthropic training data
> can lag library releases by months.

## Component Patterns

- Default to function components. Never class components
- Type props directly: `function Button({ label }: ButtonProps)`. Avoid `React.FC`
- Co-locate types with the component file unless shared across modules
- One exported component per file; helpers and sub-components can be internal
- Prefer named exports over default exports for better refactoring support
- Pass `ref` as a regular prop (React 19); `forwardRef` is deprecated

## Server Components & Directives

- Use Server Components by default for data-fetching and static content. They ship zero JS to the client
- Mark interactive components with `"use client"` at the top of the file
- Use `"use server"` for Server Actions that handle form submissions and mutations
- Server Components can `async/await` directly. No hooks needed
- Understand the boundary: Server Components cannot use hooks or browser APIs; Client Components cannot be `async`

## TypeScript

- Enable `strict: true` in tsconfig. No exceptions
- Target TypeScript 5.2+ for full React 19 type support
- Avoid `any`; use `unknown` when the type is genuinely uncertain, then narrow
- Use discriminated unions over optional fields for state variants (e.g., `{ status: 'loading' } | { status: 'error'; error: Error }`)
- Prefer `interface` for object shapes that may be extended; `type` for unions, intersections, and mapped types
- Use `as const` for literal tuples and config objects
- Avoid enums. Use `const` objects or union literal types instead
- JSX namespace is now scoped in React 19. Use `declare module "react/jsx-runtime"` for augmentation, not the global `JSX` namespace
- Ref callbacks can return cleanup functions. Avoid implicit returns from arrow function ref callbacks

## React Compiler

- **React Compiler shipped 1.0 (October 2025).** Enabled by default in Expo SDK 54+; opt-in via compiler-enabled templates from `create-next-app` / `create-vite` / `create-expo-app`.
- For existing projects: install `babel-plugin-react-compiler` and configure in `babel.config.js`. Next.js exposes a `reactCompiler` config flag that wraps this. Re-verify the exact Next.js config shape against current docs. It has shifted across releases.
- Babel plugin options:
  - `compilationMode`: `'infer'` (default, heuristic detection) | `'annotation'` | `'syntax'` | `'all'`
  - `panicThreshold`: `'none'` | `'critical_errors'` (default) | `'all_errors'`
- Remove manual `useMemo` / `useCallback` in new code. The compiler handles memoization for ~95% of cases
- Keep `useMemo` / `useCallback` only as escape hatches for third-party library integrations or measured edge cases the compiler misses
- `React.memo` is similarly unnecessary with the compiler enabled

## Hooks

- Extract reusable logic into custom hooks (`useX` naming)
- Keep `useEffect` focused on a single concern; split multiple effects rather than combining
- Always specify the full dependency array. Never suppress the lint rule
- Use `use()` to read promises and context during render. It suspends until resolved
- Use `useActionState` for form actions with pending/error state (replaces `useFormState`)
- Use `useOptimistic` for optimistic UI updates that auto-revert on failure
- Use `useFormStatus` in child components to read a parent form's pending state without prop drilling

## State Management

- Start with local state (`useState`/`useReducer`); lift only when needed
- Separate server state from client state. They have different lifecycles
- For server state: use a data-fetching library (Apollo, TanStack Query). Not manual `useEffect` + `useState`
- For global client state: Zustand for simplicity, Jotai for atomic/derived state, Redux Toolkit for strict enterprise patterns
- Use React Context for low-frequency cross-cutting concerns (theme, locale). Not for high-frequency updates
- Avoid prop drilling beyond two or three levels; introduce context or composition instead

## Suspense & Data Fetching

- Use `<Suspense>` boundaries with `use()` for client-side async data
- In Server Components, use `async/await` directly instead of `use()`
- Streaming SSR sends resolved content immediately and fills in suspended parts as data arrives
- Nest `<Suspense>` boundaries strategically: too many causes layout jank, too few blocks the whole page

## Styling

- Pick one approach per project and stay consistent (CSS Modules, Tailwind, styled-components, etc.)
- With the React Compiler, inline style object references are stable. This is less of a concern than before

## Performance

- Use `React.lazy` + `Suspense` for route-level code splitting
- Virtualize long lists (react-window, react-virtuoso)
- Use `@defer` / `@stream` with your GraphQL layer for incremental data delivery
- Server Components reduce bundle size by 18% to 29% by keeping server-only code off the client

## Testing

- Use Vitest as the test runner (faster, Vite-native, Jest-compatible API)
- Test behavior, not implementation. Query by role/label, not by class or test-id
- Use React Testing Library with `@testing-library/user-event` for interaction simulation
- Mock at the network boundary (MSW), not inside components
- Async Server Components cannot be tested with Vitest/RTL. Use Playwright or similar E2E tools for those
- Synchronous server and client components work fine with Vitest + RTL
- Test accessibility (a11y) explicitly

## Project Structure

- Group by feature (`features/auth/`, `features/dashboard/`) rather than by type (`components/`, `hooks/`)
- Shared UI primitives go in a `components/` or `ui/` directory
- Keep barrel files (`index.ts`) thin. Re-export only the public API of a module
