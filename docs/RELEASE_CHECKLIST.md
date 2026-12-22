# v0.1.0 source release gates

The owner confirmed independent personal ownership and approved Apache-2.0, public visibility and the v0.1.0 source release on 2026-12-22. See the [clearance assessment](PUBLICATION_CLEARANCE.md).

- [x] Verify generated signals, original weights, figures and synthetic screenshots.
- [x] Retain [attribution](../THIRD_PARTY_NOTICES.md), [host texts](DEPENDENCY_LICENSES.md), [edge notices](EDGE_TOOL_NOTICES.md) and [supplement](SUPPLEMENTAL_NOTICES.md).
- [x] Exclude raw data, installed toolchains, compiled firmware, native and WASI bundles and container images.
- [x] Confirm the existing repository identity, private visibility and empty state before the first upload.

Before changing visibility, verify the staged inventory, run the development tests, compare the pushed commit and tree and test a fresh private clone. Then verify the public URL and release tag. Exclude installed dependencies and firmware binaries from the source archive.
