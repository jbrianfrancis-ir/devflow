<!-- .planning/ARCHITECTURE.md — cap 3KB. HARD constraints, owned by the human.
Agents must use what's listed (no substitutes, no silent major upgrades);
versions are MAJOR only — exact versions live in manifests/lockfiles;
anything needed outside this file is a checkpoint:decision, never an improvisation. -->
# Architecture constraints

## Stack
| What | Exactly | Major |
|------|---------|-------|
| Runtime | {e.g. .NET} | {e.g. 11} |
| Language | {e.g. C#} | {15} |
| Orchestration | Aspire | {17.x} |
| Frontend | {pick per app, no default: Blazor Web App for internal staff tools; React + Vite via Aspire's JS integrations for rich or public UIs; Next.js only when SSR is needed} | {11} |
| Auth | {Entra ID via Microsoft.Identity.Web with a default-deny authorization policy; Entra External ID for non-staff users; managed identity for service-to-Azure calls} | {4.x} |
<!-- MAJOR VERSIONS ONLY — this table AND `## Frameworks & libraries` below. Write `11`, `17.x`, `26 LTS`;
     never `17.0.1`. The exact version lives only in the manifest/lockfile (csproj, Directory.Packages.props,
     global.json, package.json + lockfile, ...), so a minor/patch bump changes the manifest and never this file,
     and raises no warning. Only a major change (e.g. Aspire 13 → 17) is a checkpoint:decision, and then the major
     here changes. A deliberate exact pin must carry its reason — `11.0.3 (exact: <why>)` — and only then binds below
     the major. Every number shown is an illustrative example: resolve the current major from its own source
     (`dotnet --list-sdks`, the vendor's release page, `dotnet package search <id> --exact-match`), never from this
     template. Aspire: within-major updates auto-apply; a major bump needs approval. Default for all new
     apps: .NET 11 / C# 15 / EF Core 11; Postgres apps pin Npgsql EF Core 11 at the current rc until it is stable. -->

## Principles
<!-- Practice law for THIS project — the rules a plan may not trade away for convenience.
     The stack tables above say what to build with; this says how work is done here.
     Keep 3–6, each enforced by an analyzer, architecture test, lint rule or Forbidden regex where tooling can express it, else testable enough that a reviewer can point at a violation. Delete the rest —
     a principle nobody would enforce is a comment.
     DevFlow's own defaults (src//tests/ layout, dead-code deletion, one behavior-level regression
     test per real protected-category or user-visible bug fix, fail-closed guards) already apply
     everywhere and don't need restating; write only what is
     specific or stricter here. A conflict is resolved by changing the plan, never by reinterpreting
     the principle — if a principle is wrong, amend this file deliberately, as its own decision. -->
- {e.g. No feature merges without an integration test against a real database — mocks don't count}
- {e.g. Business rules live on domain entities (`order.Cancel(...)`), never copied across handlers or slices}
- {e.g. Every endpoint enforces authorization at the handler; no reliance on gateway filtering}
- {e.g. Public API changes ship behind a version; no breaking change without a deprecation window}

## Smoke
<!-- The one command proving the app still works end to end. Every phase must clear it before
     verification can pass — it catches what per-phase truths cannot: phase 5 breaking phase 2.
     Exercise a real critical path (build + start + one user-visible action), not just compile;
     keep it under ~2 min. None yet → `none (not yet defined)`; the verifier then raises a human
     check rather than inventing a command. Smoke is the standing end-to-end gate: never
     substitute a pile of new unit tests for it. -->
- **Command**: {e.g. `dotnet test tests/Smoke` — or `./scripts/smoke.sh`}
- **Pass looks like**: {e.g. exit 0; "8 passed"; health endpoint 200 and /orders renders a seeded order}
- **CI**: the same command should run in CI on every pull request (`/flow-audit` pass 8 checks this).

## Frameworks & libraries
| Library | Major | Use for |
|---------|-------|---------|
| {e.g. EF Core} | {11.x} | {data access} |
| {e.g. xunit.v3} | {4.x} | {tests} |
| {e.g. Microsoft.Playwright} | {1.x} | {E2E in the Smoke project, when the app has a UI} |

## Architecture & patterns
- {e.g. vertical slice per feature; API in Minimal APIs; no MediatR}
- {API style for a vertical-slice .NET project: **Minimal APIs with a static per-slice `MapEndpoint`** is the default — plain ASP.NET Core, built-in OpenAPI and validation, one file per slice, no third-party API framework. **FastEndpoints** and **MVC Controllers** are allowed exceptions for a repo that already uses them or specifically wants them}
- {style, chosen at `/flow-new` step 2b; not every project must be vertical slice. **Vertical slice** is the recommended default for a standard new .NET app: one feature per file/folder holding request, validator, handler and endpoint; `DbContext` injected directly, no new `I*Repository`; a new feature adds files instead of editing shared endpoint/service barrels. Flat for a tiny tool; modular monolith with slices inside each module for a large system. An existing repo keeps whatever its own ARCHITECTURE.md records}
- {project layout: solution structure, naming. Default: CPM (`Directory.Packages.props`), `global.json` with `rollForward: latestFeature`, `Directory.Build.props` with Nullable on, warnings as errors and Microsoft.CodeAnalysis.BannedApiAnalyzers + `BannedSymbols.txt`; a `tests/Architecture` boundary test (TngTech.ArchUnitNET or NetArchTest.Rules — app picks) enforcing module-to-module isolation (e.g. NetArchTest `NotHaveDependencyOnAny`; modules call each other only through contracts) and, where modules own SQL schemas, a schema boundary check (a module's SQL touches only its own schema); React: eslint `import/no-restricted-paths` + `react-hooks` (per app, `no-restricted-syntax` may confine `useEffect` to framework code)}

## Infrastructure (Azure / Aspire resources)
- {e.g. Azure SQL via AddAzureSqlServer, or PostgreSQL Flexible Server via AddAzurePostgresFlexibleServer — either on managed identity. Azure SQL when the app joins a shared IR database or must run on Mac and PC without a local SQL container; PostgreSQL Flexible when the app owns its database and local containers are fine. Redis for cache; Key Vault for secrets}

## Environment (names only — never values)
| Var / parameter | Source | Used by |
|-----------------|--------|---------|
| {e.g. ConnectionStrings__appdb — Entra / managed-identity auth, no password} | {AppHost resource reference / azd parameter / .env.example (local) / CI secret} | {service} |

**Fail fast — no fallback values.** Every setting/env var here is required unless marked `(optional, default: X)`. Code must not silently default a required value (`?? "..."`, `os.environ.get(k, default)`, `GetValueOrDefault`, empty-string coalescing) — validate at startup and fail immediately with an error naming the missing key (e.g. options validation / `ValidateOnStart`).
<!-- Discovery records names only, never values: from code accessors, .env.example and local .env* files.
/flow-harden audits code references against this list; values live in azd/Key Vault, never the repo. -->

## Forbidden
- {libraries, patterns, or shortcuts explicitly not allowed}
<!-- An entry may end with an optional backticked regex, e.g. a bullet ending " — pattern: `\b[A-Z0-9]{10}\b`".
Optional: a prose-only entry stays valid and stays unenforced — only entries that carry a regex are machine-checked.
**Python `re` syntax, matched case-sensitively** — that is what the guard compiles, so POSIX classes like
`[[:digit:]]` are accepted by the parser and then silently never match. Write `[0-9]`, `\d`. Keep it simple: a
pattern with nested quantifiers (`(a+)+`) backtracks catastrophically and is blocked as could-not-check rather
than run. See conventions.md's "Secret scan (fail-closed)" section for how the regex gets enforced. -->
