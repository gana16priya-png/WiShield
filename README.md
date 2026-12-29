# WiShield

**Camera-free Wi-Fi sensing research, from synthetic radio signals to a local response dashboard.**

[![CI](https://github.com/gana16priya-png/WiShield/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/gana16priya-png/WiShield/actions/workflows/ci.yml)
[![Apache 2.0](https://img.shields.io/badge/license-Apache--2.0-12695f)](LICENSE)
[![Latest release](https://img.shields.io/github/v/release/gana16priya-png/WiShield)](https://github.com/gana16priya-png/WiShield/releases/latest)
[![Python 3.11](https://img.shields.io/badge/Python-3.11-32658c)](backend/requirements.txt)
[![React 19](https://img.shields.io/badge/React-19-14718a)](frontend/package.json)
[![ESP32-S3 firmware source](https://img.shields.io/badge/ESP32--S3-firmware_source-76404a)](docs/HARDWARE_ROADMAP.md)

WiShield turns generated Wi-Fi channel state information (CSI) into activity predictions, then tracks how a possible fall moves through confirmation, escalation and caregiver acknowledgement. Explore the signal, the model decision and the delivery audit in one local application.

**[75-second demo](docs/DEMO_MODE_GUIDE.md) · [Quick start](#start-on-windows) · [Evaluation and failure case](#what-the-software-tests-show)**

| Working software | Simulated inputs and actions | Awaiting hardware |
|---|---|---|
| Signal processing, CNN inference, FastAPI, SQLite, React and WebSockets | CSI, room conditions, device outages, alerts and LTE receipts | Physical CSI, on-board timing and real-world reliability |

[![Animated preview of simulated signals, scenario controls, escalation and model results](docs/wishield-demo.gif)](docs/DEMO_MODE_GUIDE.md)

![WiShield desktop dashboard showing four simulated rooms and raw and filtered CSI](docs/dashboard-desktop.png)

Dashboard screenshots include [Lucide and Feather icons under ISC and MIT](THIRD_PARTY_NOTICES.md#dashboard-artwork-and-screenshots). Preserve both notices when sharing captures.

## Start on Windows

Use Python 3.11 with venv and pip, Node.js 24 or 26 with npm and a current browser. The reviewed local environment used Node 26.3.0 and npm 11.16.0. No ESP32, external service credentials, pretrained downloads or ESP-IDF installation are required for the demo. Initial dependency installation needs registry access or prepopulated caches.

From the directory containing this README, review the scripts, then run in PowerShell.

```powershell
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File .\setup.ps1
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File .\start_demo.ps1
```

The policy applies only to the invoked process. Respect managed execution policies. Setup creates a local .venv when absent, installs pinned [Python packages](backend/requirements.txt), uses [npm's lockfile](frontend/package-lock.json) on a fresh frontend and builds the dashboard. It preserves existing node_modules. For repeat launches run only the second command. If the app is already built, an equivalent direct launcher is `.\.venv\Scripts\python.exe -B -m backend.launch`.

Choose a unique 12–128 character password on first launch. Open [the dashboard](http://127.0.0.1:8000/) and sign in as **admin**. [API docs](http://127.0.0.1:8000/docs) require an administrator session. Stop the foreground process with **Ctrl+C**. The default local data folder is `%LOCALAPPDATA%\WiShield\Dashboard`. Use fictional data only. Read the [deployment guide](docs/DEPLOYMENT_GUIDE.md).

## Try a three-minute demonstration

1. Open **Live monitoring**. Compare raw amplitude, filtered traces, subcarriers and the spectrogram.
2. In **Demo controls** choose a room. Switch between empty, standing, walking, sitting, lying down and running water. Compare the requested input and the CNN prediction.
3. Select **Prolonged inactivity**. This explicitly advances simulated quiet time by 180 seconds. Review the warning in **Emergency alerts** and resolve it.
4. Choose **LTE fallback**, then **Potential fall**. Inspect the delivery audit. Try **Escalate now** before acknowledgement, acknowledge and resolve the incident. Restore internet.
5. Toggle the receiver off and on, try poor signal, then recalibrate. Inspect activity history and model comparisons. Device controls operate on software fixtures.

[Full walkthrough](docs/DEMO_MODE_GUIDE.md) · [Dashboard guide](docs/DASHBOARD_USER_GUIDE.md) · [Mobile alert screenshot](docs/dashboard-mobile.png)

See [scenario controls](docs/demo-controls.png) and the [static replay proposal](docs/STATIC_DEMO_PLAN.md). No public demo is deployed.

## Architecture

```mermaid
flowchart LR
    S[Synthetic CSI] --> V[Validate and window]
    V --> R[Raw evidence]
    V --> C[Vacancy profile and interference filters]
    R --> M[Host CNN and temporal confirmation]
    C --> M
    M --> A[Local emergency state machine]
    A --> N[Mock primary and LTE delivery]
    A --> D[(SQLite)]
    D --> F[FastAPI and WebSocket]
    M --> F
    F --> U[React dashboard]
    U -->|Authenticated controls| F
    F -->|Scenario selection| S
```

- **Sensing and ML.** Python generates complex CSI. The host pipeline processes amplitudes from bins 2–5 in 64-frame windows at nominal 50 Hz, advancing by 16 frames. Statistical and frequency features feed a Random Forest baseline. A compact 1D-CNN drives the demo.
- **Calibration and interference.** Per-link vacancy profiles track robust center, noise and reliability. Interference experiments include water and environmental overlays. The original evidence remains available to temporal confirmation.
- **Response.** Suspected events, confirmation, local warnings, escalation, retries, acknowledgement and resolution have distinct states. All transports are mocks. A simulated receipt cannot establish assistance.
- **Interface.** FastAPI, SQLAlchemy, SQLite and authenticated WebSockets serve React, TypeScript, Tailwind and Vite. Updates represent periodic generated clips.
- **Edge research.** Offline LiteRT conversion and a portable C candidate support comparisons. ESP-IDF firmware is separate from the dashboard. No device executes during the demo.

## What the software tests show

The recorded host comparison used **96 correlated synthetic windows**, including 12 positive windows from four fall-like clips. The same generator family produced training and test signals. These counts describe classification on those fixtures only.

![Host results on synthetic windows](docs/model-comparison.svg)

| Host candidate | Correct / 96 | Missed positive windows / 12 |
|---|---:|---:|
| Random Forest | 88 | 3 |
| 1D-CNN | 91 | 0 |
| LiteRT INT8 | 90 | 0 |
| Portable C | 90 | 0 |

**Event-level failure.** In a separate two-epoch smoke run all four host pipelines missed the only held-out surrogate event. The two-second clip left about one second after onset. Its cause remains unresolved. Window classification cannot establish emergency performance.

[Host comparison](docs/MODEL_QUANTIZATION_REPORT.md) · [Failure case](docs/PROJECT_READINESS_AUDIT.md) · [Actual model screen](docs/phase9-dashboard.png) · [Test report](docs/FINAL_TEST_REPORT.md)

## Repository

| Path | Contents |
|---|---|
| `wishield/` | Acquisition, processing, models, calibration, bathroom experiments, alerts, edge and research tools |
| `backend/` | Local service, database and frozen synthetic demo artifacts |
| `frontend/` | React client, charts, design system and Edge walkthrough |
| `firmware/` | Independent ESP-IDF transmitter and receiver projects |
| `experiments/`, `datasets/` | Configurations, empty templates and the reproducible synthetic dataset |
| `tests/` | Python unit and integration tests and desktop C fixtures |
| `docs/` | Methods, safety, development history, screenshots and evidence |

## Verify

[CI](https://github.com/gana16priya-png/WiShield/actions/workflows/ci.yml) runs on pushes and pull requests. See [contributing](CONTRIBUTIONS.md) and [private security reporting](SECURITY.md).

Stop the application before browser testing. The browser suite uses installed Microsoft Edge and a fresh local test store on port 8000.

```powershell
.\.venv\Scripts\python.exe -B -m unittest discover
npm.cmd --prefix frontend run check
npm.cmd --prefix frontend run build
npm.cmd --prefix frontend test
```

The full research suite additionally uses desktop C fixtures, conversion packages and generated training runs. Missing optional fixtures may skip tests on a new installation. See [test prerequisites](docs/FINAL_TEST_REPORT.md), [ML architecture](docs/MODEL_ARCHITECTURE.md), [retraining](docs/RESEARCH_EVALUATION_PLAN.md) and [edge conversion](docs/TINYML_DEPLOYMENT_GUIDE.md).

## Scope and ownership

Physical ESP32 setup, real CSI measurements and participant research are postponed. The [deferred hardware roadmap](docs/HARDWARE_ROADMAP.md) starts with separately approved dry-bench testing. Read the [feature audit](docs/FEATURE_STATUS.md), [known limitations](docs/KNOWN_LIMITATIONS.md) and [security review](docs/SECURITY_AUDIT.md).

WiShield is an experimental software prototype. It has no clinically established accuracy, medical certification or operational emergency delivery. Never rely on it for safety. Keep the demo local and use fictional identities.

Espressif's [ESP-CSI](https://github.com/espressif/esp-csi/tree/8633d67152db2808f141cc1595970aa9cf406045) is a reference. The independent firmware uses ESP-IDF. See [third-party acknowledgements](THIRD_PARTY_NOTICES.md), [change history](CHANGELOG.md) and [release gates](docs/RELEASE_CHECKLIST.md). Original WiShield source, documentation, [synthetic dataset](datasets/README.md), model checkpoints and original graphics are available under [Apache License 2.0](LICENSE). Third-party components and artwork retain their own terms. See the [publication assessment](docs/PUBLICATION_CLEARANCE.md).
