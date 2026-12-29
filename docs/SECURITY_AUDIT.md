# Local release security review

For confidential reports see [SECURITY.md](../SECURITY.md). The v0.1.1 workflow uses read-only contents permission without saved checkout credentials. No repository secrets or deploy jobs are configured in the workflow. The following initial audit predates publication.

Scope covers source review, lockfiles, local checks and application tests. No production penetration assessment or certification.

- Serve a single worker on 127.0.0.1. Trusted hosts and explicit browser origins constrain requests and WebSockets. HTTP and WS are plaintext. Strict HttpOnly cookies expire after 900 seconds. Secure cookies, TLS/WSS, stronger identity controls and network review are prerequisites for remote use.
- First use prompts for a unique password. Scrypt hashes use independent salts. Re-login now retires the prior browser token. Contact changes invalidate existing contact sessions. Access checks constrain rooms and acknowledgement permissions. Tests deny caregiver cancellation, resolution, false alarms and acknowledgement without the grant. Admin-only actions stay server-side.
- Added a content security policy for the dashboard, request-length guard for POST, and protection for documentation redirects. Login rate and request caps are process-local. The OpenAPI UI can request external assets. Do not use it with sensitive data. Local browser tabs and other programs on the same computer remain within the trust boundary.
- Delivery uses simulated adapters. Physical ingestion is refused by the demo. Aliases, timestamps, generated traces, audit history, exports and local SQLite files can be sensitive. Use fictional records. Restrict local file access. Activity retention does not automatically expire all event and audit records.
- An initial filename and content scan reviewed candidate files for private paths, common credential formats, large artifacts and email patterns. Third-party notice contacts must remain. Git contained zero reachable commits and no remote. No confirmed secret or participant dataset was found. Pattern checks cannot guarantee absence. Review staged content and screenshots again before publication.
- npm audit returned zero listed vulnerabilities. PyPI version metadata returned no active advisory IDs for 28 distinct pinned backend and conversion packages. Coverage is limited to the queried public registries at review time. This excludes system components, IDE tooling, container bases and the embedded SDK. Recheck before release. Preserve lock integrity and review all distribution notices.

No actual notifications, hardware operations or public uploads occurred.
