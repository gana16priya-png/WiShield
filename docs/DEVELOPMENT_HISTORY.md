# Historical phase notes

Earlier commands and phase gates are historical. See [current instructions](../README.md).



**Phase 7 | Emergency workflow simulation.** See [architecture and local example](EMERGENCY_SYSTEM_ARCHITECTURE.md), [security limits](SECURITY_AND_PRIVACY.md) and [test results](EMERGENCY_TEST_REPORT.md). Only mock providers were used. No operational alert service exists.

**Phase 6 | Offline interference experiments.** See [monitoring logic](BATHROOM_INTERFERENCE_MITIGATION.md), [synthetic outcomes](ROBUSTNESS_EVALUATION.md) and [charts](phase6-synthetic.html). No physical bathroom measurements.

**Phase 5 | Offline room calibration.** Read the [architecture](ADAPTIVE_CALIBRATION.md), [setup guide](ROOM_SETUP_GUIDE.md), [synthetic comparison](CROSS_ROOM_EVALUATION.md) and [plots](phase5-synthetic.html). Physical validation remains pending.

WiShield is an experimental, camera-free and wearable-free project for detecting falls and monitoring human activity using Wi-Fi channel state information (CSI). The design targets local processing on ESP32-S3 hardware to minimize disclosure of household routines.

**Phase 4 | Offline ML experiments on simulated CSI.** See [synthetic results](MODEL_EVALUATION.md), [charts](phase4-synthetic.html), [training and inference](MODEL_ARCHITECTURE.md) and [dataset format](DATASET_GUIDE.md). Both Phase 3C applications compiled. See the [bench guide](bench.md) and [WS1 protocol](wire.md). See the [build results](build-results.md). No device has been flashed or tested. Explore the [eight simulated scenarios](synthetic-gallery.html) and [processing methods](processing.md). Hardware capture, real-data models, alerts and production user interfaces are pending. No clinical, detection or emergency-response performance has been established.

