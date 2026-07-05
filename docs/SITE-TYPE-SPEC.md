# Spec — the `site` service type

One page. Adds the second first-class service type: a static, edge-cached TypeScript frontend
with the same guarantees as `lambda` — scaffolded in one command, manifest-driven infrastructure,
deterministic deploys, logic/effects split enforced.

## Manifest schema

```json
{ "name": "dashboard", "type": "site", "api_service": "chat-api", "description": "…" }
```

- `api_service` (optional): name of a sibling **lambda** service. When set, CloudFront gets an
  `/api/*` behavior to that Lambda's **IAM-auth** function URL, signed via OAC — the private-URL-
  behind-CloudFront pattern as one JSON field. The referenced lambda must declare `"url": "iam"`.
- Lambda entries gain `"url": "none" | "public" | "iam"` (replaces `public_url`): `none` = no URL,
  `public` = unauthenticated (a recorded deviation), `iam` = SigV4-only (for CloudFront OAC).

## Scaffold output (`make service NAME=x TYPE=site`)

`index.html`, `src/main.ts` (entry: mount + wire), `src/logic.ts` (**pure** view-model/state
functions), `src/effects.ts` (DOM, fetch, and an SSE streaming client helper), `src/logic.test.ts`
(vitest, node env — logic is pure so no jsdom), `package.json` (vite + typescript + vitest +
prettier; `lint` = prettier+tsc, `test` = vitest, `build` = tsc && vite), `tsconfig.json` (strict).

## Infrastructure (modules/static-site)

Private S3 bucket (`<project>-<name>-site-<account>`) + CloudFront OAC, PriceClass_100, SPA error
mapping, optional `/api/*` behavior (CachingDisabled, AllViewerExceptHostHeader, OAC-SigV4 to the
api lambda's URL + lambda permission scoped to the distribution).

**The SSM bridge:** distribution IDs are random — not computable like our names — so the module
publishes `/<project>/<name>/distribution-id` and `/<project>/<name>/site-bucket` as SSM
parameters. Deploys read those instead of Terraform state, preserving "no state lookups" for
non-computable identifiers. (Reusable pattern for anything with random IDs.)

## Pipeline

`changed.py` emits `[{"name","type"}]`; the deploy matrix branches per entry: lambda → pytest,
zip, `update-function-code`; site → `npm ci`, vitest, build, `s3 sync` to the SSM-named bucket,
invalidation on the SSM-named distribution. CI runs vitest + tsc + prettier for sites in the same
zero-cloud checks job. Deploy-role additions: S3 on `<project>-*`, `cloudfront:CreateInvalidation`,
`ssm:GetParameter` on `/<project>/*`.

## Split criteria (extends ENGINEERING-STANDARD §2)

A site is presentation; anything with credentials, secrets, or writes is a lambda behind
`api_service`. One site may front many lambdas (more `/…/*` behaviors later); start with one.

## Non-goals

SSR/Next (framework-free standard), Amplify Hosting (owns what Terraform should), custom domains
and ACM certs (add later behind manifest fields — decision-recorded when needed).
