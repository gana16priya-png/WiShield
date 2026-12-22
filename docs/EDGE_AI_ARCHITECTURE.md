# Phase 9 / embedded candidate

Phase 10A [paired evaluation](RESEARCH_EVALUATION_PLAN.md) records WS1 and WE1 independently and requires complete sequence and time alignment before pairing. Retrained LiteRT exports remain offline artifacts. Neither firmware model 901 nor its deployment contract changed.

Decision: use the original portable C kernel in firmware. Keep LiteRT for host parity checks and the Python CNN as the fallback. An S3 build is not evidence of sensor accuracy, reliable timing or standalone emergency protection.

## Data path

The receiver validates the sender, non-HT layout, channel and length. The CSI callback copies signed Q/I for bins 2–5 starting at byte four into a 32-entry queue with zero wait. These bins avoid the possibly invalid first word. A separate 32-entry raw queue preserves WS1 in host and hybrid modes. Wi-Fi does no inference or serial writes. The inference task consumes samples at priority 5, the sync task runs at 3 and app_main owns UART. A full sample queue causes a detectable sequence discontinuity when processing resumes. Wireless packets lost before the callback have no sequence evidence. Strict time checks may reject normal jitter and require bench characterization.

The kernel computes magnitudes, uses a 64 by 4 ring and evaluates every 16 frames at 50 Hz. A missing sequence, interval outside 16–24 ms, RSSI below -85 dBm, clipping, inactivity timeout or flat mean trace resets evidence and reports a fault. The original path uses (amplitude − 64)/16. Optional profile processing subtracts room medians, scales by 2/max(1,MAD noise), weights reliable bins, recenters at 64 and smooths with 75% current and 25% previous output. It cannot veto the raw fall score. The profile is provided by a board hook at boot. Default builds have no commissioned room profile. Match setup, gain, bins, device, channel and room before provisioning. The kernel checks numeric bounds, version presence, link and channel. It cannot authenticate profile provenance.

The raw classifier reports the strongest label above .55 or unknown. A fall score of at least .55 on either path with a raw eight-frame excursion of at least 22 starts suspicion. Three subsequent quiet tails with variance ≤9 or four consecutive strong windows produce an event. Expiry is 4 s and cooldown 15 s. These are experimental values. Preserve host analysis for spectral features, PCA, wavelets, full interference policy and room adaptation. The simplified embedded policy does not reproduce the entire Phase 6 engine.

## Operating modes

Set WS_MODE under WiShield inference via menuconfig. 1 sends WS1 for the existing host acquisition path. 2 emits only edge telemetry. 3 is the compiled hybrid default, producing both. Only the 50 Hz model contract is valid for inference. Other rates deliberately report degraded status. The transmitter and receiver must use matching link, channel and rate.

WE1 lines report boot ID, mode, model ID 901, sequence, timer microseconds, state (-1 fault, 1 normal, 2 pending, 3 event), class index, raw top confidence, maximum fall score, compute microseconds, free heap bytes, reset count for invalid windows, emergency queue overflow count, lost telemetry count and calibration flag. Class order follows Phase 4. Use device alias, boot ID and sequence together for identity. WE1 is advisory, unauthenticated and lacks a checksum. It cannot authorize notifications or acknowledgement. SerialSource separates WE1 from WS1. Read its latest edge record or notify callback. Hardware data is not injected into demo API endpoints.

A local event calls ws_warn and posts to a bounded queue. The sync task offers persistence and reconnect hooks, then retries the oldest entry until durable transport receipt. The reference weak hooks intentionally provide no physical warning, NVS persistence, transmission, cellular service or independent watchdog recovery. The RAM queues can overflow and reset loses their contents. The SDK watchdog is distinct from application liveness. Production needs authenticated store-and-forward, reboot replay, bounded backoff, delivery reconciliation and separate human acknowledgement. No live delivery was attempted.

## Framework assessment

- [TFLite Micro](https://github.com/tensorflow/tflite-micro) uses Apache-2.0. A static arena and operator resolver would require target checks for Conv2D, SplitV, ReduceMax, concatenation, fully connected and softmax versions. The desktop interpreter does not establish micro support.
- [ESP-DL](https://github.com/espressif/esp-dl) uses MIT at repository level and its own quantization and deployment route. This would add another conversion and memory validation step.
- [ESP-NN](https://github.com/espressif/esp-nn) uses Apache-2.0 and provides optimized S3 kernels. Evaluate vector acceleration after profiling. It is not a complete graph runtime.
- Portable C fuses unequal regional pooling and keeps one 32-value activation vector. It directly represents this small model without a new firmware library or tensor allocator. No claim of speed advantage on S3. No framework code was copied into the firmware.
