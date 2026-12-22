# Phase 7 test evidence

From WiShield in PowerShell with the existing virtual environment and C fixture:

    $env:WISHIELD_C_FIXTURE='.venv\wire_fixture.exe'
    .\.venv\Scripts\python.exe -B -m unittest discover

Baseline 79 tests passed. Recomputed Phase 6 A/B/C/D summaries matched saved records with 4/7/7/8 synthetic detections respectively. Final suite passed 97 tests in 11.488 seconds with no skips. All 18 new tests use local fixtures, simulated clocks and mock providers.

Coverage includes suspect promotion, immediate local warning, escalation, duplicate suppression, retries, total outages, offline synchronization, LTE fallback and receipts, interrupted submissions, multiple incidents, rate limits, stale and unauthorized commands, acknowledgement, resolution, cancellation, false alarms, health, detector integration, template restrictions, TLS context and missing signing keys.

An additional two-process check used runs/phase7/synthetic.sqlite. Process one at virtual second 100 triggered one mock buzzer and stored an offline primary job. Process two at second 101 reopened the same database and ran two ticks. It recorded one mock HTTPS acceptance and eleven total audit rows. No physical delivery occurred.

These results do not validate live transport authentication, radio performance, public networks, human response, clinical effectiveness, power-loss durability or continuous watchdog operation. The prototype is unsuitable for emergency reliance.
