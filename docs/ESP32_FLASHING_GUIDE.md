# Windows commissioning gate

Only after explicit Phase 10B approval for named boards and ports. Flashing overwrites contents. Confirm ownership, backup and recovery plan, N16R8 markings, UART bridge mapping, stable dry power and no other readers. Do not erase, unlock or change eFuses. Stop on unknown contents, security settings or flash size.

From WiShield use the existing isolated build wrapper for offline checks.

    $py = '.\.venv\Scripts\python.exe'
    & $py -B firmware/build_s3.py transmitter
    & $py -B firmware/build_s3.py receiver
    & $py -B firmware/verify_s3.py

Compare [manifest](phase9-manifest.json) hashes and offsets, including both bootloaders. Approved local SDK reports v5.5.7-dirty. Review SDK differences before release. For a future approved write, avoid a rebuild by using verified binaries directly, once per role, first TX and then RX. Verify esptool syntax in that environment before use.

    $role = 'transmitter'  # change to receiver for second board
    $port = Read-Host 'Approved COM port for this role'
    if ($port -notmatch '^COM[1-9][0-9]*$') { throw 'Invalid port' }
    $base = Join-Path $env:LOCALAPPDATA 'WiShield'
    $idfpy = Join-Path $base 'tools\python_env\idf5.5_py3.11_env\Scripts\python.exe'
    $out = Join-Path $base "phase9\$role"
    & $idfpy -m esptool --chip esp32s3 --port $port --baud 460800 write_flash 0x0 "$out\bootloader\bootloader.bin" 0x8000 "$out\partition_table\partition-table.bin" 0x10000 "$out\wishield_$role.bin"
    if ($LASTEXITCODE) { throw 'Stop and inspect write failure' }

Verify write confirmation, reset reason and boot logs before switching roles. If port unavailable check bridge driver, cable, ownership and labeling. If sync fails verify board reset procedure in [board guide](HARDWARE_CONNECTION_GUIDE.md) before retry. Never bypass image checks. Disconnect on repeated resets. Recovery uses only separately approved known-good images. Single factory partition provides no OTA rollback. Check RX with [collector](REAL_CSI_COLLECTION_GUIDE.md) and verify channel, clock, payload layout, queue loss and telemetry before interpreting predictions.
