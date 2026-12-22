# Dry bench procurement specification

Proposed parts only. Verify received revision, markings and supply ratings before use. No purchases or device checks.

| Mandatory for the paired bench | Quantity | Specification |
|---|---:|---|
| [ESP32-S3-DevKitC-1 v1.1](https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32s3/esp32-s3-devkitc-1/user_guide_v1.1.html) | 2 | N16R8, WROOM-1 PCB antenna, 16 MB flash and 8 MB octal PSRAM. Label TX01 and RX01. |
| USB data cable | 2 | Shielded USB-A to Micro-B, data capable, 1 m, ≥1 A, for the two USB-to-UART bridges. Match host connector. |
| USB power and host | 1 set | Windows PC with two powered data ports or self-powered compliant data hub with rated 5 V adapter, budget ≥1 A per port simultaneously plus hub overhead. Verify data-mode current limits and rail droop. |
| Dry mounts | 2 sets | Nonmetal stand, adjustable clamp, insulated standoffs, strain relief and cable ties per board. Tape measure, angle gauge and labels for the pair. |
| Protective covers | 2 | Ventilated nonconductive bench enclosures with antenna clearance and USB access. No wet-location rating assumed. |

[Espressif supply guidance](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32s3/schematic-checklist.html) specifies at least 500 mA at 3.3 V for the chip supply design. DevKit USB feeds its onboard regulator. The USB budget is a proposed reserve, with actual peaks pending measurement. No separate regulator on the USB-only bench.

| Optional | Quantity | Compatibility and limits |
|---|---:|---|
| [Waveshare SIM7600G-H 4G Module](https://www.waveshare.com/wiki/SIM7600G-H_4G_Module) | 1 | Exact translated carrier, 5–26 V VIN, VIO open for 3.3 V UART. Confirm schematic revision. Exclude bare module and HAT substitutions. |
| Cellular supply | 1 | Independent regulated protected 5 V DC 3 A supply, matching polarity, short rated cable and fused harness sized by qualified installer. Verify VIN stays in range under transmit bursts before approval. [Carrier's regulator rating](https://www.waveshare.com/SIM7600G-H-4G-Module.htm) is output capacity, not measured input current. |
| SIM and antenna | 1 each | Provisioned 1.8/3 V nano-SIM with local LTE bands and SMS support confirmed by operator, supplied matching LTE MAIN antenna and pigtail. Verify connector and regional approvals. No assumed 2G service. |
| [PS1240 passive piezo](https://www.adafruit.com/product/160) | 1 | 3–30 Vpp, 4 kHz drive proposal. One 1 kΩ ¼ W series resistor, insulated jumpers. Check actual loaded swing and audibility. |
| Instruments | 1 set | Calibrated logging USB power analyzer passing data, scope, high impedance 3.3 V logic analyzer and suitable probes. Record calibration, resolution and uncertainty. |

A router, active alarm, modem and test SIM are unnecessary for CSI capture. No optional external communication is authorized.
