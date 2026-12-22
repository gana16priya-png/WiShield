# Phase 9 S3 builds

The approved ESP-IDF 5.5.7 and its tools reside in %LOCALAPPDATA%\WiShield. From WiShield run the following non-flashing steps.

    $py = '.\.venv\Scripts\python.exe'
    & $py -B firmware/build_s3.py transmitter
    & $py -B firmware/build_s3.py receiver
    & $py -B firmware/verify_s3.py
    & $py -B firmware/build_s3.py receiver --size

Output paths are %LOCALAPPDATA%\WiShield\phase9\transmitter and receiver. The wrapper uses PROJECT_VER=phase9, an S3 target and separate s3config files. It preserves the Phase 3C directories. Verify generated flash settings, Wi-Fi CSI, rate 50, channel 6 and link 1. Both peers must agree. Default mode 3 is hybrid. Keep room provisioning disabled until independent verified vacancy data exists. No runtime dependency on an external ML component.

To configure another receiver mode in an activated approved SDK session, select 1, 2 or 3 under WiShield inference and rebuild. Existing s3config overrides defaults.

    $out = Join-Path $env:LOCALAPPDATA 'WiShield\phase9\receiver'
    $config = Join-Path $out 's3config'
    idf.py -C firmware/receiver -B "$out" -D "SDKCONFIG=$config" -D PROJECT_VER=phase9 menuconfig

Recheck the generated manifest against [Phase 9 evidence](phase9-manifest.json) and inspect any changes. The SDK label reports dirty from the original Windows installation. See [Phase 3C provenance](build-results.md). Never mix binaries from different build directories.
