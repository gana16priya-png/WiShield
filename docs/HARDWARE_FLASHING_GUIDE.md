# Phase 10 prerequisites / no flashing performed

Separate approval is required before any device operation. Use two [ESP32-S3-DevKitC-1-N16R8 boards](https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32s3/esp32-s3-devkitc-1/user_guide_v1.1.html) with ESP32-S3-WROOM-1, 16 MB flash, 8 MB PSRAM and PCB antennas. Confirm module markings, board revision, connector type and actual memory. Provide two data-capable USB cables matching each USB-to-UART port, independent reliable USB power, two visible COM ports, and the approved Windows host with ESP-IDF and a bridge supporting 921600 baud. Use stable dry fixtures with clearance for antennas. For power tests use a calibrated logging power analyzer with a documented supply and sampling point. No router, modem or buzzer is needed for the first paired CSI bench. Testing those interfaces requires separate approved hardware.

## Only after explicit board-specific authorization

1. Identify TX and RX by physical label and COM assignment. Protect existing device contents. Verify the correct 16 MB configuration and rollback plan. Do not erase flash or reuse an unknown board without review.
2. Validate checksums, target, partition table and matching link settings. In the approved SDK shell, set role to transmitter or receiver and port to its confirmed USB-UART device. Do not use the obsolete Phase 3C output.
3. The following template is for a future authorized operator. It can rebuild and writes flash.

       $out = Join-Path $env:LOCALAPPDATA "WiShield\phase9\$role"
       $config = Join-Path $out 's3config'
       idf.py -C "firmware/$role" -B "$out" -D "SDKCONFIG=$config" -D PROJECT_VER=phase9 -p "$port" flash

4. Verify boot output and capture at UART0 921600 8N1, no concurrent readers. Confirm raw bin map, timing jitter, tap gain and packet availability before inference. Use a dry, controlled empty-room setup first. Never stage unsafe falls.
5. Compare matched host-only and hybrid trials. Log callback gaps, RF transmission counts, queue loss, heap minima, task stack high-water marks, per-window latency distributions, power and reset reasons. Exercise link loss, queue saturation and restart. No real emergency recipients. Stop on unstable power, repeated resets or degraded observation. No Phase 10 acceptance criteria have yet been approved.
