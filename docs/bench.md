# WiShield ESP32-S3 build and bench guide

**Historical Phase 3C paths below.** The wrappers now write to phase9 instead of build. Use the [Phase 9 build guide](FIRMWARE_BUILD_GUIDE.md) and [hardware approval checklist](HARDWARE_FLASHING_GUIDE.md) for current artifacts. The older flashing example must not be used for Phase 9.

**Evidence boundary.** See the [Phase 3C build record](build-results.md) for compilation evidence. The portable wire encoder was also exercised against Python with desktop GCC. COM behavior was mocked. No device was flashed and no RF measurements were taken. Host processing runs offline without pip.

## Try the terminal monitor first

Run from the WiShield repository root in PowerShell.

```powershell
$python = ".\.venv\Scripts\python.exe"
& $python -B -m wishield.live --count 160 --carrier 2
& $python -B -m wishield.live --fast --count 80 --record .venv/mock-example.jsonl
```

The default transport is a paced synthetic walking signal. The second command uses no pacing. Mock RSSI, clock and channel are placeholders. Each terminal row shows source, receiver sequence, channel, RSSI, latest receiver drop counter and a rolling amplitude trace. The characters from space through @ represent increasing amplitude in steps of 12 arbitrary units with saturation. After 64 contiguous samples it adds a filtered trace and RMS. The terminal refresh target is at most 8 Hz plus the final frame. The reader runs synchronously, so slow output or storage may cause loss. The commands do not control any transmitter.

The CLI protects existing files. Use a fresh path on every run. Recording is off by default. For real data require authorized collection, aliases, encrypted local storage outside synced folders, retention limits and separately approved deletion. The recorder itself does **not** encrypt data. Do not record real data in the OneDrive workspace or .venv.

## Embedded design and supported subset

