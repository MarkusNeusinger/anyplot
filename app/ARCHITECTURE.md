# Frontend Architecture

React 19 + Vite + TypeScript (strict) + MUI 9, packaged with yarn. This is the
frontend-specific companion to [`agentic/docs/project-guide.md`](../agentic/docs/project-guide.md);
structure follows patterns popularized by mature MUI dashboards (thin pages,
feature sections, central route/theme/config modules).

## Directory layout

```
src/
  main.tsx           Bootstrap only: root render, global CSS, shell metadata defaults
  app.tsx            Provider composition (ThemeProvider → CssBaseline → AppRouter)
  global-config.ts   Typed CONFIG: app metadata, API base URLs (VITE_*), isDev
  routes/            Router (index.tsx, lazy-loaded pages, error boundaries)
                     and paths.ts — the single source of truth for app URLs
  layouts/           App shell: RootLayout, Layout (AppDataProvider), NavBar,
                     Footer, MastheadRule, BareLayout
  pages/             One component per route; coordinate hooks + sections
  sections/          Feature UI, grouped by surface:
    landing/           Hero, NumbersStrip, LibrariesSection, PlotOfTheDay…
    plots-gallery/     FilterBar/ (feature folder), ImagesGrid, ImageCard…
    spec-detail/       SpecTabs/ (feature folder), SpecDetailView, SpecOverview…
    libraries/         LibraryCard
    agent-chat/        Agent chat (/agent, for visitors and admins): DataPanel,
                       ChatThread, ResultCard, AdminMenu…
    debug/             Admin triage of agent cases on /debug: AgentCasesSection,
                       CaseList, CaseDetail, TagsEditor, PromoteControl…
  components/        Shared primitives only (LoaderSpinner, SectionHeader,
                     ErrorBoundary, CodeHighlighter, ThemeToggle, …)
  hooks/             Reusable state/data hooks (useFilterState, useCodeFetch,
                     useForceGraphSimulation, …) — barrel in index.ts
  lib/               Third-party/client isolation: api.ts (apiGet/apiPost,
                     ApiError, endpoints registry, fetchWithAuth); agent.ts
                     (the agent chat BFF client) and sse.ts (SSE over fetch)
  theme/             tokens.ts (design tokens), floating-actions.ts (bottom-right
                     FAB corner geometry), palette/typography/components
                     option modules, create-theme.ts; index.ts re-exports all
  utils/             Pure helpers (filters, fuzzySearch, responsiveImage, …)
  constants/         Domain constants (libraries, language maps); re-exports CONFIG
  types/             Shared domain types (PlotImage, Implementation, …)
  analytics/         mute.ts (keeps an admin's use of the agent chat out of Plausible)
  styles/            tokens.css (CSS custom properties, dark mode), fonts.css
```

## Conventions

- **Imports** are absolute from the `src/` alias (`import { paths } from 'src/routes/paths'`);
  no relative imports between `src/` modules (the one exception: files reaching
  outside `src/`, e.g. `global-config.ts` importing `../package.json`).
  ESLint (perfectionist) enforces sorted, grouped imports.
- **Naming**: `PascalCase.tsx` components, `useXxx.ts` hooks, lowercase modules elsewhere.
- **URLs** never appear as string literals in components — use `paths.*` from
  `src/routes/paths` (static routes, `paths.plotsFiltered(param, value)`,
  `paths.spec(specId, language, library)`).
- **API access** to the anyplot backend goes through `src/lib/api`
  (`apiGet`/`apiPost` + `endpoints`); raw `fetch()` against our backend lives
  only inside that module. External third-party APIs (e.g. the GitHub releases
  call in `useLatestRelease`) may fetch directly. Callers own caching/abort/dedup.
  `apiGet` retries a network error (`TypeError`) or a 408/425/429/500/502/503/504
  twice (about 400 ms, then 1200 ms, or the server's `Retry-After` capped at
  3 s), honours the caller's abort signal, and throws other statuses such as 404
  at once; `apiPost`, `fetchWithAuth` and SSE streams never retry. The spec page
  and the homepage numbers offer `.retry()` (`components/RetryButton`) when a
  load still fails; other pages (stats, map, plots) keep their own error states,
  so a new page-level load should add `RetryButton` the same way. Tests that mock a 5xx wait out that backoff, so mock a
  non-retryable status (403) unless the test is about the retry.
- **Config**: read `CONFIG` from `src/global-config` instead of `import.meta.env`.
  One exception: the agent chat route in `routes/index.tsx` reads
  `import.meta.env.VITE_ENABLE_AGENT_CHAT` inline, because only a literal in
  that module keeps the page's chunk out of a build without the flag.
- **Feature-flagged code** (the agent chat) stays out of the shared barrels:
  `useAgentSession` and `useAgentEligibility` are imported from their own
  modules, not `hooks/index.ts`, so pages that use the barrel never pull in the
  agent client.
- **Theme**: design tokens (colors, font stacks, style constants) come from
  `src/theme` (tokens); MUI theme composition lives in `theme/create-theme.ts`.
  Dark mode works via CSS custom properties (`styles/tokens.css`, `[data-theme]`).
  MUI switches between its own two palettes (`theme/palette.ts`) by the same
  attribute, so a stock control is right in both themes without an `sx`.
  Only MUI's CSS variables switch: the theme object that MUI's `useTheme` returns
  and an `sx` callback receives keeps the light palette in dark mode. In code, take
  a color from the tokens or from `theme.vars.palette`, never from `theme.palette`.
  The inline script in `index.html` sets the attribute before the first paint, and
  `useThemeMode` from then on; `app.tsx` turns MUI's own mode handling off.
- **Feature folders**: when a section component outgrows one file (FilterBar,
  SpecTabs), it becomes a folder with `index.tsx` as orchestrator + focused
  sub-components, keeping the import path stable.

## Data flow

Pages coordinate; hooks fetch and hold state; sections/components render.
`RootLayout` (via `Layout`'s `AppDataProvider`) loads app-wide data once
(specs, libraries, languages, stats); route components are lazy-loaded in
`routes/index.tsx` with `RouteErrorBoundary` keeping the shell alive on errors.

## Testing

Vitest + Testing Library, jsdom, globals enabled. Tests are colocated
(`X.test.tsx` next to `X.tsx`) and render through `src/test-utils`, which wraps
the real app theme and a `MemoryRouter`. Mock `globalThis.fetch` (not
`lib/api`) so URL construction stays covered. Coverage scope is configured in
`vitest.config.ts`.

## Quality gates

```bash
cd app
yarn lint && yarn fm:check && yarn type-check && yarn test && yarn build
```

CI (`.github/workflows/ci-tests.yml`, job `test-frontend`) runs lint, format
check, type-check, and tests; `yarn build` itself runs during the Cloud Build
Docker build on merge to main — that's why the local gate includes it.
`yarn type-check` covers app and test files (`tsconfig.test.json`). During
development, `vite-plugin-checker` surfaces TS/ESLint errors in the browser.

## Adding things

- **Page**: create `pages/NewPage.tsx`, register it lazily in
  `routes/index.tsx`, add its path to `routes/paths.ts` (and to
  `RESERVED_TOP_LEVEL` — spec ids share the URL root).
- **Section**: create it under `sections/<surface>/`, export from the folder
  barrel, render it from a page.
- **Hook**: create `hooks/useNewThing.ts`, export from `hooks/index.ts`,
  colocate `useNewThing.test.ts`.
- **Endpoint**: add a builder to `endpoints` in `lib/api.ts` (alphabetical).
