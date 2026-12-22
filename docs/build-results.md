# WiShield ESP32-S3 build record

**19 December 2026.** Local compilation and file-only verification. No USB port was opened, no device was flashed and no signal measurement was performed. See [bench instructions](bench.md), [artifact manifest](build-manifest.json) and [third-party review](../THIRD_PARTY_NOTICES.md).

## Results

Both final builds and size commands exited successfully. No compiler warning or linker error was found in the final logs. A path named deprecated/gdma_legacy.c is an SDK filename. PowerShell rendered informational stderr from the size command as a native error record despite its zero exit code.

| Bytes | Transmitter | Receiver |
|---|---:|---:|
| Application binary on disk | 730,896 | 725,248 |
| Factory partition capacity | 1,048,576 | 1,048,576 |
| Remaining after padded binary | 317,680 | 323,328 |
| Linker image estimate | 730,773 | 725,133 |
| Flash code | 521,618 | 517,606 |
| Flash data | 100,084 | 98,756 |
| Dedicated IRAM used / total | 16,384 / 16,384 | 16,384 / 16,384 |
| Shared D/IRAM used | 108,639 | 108,347 |
| Shared D/IRAM remaining | 233,121 | 233,413 |
| Initialized .data in D/IRAM | 19,744 | 19,744 |
| Zero-initialized .bss in D/IRAM | 15,984 | 15,992 |
| RTC slow / fast usage | 32 / 24 | 32 / 24 |
| Bootloader binary | 20,592 | 20,592 |
| Partition table | 3,072 | 3,072 |

The current size tool counts 32 bytes of RTC slow memory omitted from the legacy total. Use the padded binary size for partition checks. Memory categories overlap. Each role's artifacts are under %LOCALAPPDATA%/WiShield/build/<role>. Keep bootloader, partition table and application together. See tx-final.log, receiver.log, tx-size.log and rx-size.log in the installation root.

The verifier checked the S3 target, UART0 GPIO 43/44 at 921600, secondary console disabled, 1000 Hz RTOS ticks, matching link 1/channel 6/requested rate 50, receiver CSI enabled and partition fit. The SDK interpreter's `python -m esptool --chip esp32s3 image_info <file>` validated checksums and validation hashes of both applications and bootloaders. This verifies file integrity only. All 39 host tests passed with the desktop C fixture enabled. No hardware tests occurred.

## Toolchain provenance

The [v5.5.7 release](https://github.com/espressif/esp-idf/releases/tag/v5.5.7) is a stable patch on the 5.5 branch. Its ESP-NOW send callback matches the transmitter's esp_now_send_info_t interface. The SDK commit is 90072eb93770b5edeea9fe97456a240fc71645fd. The complete submodule ZIP from the official release matched GitHub's published SHA-256 `78d691644a0033ccf36e4e4e5efd59466afe5a5a91af6435939d72654b2d6709`.

Windows tar could not create 16 Unix link entries. They were extracted from that archive as link text, as in a Windows Git checkout with symlinks disabled. A subsequent check compared all 28,397 non-Git file CRCs against the verified ZIP with zero differences. ESP-IDF reports v5.5.7-dirty. With command-scoped Windows file-mode and link handling, Git listed no tracked top-level differences excluding submodules. No global Git settings were changed. The Wi-Fi and PHY gitlinks were checked separately.

The SDK, its Python 3.11 environment, tools and builds are under the installing user's LocalAppData/WiShield. All 11 tool archive SHA-256 values matched the release tools.json manifest. IDF tool checks, Python constraints checks and pip check passed. Core versions are Xtensa GCC 14.4.0 (esp-14.4.0_20261030), CMake 3.30.2 and Ninja 1.12.1. No administrator install was needed. The host test venv remains separate.

## Changes that affected the build

- Both CMake projects use MINIMAL_BUILD with explicit direct dependencies. Project version phase3c avoids a git-describe lookup in a repository without a first commit.
- The first transmitter configuration silently selected 115200 baud in default UART mode. That build was canceled. Custom UART0 now selects 921600 baud on S3 GPIO 43/44. Secondary console output is disabled. Active builds use a separate s3config. Never use the obsolete sdkconfig for flashing.
- Firmware uses RAM-only network configuration. Disable Wi-Fi NVS and persistent PHY calibration because startup does not initialize NVS. Expect full radio calibration at startup. This needs board validation.
- Defaults use a single 1 MiB factory app partition on the SDK's 2 MiB DIO 80 MHz flash layout. This describes a build profile, not the installed capacity or validated settings of a board.

## Memory and interface review

- RX main-task stack was raised to 6144 bytes for the consumer's frame, 400-byte line buffer, formatting and stdio. A target-compiler static assertion confirmed sizeof(ws_frame) is 160 bytes. Queue storage is 32 x 160 = 5120 bytes of dynamic allocation plus control overhead. Allocation failure aborts startup explicitly. No per-frame heap allocation is performed by WiShield's callback. Radio, task and libc allocations still need runtime profiling.
- The callback copies 128 bytes before the driver buffer expires. Sender identity, channel, non-HT mode, 20 MHz and length are checked. Nonblocking enqueue failures increment the drop counter. The queue consumer does the checksum, serialization and synchronous writes. Full queues and UART stalls remain possible. A failed write stops normal acquisition.
- RX enables CONFIG_ESP_WIFI_CSI_ENABLED and registers the public CSI API callback. The LLTF-only layout and ESP-NOW broadcast delivery need physical confirmation. Actual RF loss cannot be inferred from the callback sequence. Review [WS1](wire.md) for Q/I order, first-word masking, counter semantics and CRC scope.
- At 8N1 the UART ceiling is 92,160 bytes/s. At the configured 50 frames/s, a conservative 400 bytes/frame requires 20,000 bytes/s before additional logs. These are calculations, not throughput measurements. Real boot messages, control lines, bridge support and OS buffering can affect delivery.
- Dedicated static IRAM is a distinct region from shared D/IRAM. Monitor the linker map for spill into shared memory. Measure heap minimum, largest free block, stack high-water marks, drops and reset causes on authorized boards before adding inference. Map headroom is not a heap measurement.
