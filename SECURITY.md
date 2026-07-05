# Security Policy

Report vulnerabilities privately via GitHub Security Advisories on this repository — not public
issues. Design invariants: no long-lived cloud credentials anywhere (OIDC only, main-branch-scoped
role, no create/destroy/IAM permissions); function URLs default to IAM-auth; secrets live in SSM
SecureString created out-of-band.
