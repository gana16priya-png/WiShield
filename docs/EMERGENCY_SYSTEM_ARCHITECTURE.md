# Emergency system / offline prototype

Phase 8 adds a [local demo consumer](BACKEND_ARCHITECTURE.md) with room-scoped destinations, configurable mock channel preferences and authenticated commands. The following describes the standalone Phase 7 service.

The single-worker Python service stores synthetic events, jobs, rate counters, health incident keys, consumed nonces and ordered audit entries in SQLite. No service starts at import. No backend, live transport or dashboard is installed.

## Integration

Pass a complete Phase 6 D replay to bridge.ingest(service, session, room, device, result). Use stable pseudonymous identifiers and a unique session for each independent recording. The bridge consumes Phase 4 raw and temporal decisions, calibrated quality flags and interference likelihood. It promotes a suspected event using the first suspect time and suppresses repeat evidence within 15 seconds of confirmation. Two genuine incidents inside that interval can merge. Recalibration flags, unusable clips and degraded windows also generate a monitoring warning. For direct integrations use Service.detect with a stable detection timestamp in microseconds and scores in [0,1]. Detection time belongs to the recording clock. created, audit and escalation use scheduler epoch seconds. No raw CSI is stored.

Run this synthetic example from WiShield using the isolated Python interpreter.

    from wishield.alerts.service import Service
    from wishield.alerts.channels import simulated
    from wishield.alerts.security import Access
    s = Service(":memory:", simulated(), Access({}, {}))
    event = s.detect("trial", 2400000, "roomA", "rxA", .81, .84, .6, True)
    print(s.get(event), s.history(event))
    s.db.close()

Use a private durable path for restart tests. Call tick on startup, periodically and when routes change. Poll Health.assess independently with ESP32 status, packet and application heartbeat timestamps in scheduler seconds, signal quality, calibration validity and notification availability. Default freshness is five seconds and minimum quality .75. Stale or reversed clocks, offline internet, unregistered modem, missing routes, local warning failure or outstanding delivery failures can cause degraded status. All inputs are injected. A stopped process cannot detect its own death. An independent watchdog is required.

## Future interfaces

get returns a snapshot with per-recipient jobs. history returns the transitions and attempts. changes(after) returns ordered audit deltas. synchronize advances a caller-owned cursor only through accepted entries. A future trusted sink must persist the cursor, deduplicate by installation and sequence, and fetch current snapshots as needed. No replication endpoint exists. Never expose direct store access or receipt handling to clients.

See [workflow](ALERT_ESCALATION_WORKFLOW.md), [cellular](CELLULAR_FALLBACK_GUIDE.md), [security](SECURITY_AND_PRIVACY.md) and [test evidence](EMERGENCY_TEST_REPORT.md).
