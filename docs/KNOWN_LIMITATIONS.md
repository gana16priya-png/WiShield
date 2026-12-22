# Known limitations

- The generators share assumptions across train and test splits. Synthetic classification does not measure household fall detection. A two-second smoke clip yielded one missed surrogate in each A–D arm. Keep it as a failure case. Longer independent trials are required before attribution.
- The demo synthesizes separate 256-frame clips. Wall time, observer delay and monitored hours cannot be derived from the accelerated inactivity control. Predictions may disagree with selected inputs.
- Single-worker inference and database work may delay requests and escalation. A stale snapshot is unavailable after 15 s. Sessions and synthetic patterns are volatile. Separate alert and projection databases can lag each other. Long event histories and audit tables can grow.
- Mock delivery is local. The optional Docker image and PostgreSQL path are unverified. No production TLS, identity provider, high availability, external dispatch, authenticated physical source or data-at-rest encryption.
- The browser exercises selected workflows at desktop and mobile widths. Full accessibility, other browsers and exhaustive hardware failure modes remain unverified.
- Host C timings cannot establish S3 performance. Physical experiments have been postponed. See [hardware roadmap](HARDWARE_ROADMAP.md).
- The [source release](PUBLICATION_CLEARANCE.md) excludes binary distributions and physical datasets. No individual or institution should rely on this prototype for care or emergency response.
