# Releasing controlplane-tenancy

This repository has no package or wheel distribution and no standalone service entrypoint. Main CI publishes a consumer runtime image under `ghcr.io/hyperme-sh/controlplane-tenancy/runtime` as immutable `sha-<revision>` and moving `latest` only; environment-channel aliases are not published from this repository.

Pull-request version policy still checks the declared version line. The owner version policy also runs on tag pushes. The former package release-channel workflow has been removed.

Public container publication and the remaining Apache repositories are tracked in [FyberLabs/infra#993](https://github.com/FyberLabs/infra/issues/993).
