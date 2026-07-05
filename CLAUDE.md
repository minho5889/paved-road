# CLAUDE.md — agent operating contract

You are working inside **paved-road**, an agent-first delivery framework. Your job is decisions;
the framework's job is everything deterministic. Do not re-derive what a command already does.

## The deterministic command surface (always prefer these)

| Intent | Command | Never do instead |
|---|---|---|
| create a service | `make service NAME=<kebab-name>` (`TYPE=site [API=<lambda>]` for a frontend) | hand-creating dirs, editing terraform, writing workflow YAML |
| validate everything | `make check` | cherry-picking individual linters |
| run tests | `make test` | ad-hoc python invocations |
| format | `make fmt` | manual style fixes |
| package + ship one service fast | `make deploy SERVICE=<name>` (needs AWS creds) | console uploads |
| infra change | edit manifest / module, `terraform plan` → **a human applies** | `apply` in CI, ever |

## Decision boundaries

**Yours (the agent's):** what a service does (`src/logic.py` / `src/logic.ts` — pure functions,
unit-tested), how it touches the world (`src/effects.py` / `src/effects.ts`), manifest values (memory, timeout,
public_url), test cases, commit messages, PR content — and **route vs. service**: extend an
existing service's `logic.py` unless IAM, scaling profile, or event source diverges; only then
`make service` a new one (ENGINEERING-STANDARD.md §2).

**Fixed (the framework's — change only via a decision record + `docs(standard):` PR):** the stack
(Python 3.13 Lambda / Terraform / GitHub OIDC), naming (`<project>-<service>`), trunk-based git,
Conventional Commits (`feat|fix|infra|docs|test|refactor|chore(scope): subject ≤72`), logic/effects split +
Google docstrings, zero-pip-dependency Lambda bias, plan-in-CI/apply-by-human.

## Runbook: add a capability

1. `make service NAME=orders` — scaffold + manifest entry appear; nothing else to wire.
2. Write the pure logic in `src/logic.py`; keep I/O (boto3, HTTP) in `src/effects.py`.
3. Write/extend `tests/test_logic.py` — every logic function gets at least one test.
4. `make check` until green. Commit `feat(orders): …`, push, open PR.
5. If the manifest changed, tell the human: `terraform apply` is theirs. Code-only changes deploy
   automatically on merge.

## Prohibited moves

- Interactive commands, watch modes, or anything that prompts — every step must terminate.
- Hand-editing generated stanzas or duplicating framework logic into a service.
- Cloud credentials in code, env files, or workflow YAML — OIDC only.
- Asserting a cloud capability from memory: verify against current docs, and flag fast-moving
  facts `*(point-in-time)*` in the docs you touch.
- Silent convention changes: if `make check` blocks you, fix the code, not the check — unless you
  are explicitly changing policy via the standard.

## Verification duties before ending any task

`make check` green; new logic has tests; README/docs updated if behavior changed; commit messages
conventional. If you deployed (`make deploy`), state exactly what was verified and how.
