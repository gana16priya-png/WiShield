# Phase 9 build and host evidence

Windows host with approved ESP-IDF v5.5.7-dirty and Xtensa GCC. Both builds completed. No compiler warning or linker error was found in the final logs. Verified receiver linker symbols ws_predict, ws_push and read-only kernel storage. Both applications and both bootloaders passed esptool offline checksum and validation hash checks. [Manifest with hashes and linker totals](phase9-manifest.json).

| Bytes | TX | Hybrid RX |
|---|---:|---:|
| Application binary | 730896 | 730880 |
| Factory partition | 1048576 | 1048576 |
| Remaining partition | 317680 | 317696 |
| Flash code | 521618 | 522434 |
| Flash data | 100084 | 99556 |
| IRAM used / available | 16384 / 16384 | 16384 / 16384 |
| Shared D/IRAM static | 108639 | 109851 |
| Shared D/IRAM remaining | 233121 | 231909 |
| .data | 19744 | 19744 |
| .bss | 15984 | 17496 |
| RTC slow / fast | 32 / 24 | 32 / 24 |
| Bootloader | 20592 | 20592 |
| Partition table | 3072 | 3072 |

Receiver binary grew 5632 bytes relative to Phase 3C. The .bss increase was 1504 bytes. Shared memory categories overlap. Neither free partition nor shared linker headroom measures runtime heap. Dedicated IRAM is fully allocated. Both builds target 16 MB flash with one factory slot. Only hybrid receiver and transmitter were cross-compiled. Host, edge-only and mixed wire routing were exercised with mocks.

## Desktop verification

The desktop C fixture consumed the synthetic 256-frame pulse, producing 13 windows and one event. Desktop sizeof values were 1080 bytes for ring state, 48 bytes for a result and 400 bytes for the eight-slot outbox. Shared Q/I calibration vectors matched Python within 0.0001 amplitude units. Validated malformed input, profile rejection, discontinuity reset, queue bounds, out-of-order receipt rejection and protocol version mismatch. See [model results](MODEL_QUANTIZATION_REPORT.md).

No physical latency, energy, sustained throughput, loss, peak RAM or alarm delivery measurement exists. The dashboard displays the actual active host simulator. The recorded C benchmark is host-only.
