# Phase 10A readiness decision · 2026-12-21

Historical evidence. The [revised software decision](SOFTWARE_READINESS_REPORT.md) postpones physical work.

Proceed only to an explicitly authorized dry commissioning trial. No physical validation, participant measurements, medical certification or emergency assurance.

| Phase and feature | Classification | Evidence or open gate |
|---|---|---|
| 1 provenance | Implemented | [Reference register](../THIRD_PARTY_NOTICES.md). Reference unchanged. Original license subsequently set to Apache-2.0, mixed starter headers, SDK binary and release attribution review still open |
| 2 isolated project | Implemented | Python 3.11.0, pip check clean, [versions](../experiments/phase10a/versions.json), frontend lock and SDK records. No new dependencies |
| 3 TX and RX | Hardware-dependent | Both compile and verify offline. RF, gain, CSI mapping, throughput, serial and resets untested |
| 3 serial acquisition | Partially implemented | Win32 transport, discovery, validation, labels, pause and retry. Mock tested. Identity relies on labels and link, host alignment approximate |
| 3 preprocessing | Implemented | Host filters, windowing, spectral and statistical tests. Physical parameter validity unknown |
| 4 forest and lightweight CNN | Implemented | Synthetic checkpoints and retraining. No real generalization evidence |
| 5 adaptive calibration | Simulated | Verified vacancy required. Profile acceptance, drift and freeze tested offline |
| 6 interference mitigation | Simulated | A–D offline replay. No physical water study |
| 7 escalation | Simulated | Local persistent state, acknowledgement and retry tests |
| 7 cellular fallback | Partially implemented | Mock transport. No carrier, modem driver or delivery evidence |
| 8 FastAPI and React | Implemented | Local authenticated simulation and browser checks. Live physical ingestion not implemented |
| 8 interactive demonstration | Simulated | Local login, charts, reconnect, model panel, fall, mock fallback and acknowledgement |
| 9 embedded inference | Hardware-dependent | Portable C tested on host and linked on S3. Device execution unknown |
| 9 offline operation | Partially implemented | Local inference and bounded volatile queue. No commissioned delivery, durable device recovery, physical buzzer or application watchdog hook |
| 10A short surrogate check | Failed | All A–D arms missed one of one marked synthetic positives. No positives detected in seven negative trials per arm. No edge reports |

## Rebuild and test evidence

Rebuilt both targets locally via [commands](ESP32_FLASHING_GUIDE.md). Both exited 0. No compiler warnings observed in incremental logs. Offline verifier matched [Phase 9 manifest](phase9-manifest.json) exactly. TX/RX application bytes 730896/730880, remaining factory space 317680/317696. Shared static D/IRAM 108639/109851 B. No runtime RAM measurement.

ESP32-S3, 16 MB DIO 80 MHz, PSRAM disabled, single 1 MiB factory image at 0x10000, bootloader 0x0 and partition table 0x8000. Channel 6, link 1, nominal 50 Hz, 20 MHz non-HT LLTF, raw and sample queues 32 each, alarms and reports 8 each. UART0 921600 8N1 WS1 plus WE1, hybrid mode 3 model 901, 64×4 input and 16-frame stride. Task watchdog initialized with 5 s timeout, idle checks both cores and panic disabled. Read [edge limitations](EDGE_AI_ARCHITECTURE.md). [Optimization evidence](MODEL_QUANTIZATION_REPORT.md) covers host-only synthetic comparisons.

From WiShield with WISHIELD_C_FIXTURE set to .venv\wire_fixture.exe, .venv Python -B -m unittest discover passed 110 baseline tests then 116 in 23.655 s. Starlette emitted an httpx deprecation warning. npm.cmd --prefix frontend run check, run build and test passed. The initial browser teardown logged WinError 10054 after assertions. Two reruns passed cleanly after explicit WebSocket closure.

[Research smoke procedure](RESEARCH_EVALUATION_PLAN.md) exercised mock serial, manifests, both trainers, INT8 conversion, five forest room holdouts, A–D, failure CSV and SVG in runs/10a/c573ce076f2047e5aae1f2050158a709/evaluation-v2. Two training epochs and two-second activity clips were deliberately short software checks. Only ~1 s followed the onset, insufficient for the proposed ten-second observation. Cause of the missed event remains open. Do not tune against this holdout. No physical results plotted.

Next review [parts](HARDWARE_BILL_OF_MATERIALS.md), [wiring](HARDWARE_CONNECTION_GUIDE.md), [safety](HUMAN_PARTICIPANT_SAFETY.md), [protocol](EXPERIMENTAL_PROTOCOL.md) and [validation gates](VALIDATION_CHECKLIST.md). No Phase 10B authorization assumed.
