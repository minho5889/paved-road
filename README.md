# paved-road

An **agent-first delivery framework** for AWS: everything that can be deterministic is a script,
a manifest, or a pipeline — so AI agents (and humans) spend judgment only on real decisions, and a
change goes from idea to deployed Lambda in minutes with no hand-wired infrastructure.

**The core mechanic:** [`platform/manifest.json`](platform/manifest.json) is the single source of
truth. Terraform `for_each`-instantiates every service from it, CI maps changed files to affected
services through it, and resource names derive from it (`<project>-<service>`) — so deploys need no
state lookups. Adding a service = one scaffold command; the manifest entry, source skeleton, tests,
infrastructure, and pipeline coverage all appear deterministically.

Fixed stack (see [ENGINEERING-STANDARD.md](ENGINEERING-STANDARD.md)): Python 3.13 on Lambda
(zero-dependency bias) and TypeScript-strict edge sites, Terraform with S3 remote state, GitHub Actions with OIDC (no stored cloud
keys, ever), trunk-based git with Conventional Commits, a logic/effects code split with
Google docstrings — all machine-enforced, none aspirational.

## Quickstart (a new project in ~10 minutes)

```bash
# 0. GitHub: "Use this template" -> your new repo; clone it.

# 1. Identity: set project name + repo in platform/manifest.json and terraform/variables.tf
#    (tools/check_repo.py fails until the placeholders are gone — deliberate).

# 2. Bootstrap cloud once (needs AWS creds):
./scripts/bootstrap_state.sh us-east-1          # state bucket + backend.hcl
cd terraform && terraform init -backend-config=backend.hcl && terraform apply
#    -> outputs gha_deploy_role_arn

# 3. GitHub repo variables: AWS_REGION, TF_STATE_BUCKET, GHA_DEPLOY_ROLE_ARN.
#    Branch protection on main: require the ci checks. Enable squash-merge.

# 4. Prove the loop:
make check                                       # everything CI runs
git commit -am "feat(example-api): first deploy" && git push
#    -> the pipeline ships example-api (lambda) and example-site (edge frontend,
#       wired to the api via CloudFront /api/*); site URL: terraform output site_urls
```

## Daily loop (what an agent does)

```bash
make service NAME=orders                # deterministic scaffold: src, tests, manifest entry
$EDITOR services/orders/src/logic.py  # THE decision: what the service actually does
make check                              # consistency + lint + tests + terraform, identical to CI
terraform -chdir=terraform apply        # only when the manifest changed (new/removed service)
git push                                # CD deploys exactly the affected services
make deploy SERVICE=orders              # or: skip CI for a local fast loop (seconds)
```

Agents: read [CLAUDE.md](CLAUDE.md) first — it is the operating contract (deterministic commands,
decision boundaries, prohibited moves).

## Layout

```
platform/manifest.json    single source of truth: project + services
platform/scaffold.py      deterministic generators (make service NAME=…)
platform/changed.py       git-diff -> affected-services matrix for CD
terraform/                state, OIDC deploy role, modules/lambda-service, manifest-driven services.tf
services/<name>/          lambda: src/logic.py + src/effects.py + tests/
                          site:   src/logic.ts + src/effects.ts + vitest (docs/SITE-TYPE-SPEC.md)
tools/check_repo.py       repo invariants: manifest <-> dirs <-> tests, links, placeholders
.github/workflows/        ci (no cloud access) · deploy (matrix over affected services) · terraform-plan
Makefile                  the only interface anyone — human or agent — needs
```

## Design rules that make it agent-friendly

1. **Deterministic > clever.** Scaffolds, names, packaging, and pipelines are generated and
   manifest-driven; agents never hand-write YAML or wire a Lambda to a role.
2. **No prompts anywhere.** Every command is non-interactive and exits loudly; `make check` is a
   binary signal an agent can trust.
3. **Decisions have one home each.** Service logic: `src/logic.py` (pure, tested).
   Configuration: the manifest. Policy: the standard. An agent can locate any decision without reading the repo.
4. **The human gate is explicit and singular:** `terraform apply`. Everything else flows. (Flip it
   deliberately — with a decision record — if your agents earn autonomy over infra.)

MIT licensed. Built from the paved road proven in
[gen-ai-pro](https://github.com/minho5889/gen-ai-pro).
