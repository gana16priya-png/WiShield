# Phase 10A revised · 2026-12-21

**Decision** — Suitable for a local software demonstration with generated signals and fictional accounts. The [source approval](PUBLICATION_CLEARANCE.md) supersedes the publication hold. Physical work remains postponed. This decision supersedes the earlier dry commissioning plan.

The dashboard formerly needed ignored experiment output. The release candidate now includes the two original synthetic Phase 4 JSON models and a compact selection of actual Phase 4, 5, 6 and 9 results under backend/demo. The server and optional container use those artifacts. Host simulation is the only active inference source. Physical records never enter demo ingestion.

The release adds standing, accelerated inactivity warnings, visible input versus prediction, missing-receiver feedback, session replacement, stronger request checks, responsive styling, clearer empty states and reproducible Windows startup. The ten views remain connected to the local API and SQLite stores. An isolated candidate copy passed installation and browser testing without historical experiment directories.

[Feature matrix](FEATURE_STATUS.md) · [Actual tests](FINAL_TEST_REPORT.md) · [Security](SECURITY_AUDIT.md) · [Limitations](KNOWN_LIMITATIONS.md) · [Hardware deferral](HARDWARE_ROADMAP.md) · [Release checklist](RELEASE_CHECKLIST.md)

The earlier isolated copy tested installation before Git publication. Environments, SQLite, private configuration, generated artifacts and ignored local tooling stay outside the release. Existing work and experimental records remain intact. See the [release checklist](RELEASE_CHECKLIST.md) for the subsequent release gates.