Target ESP-IDF [v5.5.7](https://github.com/espressif/esp-idf/releases/tag/v5.5.7). Consult the [S3 Wi-Fi CSI guide](https://docs.espressif.com/projects/esp-idf/en/release-v5.5/esp32s3/api-guides/wifi.html#wi-fi-channel-state-information), [Wi-Fi API](https://github.com/espressif/esp-idf/blob/v5.5.7/components/esp_wifi/include/esp_wifi.h), [native CSI types](https://github.com/espressif/esp-idf/blob/v5.5.7/components/esp_wifi/include/local/esp_wifi_types_native.h) and [ESP-NOW API](https://github.com/espressif/esp-idf/blob/v5.5.7/components/esp_wifi/include/esp_now.h). The tag has the newer send callback with an esp_now_send_info_t pointer.

- Shared ws_radio initializes a station without AP association, volatile Wi-Fi settings, disabled power saving, 20 MHz bandwidth and a fixed channel. The TX address is locally administered and derived from the link number. Select a unique number within the authorized bench. The alias filter is not authentication. ESP-NOW broadcast carries only a marker and counter, no personal data.
- TX registers the broadcast peer, requests 802.11g OFDM at 6 Mbit/s and schedules sends by monotonic time. One completion is outstanding at a time. It skips catch-up bursts, logs failures and suspends on completion timeout. Successful broadcast submission or completion does not prove reception.
- The S3 driver describes LLTF, HT-LTF and STBC-HT-LTF combinations with 20/40 MHz arrangements. Merge, channel filtering and scaling controls affect interpretation. WS1 accepts only the single non-HT, 20 MHz LLTF layout with no secondary channel. It requests LLTF only, no merge or driver smoothing and automatic scaling. Test this combination on-device before extending to HT or other layouts.
- RX uses esp_wifi_set_csi_config, esp_wifi_set_csi_rx_cb and esp_wifi_set_csi. The Wi-Fi callback filters the configured sender, sequences matching callbacks, validates mode/channel/length, timestamps using esp_timer_get_time and copies 128 bytes to a 32-entry queue without waiting. The consumer encodes and flushes UART records outside the callback. The dropped counter includes rejected matching frames and queue overflow. No gain-control library is linked and raw gain metadata remains unavailable.

## Isolated Windows build

Use the WiShield repository root in PowerShell. The Phase 3C home is `%LOCALAPPDATA%\WiShield` under the installing Windows user. No machine-wide environment variables or administrator installation are required. The local wrapper runs only build and size commands. It sets the S3 target and disables the external IDF component manager in its child environment.

For a fresh environment, use the [official v5.5.7 release asset](https://github.com/espressif/esp-idf/releases/download/v5.5.7/esp-idf-v5.5.7.zip) with submodules. Verify SHA-256 against the build record before extracting. Use a Windows ZIP extractor that preserves all entries, including link entries as Git-compatible link text when native symlinks are unavailable. Use Python 3.11. Run these setup commands only for an approved new installation.

```powershell
$homeDir = Join-Path $env:LOCALAPPDATA WiShield
$env:IDF_PATH = Join-Path $homeDir esp-idf-v5.5.7
$env:IDF_TOOLS_PATH = Join-Path $homeDir tools
$env:IDF_GITHUB_ASSETS = 'dl.espressif.com/github_assets'
python "$env:IDF_PATH\tools\idf_tools.py" --non-interactive install --targets esp32s3
python "$env:IDF_PATH\tools\idf_tools.py" install-python-env
```

For the installed environment use the following commands. The SDK interpreter and all generated configuration and build files stay separate from the host-test venv and the reference repository.

```powershell
python -B firmware/build_s3.py transmitter
python -B firmware/build_s3.py receiver
python -B firmware/build_s3.py transmitter --size
python -B firmware/build_s3.py receiver --size
python -B firmware/verify_s3.py
```

Both wrappers accept `--home` for an alternative installation root. Output directories are `build\transmitter` and `build\receiver` below that root. The active configuration is **s3config** in each output directory. Existing generated settings take precedence over changes to sdkconfig.defaults. Use the same -B and -D settings for menuconfig in an activated SDK shell. Do not reuse the initial transmitter sdkconfig from the canceled 115200-baud configuration.

## Hardware and flashing after separate approval

Use two ESP32-S3 boards with antennas and USB data cables. Prefer the USB-to-UART connector. Keep the initial bench dry, fixed and unoccupied. Confirm power, flash size, module type, driver and unique port mapping one board at a time. Do not use a production device. The receiver needs UART0 at 921600 8N1. A native USB console may require other settings.

**Do not flash without separate, board-specific overwrite approval.** Confirm identity, flash geometry, partition layout, power and serial port. Preserve any needed existing data first. The following are future commands for a configured IDF PowerShell session. They have not been executed.

1. Check `idf.py --version`. From the repository root, choose the intended role and set the directory below. Repeat separately for the receiver.

```powershell
$role = 'transmitter'
$out = Join-Path $env:LOCALAPPDATA "WiShield\build\$role"
$config = (Join-Path $out s3config).Replace('\','/')
```

2. In **WiShield bench link** set WS_CHANNEL (1 to 11, default 6), WS_RATE (1 to 150 requested packets/s, default 50) and WS_LINK (1 to 255, default 1) identically on both devices. Use locally permitted channels. RX rate is an expectation, never a measurement. Confirm effective receiver CONFIG_ESP_WIFI_CSI_ENABLED, 1000 Hz RTOS ticks, console baud, flash layout and board settings. Review build logs, size, sdkconfig and resolved license inventory. No upstream example build is needed for these original targets.
3. Only after review and approval, set `$port` to the verified COM name and close competing monitors. From the repository root run `idf.py -C "firmware/$role" -B "$out" -D "SDKCONFIG=$config" -D PROJECT_VER=phase3c -p "$port" flash` with the same SDK environment. This can rebuild before flashing. Do not erase flash or assume port numbering.
4. After authorization for acquisition, from the repository root run `& $python -B -m wishield.live --port COM_RX --carrier 2 --count 250` with the verified receiver port. Omitting count runs until Ctrl+C. Explicit COM mode labels transport as hardware, which does not certify sensor provenance. Opening a COM port may reset some boards. Never send mock traffic into hardware sessions.
5. Confirm boot, channel, transmitted intervals, actual record layout, rate, RSSI, timestamps, queue pressure, UART saturation, disconnect and recovery. Measure reception separately from TX counts. No fall or participant trials in this stage.

## Troubleshooting

| Symptom | Checks |
|---|---|
| Build fails | Confirm tag, target, component paths, Kconfig and callback type. Do not mix SDK versions or overwrite previous configurations. |
| No COM port or open_failed | Check data cable, USB connector, driver, exclusive access and mapped port. Retry uses the same name. If Windows changes it, stop and restart with the verified alias. |
| Idle or repeated reset | Check TX power, matching link/channel, CSI option, incoming PHY mode and packet length. An idle reconnect can toggle control lines on some bridges. Stop if this repeats. |
| Corrupt records | Confirm UART rate, one reader, clean power, log interleaving and sufficient throughput. CRC rejects bad lines. |
| Missing frames or frequent window drift | Lower requested rate, verify queue drops and actual serial timing. Keep raw evidence. Never interpret silence as inactivity. |
| Unchanging or unexpected amplitude | Check sender filter, antenna placement, valid carrier IDs and Q/I ordering. Gain and physical phase remain uncalibrated. |

## Reproduce the desktop C check

Use an existing GCC shell where the compiler runtime directory is on PATH. This compiles the portable encoder and an artificial fixture, never the ESP32 radio applications. Set the test path only to a locally built trusted executable. Without it the cross-language test skips.

```powershell
gcc -std=c11 -Wall -Wextra -Werror -Ifirmware/components/ws_wire/include firmware/components/ws_wire/wire.c tests/wire_fixture.c -o .venv/wire_fixture.exe
$env:WISHIELD_C_FIXTURE = ".venv\wire_fixture.exe"
& $python -B -m unittest discover -v
```

See [WS1 and session format](wire.md) for replay and fault semantics.
