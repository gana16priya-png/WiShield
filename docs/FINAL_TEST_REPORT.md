# WiShield release verification

## v0.1.1 local checks | 2026-12-29

- A separate public HTTPS clone of fc56a50 used the documented Windows setup with a fresh Python environment, an empty npm cache and pip caching disabled. The 19 Python and 42 npm dependencies installed from public registries. TypeScript, production build, login, simulated activity, mock LTE, acknowledgement and resolution passed. Discovery ran 117 tests in 70.328 s with 113 passes, four documented fixture skips and no failures.
- The development installation ran 117 tests in 89.363 s. All passed including the four optional checks. Python and frontend dependency consistency, TypeScript and Vite passed. The extended Edge walkthrough verified admin docs access, 256 samples, classification output, a higher profile version after recalibration, water scenario selection, confirmed potential fall, secondary escalation, SMS mock receipt and resolution. Screenshots now go to ignored storage.
- The public PyPI queries returned no active advisory IDs for 28 pinned versions. npm audit reported zero findings. These checks are time-specific and exclude hardware and system dependencies.
- [GitHub Actions](https://github.com/gana16priya-png/WiShield/actions/workflows/ci.yml) runs the Windows demo suite with Python 3.11 and Node 24. Only the four named missing fixture checks below can skip. An unexpected skip, failed test or empty suite fails the runner. The separate Linux job checks the staged inventory, dataset, links and Python and npm advisories. No deployment or physical tests are included.

## v0.1.0 verification · 2026-12-21

| Check | Outcome |
|---|---|
| Python 3.11.0 full development environment | 117 passed, 0 failed, 0 skipped in 26.634 s |
| Isolated Windows copy with demo dependencies | 113 passed, 0 failed, 4 skipped in 25.014 s |
| TypeScript and Vite | Passed. Final workspace bundle 255.90 kB JS and 11.43 kB CSS before gzip |
| Edge via Playwright | Passed desktop and mobile assertions, authenticated WebSocket reconnect, chart rendering, CSV, model analytics, standing, simulated LTE fall, acknowledgement and resolution |
| Firmware wrapper and verifier | TX and RX exited 0, manifest equal to [recorded images](phase9-manifest.json). TX 730896 B, RX 730880 B. No board contact |
| Dependency consistency | pip check passed. npm audit returned zero. PyPI listed no active advisory IDs for the 28 distinct pins queried |

### Reproduction

Use [Windows setup](../README.md), then from WiShield with no server occupying 8000 run the following.

    $py = '.\.venv\Scripts\python.exe'
    & $py -B -m unittest discover
    npm.cmd --prefix frontend run check
    npm.cmd --prefix frontend run build
    npm.cmd --prefix frontend test

For the full run, prepare the [edge fixtures and dependencies](TINYML_DEPLOYMENT_GUIDE.md) including generated research data. With an approved local C compiler, build the additional fixture and repeat Python discovery.

    gcc -std=c11 -Ifirmware/components/ws_wire/include tests/wire_fixture.c firmware/components/ws_wire/wire.c -o .venv/wire_fixture.exe
    $env:WISHIELD_C_FIXTURE = '.venv\wire_fixture.exe'

The four clean-copy skips were test_host_c_encoder, test_lite, test_shared_vectors and test_stream_and_outbox. These all passed with the development fixtures. Coverage includes signal processing, dataset controls, both models, calibration, interference, emergency delivery mocks, SQLite, authorization, stream handling, scenario controls and Python/C preprocessing. Use the separate [firmware build guide](FIRMWARE_BUILD_GUIDE.md) for offline compilation.

The isolated copy used Git-visible files, a fresh .venv, local copies of the pinned Python wheels via setup.ps1 -Wheelhouse and locked npm installation. Direct script execution was blocked by Windows policy. The process-only RemoteSigned invocation worked. No system policy change. Public PyPI installation from scratch and a remote clone were not tested. The test server used a generated bootstrap credential. The interactive password prompt was not manually exercised.

Starlette warns about the httpx test client. Vite warns about the lucide-react use-client directive. Neither failed the checks. Docker, PostgreSQL, external transports, real CSI, household performance and device execution are untested. The independent [short surrogate miss](PROJECT_READINESS_AUDIT.md) remains an experimental failure regardless of passing software tests.
