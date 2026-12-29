# Static replay feasibility

**Decision — feasible as a separate, clearly labelled replay. No deployment is approved or active.** GitHub Pages [hosts static files and logs visitor IP addresses for security](https://docs.github.com/en/pages/getting-started-with-github-pages/what-is-github-pages). A client without analytics can avoid collecting personal information itself. A strict requirement that even the hosting provider never process IP addresses would rule out Pages. Offer an offline download in that case.

## Minimal design

1. Generate a short deterministic set of synthetic scenarios offline. Export only bounded chart samples, relative times, scenario labels, frozen model results and fictional delivery states. Include model version, seed and synthetic source markers. Reject physical records and unknown fields. Never export API state dumps, databases, identities, exact timestamps or tokens.
2. Build a separate static entry point with local assets and relative paths for the repository subdirectory. Reuse original presentation components only after separating the transport. No login, FastAPI server, WebSocket, runtime inference claims, external links that transmit data, recipient fields, storage, telemetry or third-party requests. Keep a persistent **SIMULATION · RECORDED REPLAY** banner.
3. A browser timer advances an in-memory state machine. The viewer can play, pause, change scenarios, acknowledge a fictional alert or reset. LTE and escalation only change the visible timeline. No forms, outbound hooks, SMS links, microphone or device access.
4. Bundle a readable Apache license and applicable third-party notices. Prefer original SVG charts and system fonts. Exclude dependency trees, native tools and the unresolved wasm-util artifact. Audit the actual emitted files before approval.

## Gated deployment plan

- Build only an allowlisted static output directory. Use a restrictive document CSP with local scripts and styles, no connections, forms, objects or base overrides. Avoid inline script. Test the project subpath and keyboard navigation.
- Use browser automation to block and fail on all network activity beyond same-origin static reads. Verify reset and offline replay, persistent labels, absence of storage and no real delivery paths. Review every generated file and notice.
- Obtain separate approval before enabling Pages. Use an isolated deployment workflow on a reviewed revision with environment approval and separate minimal deployment permissions. No deploy job belongs in current CI. Verify published content and roll back to a known-good build or disable hosting on any leak.
