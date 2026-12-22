# Proposed wiring for separate approval

Use the [v1.1 header tables and board drawing](https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32s3/esp32-s3-devkitc-1/user_guide_v1.1.html). Verify pin 1, connector legends, continuity and actual revision with power off. Stop on any mismatch. Diagrams show net names, not footprint orientation.

    Windows PC / rated powered data hub
       USB data A + 5 V + GND ── Micro-B USB-to-UART TX01
                                 PCB antenna ))) ESP-NOW ch 6
                                 PCB antenna ((( CSI
       USB data B + 5 V + GND ── Micro-B USB-to-UART RX01
                                 UART0 → WS1 / WE1 → Windows

No wired TX-to-RX connection. Use only one power source per DevKit. Leave 5V and 3V3 headers and native USB unused. Reserve UART0 GPIO43/44 (J3.2/3), boot straps and octal memory pins including 35–37. USB bridge supports up to 3 Mbps. Application UART is 921600 8N1, no flow control, one reader. Identify one labeled board at a time after approval. Separate boards on stable dry stands, antenna ends clear of metal, cables and people. Start with P01 in the [placement plan](EXPERIMENTAL_PROTOCOL.md).

## Optional RX01 nets, uncommissioned

    RX01 J1.10 GPIO17 U1TXD ─────→ RXD  Waveshare translated carrier
    RX01 J1.11 GPIO18 U1RXD ←───── TXD  SIM7600G-H 4G Module
    RX01 J1.22 GND ─────────────── GND ── independent supply negative
    independent protected +5 V ─── VIN    VIO left OPEN
    matched LTE antenna ────────── MAIN   SIM installed unpowered

    RX01 J1.4 GPIO4 ── 1 kΩ ── PS1240 ── GND

[Carrier UART levels](https://www.waveshare.com/wiki/SIM7600G-H_4G_Module) must be confirmed at 3.3 V before connection. Never apply 5 V to GPIO or directly connect a [bare 1.8 V module](https://files.waveshare.com/upload/e/e6/SIM7600G_SIM7600G-H_Hardware_Design_V1.00.pdf). No common positive rail. Prevent back-power through signals when either side is off. Verify supply sequencing, power-key behavior and baud independently. Do not power modem from DevKit. For passive piezo only, proposed 0–3.3 V 4 kHz square wave, 3.3 mA nominal resistive step limit. Verify drive and loading before enabling. No DC or magnetic buzzer drive. These exposed pins are candidates unused by current application code. UART1 and PWM drivers are absent.

Keep supplies, meters, boards, connectors and hands dry outside all wet areas. No mains work or routed leads through splash zones. Follow [bathroom electrical precautions](https://www.electricalsafetyfirst.org.uk/safety-advice/home-and-people/bathroom/) and local rules with qualified review. Stop for heat, cable damage, exposed conductors, moisture or unstable power.
