# Engineering Standard — the Paved Road

The single authoritative layer every piece of work in a paved-road project happens inside. It pins
the stack and the workflow so decisions are made once. When documents conflict, this one wins;
[CLAUDE.md](CLAUDE.md) (agent contract) and [CONTRIBUTING.md](CONTRIBUTING.md) (human workflow)
implement it.

**Deviation rule:** you may leave the road, but you file a flight plan first — a short decision
record (what, why, the flip condition) committed with the change. Undocumented deviations get
reverted on sight.

## 1. The layer (fixed choices)

| Dimension | Standard | Notes |
|---|---|---|
| Cloud | **AWS, single-cloud** | AWS-native managed service first |
| Compute | **AWS Lambda, Python 3.13** | zero-pip-dependency bias (stdlib + boto3); containers only when a measured constraint demands |
| IaC | **Terraform** | remote state in S3 (versioned, lockfile); plan in CI, apply by a human |
| Orchestration source of truth | **`platform/manifest.json`** | infra, CI, and naming all derive from it — never hand-wire a service |
| Agentic | **Strands Agents SDK** when a service is an agent | local dev on Ollama, deployed on Bedrock |
| Frontend | **`site` type: TypeScript strict + Vite, framework-free, edge-cached** | one manifest field wires it to a lambda via CloudFront `/api/*` (docs/SITE-TYPE-SPEC.md) |
| VCS / CI | **GitHub + GitHub Actions** | OIDC federation only — long-lived cloud keys are prohibited everywhere |

## 2. Service granularity — the bounded monolith

Neither one-Lambda-per-endpoint nor one Lambda for everything. A **service is the unit of
deployment, IAM, and scaling; a route is a unit of logic.** Within a service, routing lives in
`logic.py` as pure, tested code — so adding an endpoint is a code-only change that deploys in
seconds with no infrastructure gate. Split into a new service only when one of these diverges:
**IAM surface, scaling profile (memory/timeout), or event source/auth posture.** Never split by
URL-path count; never merge services whose permissions differ. Sites are presentation only —
anything holding credentials or performing writes is a lambda behind `api_service`.

## 3. Git strategy

Trunk-based: `main` only, protected, always deployable. Branches `type/short-slug`. Conventional
Commits — `type(scope): imperative subject ≤72` with types `feat fix infra docs test refactor
chore`; PRs squash-merge, so PR titles are linted against the grammar. Rollback is `git revert`.

## 4. Development style

**Logic / effects** (functional core / imperative shell in classic terms; the naming converged on across Meta's React/Redux lineage, Elm, and Swift's Composable Architecture): pure,
judged logic in `src/logic.py` (unit-tested, no I/O); everything that touches the world in `src/effects.py`. The split runs
the whole framework — you author logic; scaffolds, pipelines, and deploys are effects the road
executes deterministically. Google-style docstrings, machine-enforced by ruff. Tests are behavior locks —
new core logic lands with tests, refactors prove identical behavior. Every command is
non-interactive; `make check` mirrors CI exactly.

## 5. Deployment

CI needs zero cloud access (fork-safe by construction). CD is main-only, OIDC-authenticated, and
**manifest-driven**: changed files map to affected services, which deploy as a matrix in seconds.
Deploy targets are computed (`<project>-<service>`), never looked up. Terraform applies are human
and local; the deploy role cannot create, destroy, or touch IAM.

## 6. Security baseline (non-negotiable)

No long-lived credentials anywhere. Least-privilege, resource-scoped IAM. Function URLs default
IAM-auth; a public URL is a recorded deviation with mitigations. Secrets live in SSM SecureString,
created out-of-band so they never enter state or the repo. Dependabot on all ecosystems.

## 7. Changing this standard

By PR (`docs(standard): …`) with the reasoning in the body — the same bar as any deviation.
