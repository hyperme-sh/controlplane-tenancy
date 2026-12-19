# Release compatibility

This component's declared release line is **0.14**. Owner CI checks
the tracked version policy on pull requests, main updates and tag pushes.
Patch versions advance independently and preserve the accepted package contract.

Use the immutable version tag to identify a release and the whole-artifact digest
to verify the published bytes. See [Releasing](releasing.md) for container tag
selection (`latest` and immutable `sha-<revision>`).

Spanopticon consumes published component artifacts in its own [release and
qualification flow](https://github.com/hyperme-sh/spanopticon/blob/main/docs/releases.md).

The archived release record preserves the original source revision and published asset digests. [Historical provenance](https://github.com/hyperme-sh/controlplane-tenancy/blob/a41c818230a79a6cffc3649528556e2ad13e74dd/releases/accepted/provenance.json)
