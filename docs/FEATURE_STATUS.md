# v0.1.0 feature audit

All observations are software-only. The label in the simulator describes its input. A different CNN prediction is a result to inspect.

| Area | Working evidence | Boundary |
|---|---|---|
| CSI simulation and acquisition | Generated complex samples, WS1 parser, mock disconnect and retry, annotation and export | Win32 serial adapter exists. No port access tested |
| Signal processing | Magnitude, phase, Hampel filtering, smoothing, normalization, window statistics, FFT and STFT | Hardware jitter and carrier stability unknown |
| Forest and 1D-CNN | Offline training and prediction, bundled synthetic checkpoints, host CNN replay | Forest is a comparison model. No physical data |
| Adaptive room calibration | Per-link profiles, vacancy gate, drift, rollback, demo recalibration | Demo generates its own quiet baseline |
| Interference | Generated shower and other overlays, A-D replay, raw evidence retained | No measured water signatures |
| Confirmation | Temporal confirmation, uncertainty and duplicate suppression | Short synthetic event miss remains in [earlier evidence](PROJECT_READINESS_AUDIT.md) |
| Inactivity | Quiet-history review and explicit simulated 180 s jump to a warning | No elapsed-time occupancy guarantee |
| Emergency management | Local state machine, audit, cancellation checks, acknowledgement, retry and escalation | All recipients and communication are simulated |
| GSM/LTE | Mock registration, SMS, failures and recovery | No modem driver or actual delivery |
| API and storage | FastAPI, SQLAlchemy, SQLite, restricted simulated ingestion, audit projection | Separate alert and dashboard transactions. PostgreSQL untested |
| Access | Password hashing, timed sessions, room permissions, server-side event checks | Local trust boundary only |
| Browser | Ten views, room and device forms, caregiver scope, CSV, charts, WebSocket reconnect, demo controls | Sampled synthetic replay. No board feed |
| Edge conversion | LiteRT exports and host C comparisons | New model versions require explicit deployment work |
| ESP32-S3 | Both targets compiled and verified | Profile loading, warning, persistence, forwarding, reconnection and watchdog application hooks are weak stubs |
| Offline mode | Local demo with no network provider, simulated transport failure, bounded device queue | Persistent device recovery unavailable |

No blocked feature is required for the local simulator. See [limitations](KNOWN_LIMITATIONS.md).
