# Windows loopback demo

## Existing environment and VS Code

Select WiShield\.venv\Scripts\python.exe with Python: Select Interpreter when opening the workspace root. The original Phase 2B environment deliberately omitted pip. Phase 8 added CPython's bundled pip and setuptools in place. The creation command recorded in pyvenv.cfg remains historical. From WiShield verify with

    .\.venv\Scripts\python.exe -m pip --version
    .\.venv\Scripts\python.exe -m pip list --format=json
    .\.venv\Scripts\python.exe -m pip check

Only if the module is missing, run the same interpreter with -m ensurepip --default-pip. Refresh the environment view if the editor still shows the previous error.

## Launch

From WiShield in PowerShell, use the existing .venv, installed frontend dependencies and the bundled backend/demo assets. Build once and start the combined app.

    npm.cmd --prefix frontend run build
    .\.venv\Scripts\python.exe -B -m backend.launch

Choose a unique 12–128 character admin password at the first terminal prompt. Sign in as admin at http://127.0.0.1:8000/ and open http://127.0.0.1:8000/docs after authentication. Ctrl+C stops the server. The launcher defaults to LocalAppData/WiShield/Dashboard outside the synced workspace. Keep this path private. No default credentials. The optional WISHIELD_ADMIN_PASSWORD environment variable only initializes a new database. Setting it later does not reset an account. Do not use an existing database URL for tests.

For a separate installation with Python 3.11 and Node available, review artifact licenses and prepare isolated dependencies first.

    python -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
    npm.cmd --prefix frontend ci --ignore-scripts --no-audit

The backend/demo directory contains the frozen synthetic CNN, forest and benchmark summaries for Phases 4 through 6 and 9. The dashboard works without a runs directory. See MODEL_ARCHITECTURE.md, CROSS_ROOM_EVALUATION.md and ROBUSTNESS_EVALUATION.md. No model metrics are generated as placeholders.

## Tests

    $env:WISHIELD_C_FIXTURE='.venv\wire_fixture.exe'
    .\.venv\Scripts\python.exe -B -m unittest discover
    npm.cmd --prefix frontend run check
    npm.cmd --prefix frontend test

The C fixture requires the earlier desktop build. Browser tests need installed Edge and a free port 8000. The optional multi-stage Dockerfile and compose.yaml bind the published port to loopback and include synthetic assets in the image. Docker was unavailable. Review image licenses, Linux wheels, secrets and volume permissions before using Compose.

## Security boundary

Use only fictional data on a trusted local computer. HTTP loopback cookies are HttpOnly and SameSite Strict without Secure. Production requires HTTPS/WSS, Secure cookies, hardened secret storage, MFA, encrypted databases, robust body limits, distributed rate limits, dependency review and independent authorization testing. No access from public interfaces is approved. Account privileges are assigned locally. Phase 7 commands are signed by the trusted backend after session checks. No real communication credentials or providers are configured.
