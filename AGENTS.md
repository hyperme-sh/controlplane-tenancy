# controlplane-tenancy

Standing operating rules live in [FyberLabs/infra `AGENTS.md`](https://github.com/FyberLabs/infra/blob/main/AGENTS.md). Public roadmap and architecture are in [hyperme-sh/docs](https://github.com/hyperme-sh/docs).

## Tenancy library development

Own shared tenant session/GUC helpers, membership, directory and registry APIs.
HTTP authorization, provider proof and audit remain with calling services.
Preserve tenant filters, detached copy-isolated views, row locks and caller-owned
transactions. Never import product or legacy implementation modules.

Run `bash scripts/check-package.sh`; set `TEST_DATABASE_URL` only to a disposable
PostgreSQL instance for directory integration cases. The fixture creates and drops
a unique test database and applies only platform migrations there. The pinned database
source is public; qualification must work without private dependency credentials.

## Publication and CI notes

- PR and main qualification fetch the frozen public dependency graph anonymously with fresh home/cache/project environments. Optional test fixtures under `tests_artifacts/` stay outside published distributions and must match project pins and `uv.lock`.
- Main CI publishes the qualified consumer image to `ghcr.io/hyperme-sh/controlplane-tenancy/runtime` as immutable `sha-<revision>` and moving `latest` when the workflow commit is still the `main` tip. No environment-channel image aliases (`:test`, `:prod`, and similar) and no automatic `vX.Y.Z` git or registry tags from this repository's workflows.
- The declared Python package line remains owner-frozen pre-0.24.0 per `.github/version-policy.json`; advancing versions needs explicit owner authorization for that change.

## Component dependencies

Components never call, pin or import workflows or code from their
parent/consumer repo. The parent pulls the component's version-tagged artifact.