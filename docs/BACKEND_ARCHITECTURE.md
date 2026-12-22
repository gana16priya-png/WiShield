# Local dashboard service

Phase 10A keeps the [research collector](REAL_CSI_COLLECTION_GUIDE.md) isolated. Its serial frames and telemetry never enter this demo database or trigger delivery. A physical adapter remains pending authenticated source binding, privacy review, data freshness checks and [integration gates](VALIDATION_CHECKLIST.md).

The FastAPI factory in backend/app.py owns a single scheduler, SQLAlchemy sessions and opaque session tokens. Its lifespan initializes Phase 7 on the serving thread. Every six seconds plus processing time it synthesizes a complete 256-frame clip per paired room. Phase 5 generates a verified synthetic vacancy profile. Phase 6 evaluates the frozen Phase 4 CNN on raw and processed windows. Confirmed events enter the existing Phase 7 state machine. Active simulation changes use the same path. No hardware or external recipients.

The event loop publishes bounded signal snapshots every two seconds. Browser state replaces previous traces. The dashboard stores summaries and projections. Raw CSI remains transient. Host processing time covers replay only. This is sampled clip replay, without continuous device monitoring. The scheduler checks escalation at cycle boundaries. Inference and local SQL run synchronously and can block requests. Use one worker only. Sixteen rooms maximum. No distributed failover or real delivery guarantees.

The two SQLite stores commit separately. Reopening projects the entire alert audit again. A failed projection can lag authoritative state. At launch the synthetic generator starts fresh and builds new calibration snapshots. Latest activity, user settings and emergency history persist. Read [schema](DATABASE_SCHEMA.md), [API](API_DOCUMENTATION.md) and [deployment](DEPLOYMENT_GUIDE.md).
