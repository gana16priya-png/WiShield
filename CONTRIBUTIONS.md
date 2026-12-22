# Contributing to WiShield

Local development is organized by approved phase. Read the workspace AGENTS.md and PROJECT_STATUS.md before each task. Record scope, commands, results and known limitations when closing a phase.

- Work on focused branches. Inspect status and diffs, stage explicit paths and preserve unrelated changes and history. Obtain explicit approval before deletion, upstream edits, licensing changes, system installs or GitHub pushes.
- Write original code. Review third-party rights before importing anything. Record provenance and preserve applicable notices. Do not add an original-code license without approval.
- Use Python 3.11 for current host work, four spaces, snake_case, typed public interfaces and units in field names. Future firmware should use ESP-IDF conventions, bounded queues and minimal callback work.
- Run `python -B -m unittest discover -v` using the project interpreter from the repository root. Add tests for boundaries and failure behavior. Include reproduction commands, seed, environment and evidence in change descriptions.
- Keep simulated records explicitly marked. Document missing tests and hardware limitations. Do not infer real-world performance from fixture tests. Keep raw data, personal identifiers, credentials and routine training artifacts outside version control. Only the approved synthetic dataset, demo checkpoints, metrics and generated firmware header are included for v0.1.0. Preserve their provenance and all third-party notices. See [Apache-2.0](LICENSE) for the original project terms.
- Use local mocks for alerts. Never contact recipients or collect participant data as part of routine tests.
