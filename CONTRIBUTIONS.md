# Contributing to WiShield

Start from a current main checkout and use a focused branch. Follow [Windows setup](README.md#start-on-windows), use fictional data and stop any dashboard process before running browser tests. A fork or clean clone needs no private workspace instructions or training history.

    .\.venv\Scripts\python.exe -B -m tools.ci_tests
    npm.cmd --prefix frontend run check
    npm.cmd --prefix frontend run build
    npm.cmd --prefix frontend test
    .\.venv\Scripts\python.exe -B -m tools.release_checks

The publication check reads the Git index. Review staged files first. Browser captures stay under ignored runs/browser-screens. See [optional C and LiteRT prerequisites](docs/FINAL_TEST_REPORT.md). The advisory checks query public registries using package names and versions.

Open a pull request with scope, test results, any skipped checks and limitations. Document dependency sources and redistribution terms. Keep new studies separate from frozen release evidence. Report vulnerabilities [privately](SECURITY.md).

- Work on focused branches. Inspect status and diffs, stage explicit paths and preserve unrelated changes and history. Obtain explicit approval before deletion, upstream edits, licensing changes, system installs or GitHub pushes.
- Write original code. Review third-party rights before importing anything. Record provenance and preserve applicable notices. Do not add an original-code license without approval.
- Use Python 3.11 for current host work, four spaces, snake_case, typed public interfaces and units in field names. Firmware should use ESP-IDF conventions, bounded queues and minimal callback work.
- Run `python -B -m unittest discover -v` using the project interpreter from the repository root. Add tests for boundaries and failure behavior. Include reproduction commands, seed, environment and evidence in change descriptions.
- Keep simulated records explicitly marked. Document missing tests and hardware limitations. Do not infer real-world performance from fixture tests. Keep raw data, personal identifiers, credentials and routine training artifacts outside version control. Only the approved synthetic dataset, demo checkpoints, metrics and generated firmware header are included for v0.1.0. Preserve their provenance and all third-party notices. See [Apache-2.0](LICENSE) for the original project terms.
- Use local mocks for alerts. Never contact recipients or collect participant data as part of routine tests.
