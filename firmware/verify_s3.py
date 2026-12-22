"""Check paired S3 build configuration and inventory artifacts without opening a port."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess


def check_role(root: Path, role: str) -> dict:
    folder = root / role
    project = json.loads((folder / "project_description.json").read_text(encoding="utf8"))
    config = dict(line.split("=", 1) for line in (folder / "s3config").read_text().splitlines()
                  if line.startswith("CONFIG_"))
    required = {"IDF_TARGET": '"esp32s3"', "ESP_CONSOLE_UART_BAUDRATE": "921600",
                "ESP_CONSOLE_UART_TX_GPIO": "43", "ESP_CONSOLE_UART_RX_GPIO": "44",
                "ESP_CONSOLE_UART_NUM": "0", "ESP_CONSOLE_SECONDARY_NONE": "y",
                "FREERTOS_HZ": "1000", "PARTITION_TABLE_SINGLE_APP": "y"}
    if role == "receiver":
        required["ESP_WIFI_CSI_ENABLED"] = "y"
    for key, expected in required.items():
        if config.get("CONFIG_" + key) != expected:
            raise ValueError(f"{role}: verify {key} in generated configuration")
    if project["target"] != "esp32s3" or project["app_bin"] != f"wishield_{role}.bin":
        raise ValueError("unexpected target or image")
    flash = json.loads((folder / "flasher_args.json").read_text())
    files = {}
    for offset, name in flash["flash_files"].items():
        data = (folder / name).read_bytes()
        if not data:
            raise ValueError(f"empty {name}")
        files[name] = dict(offset=offset, bytes=len(data), sha256=hashlib.sha256(data).hexdigest())
    # Read the generated partition table rather than assuming the app capacity.
    table = (folder / "partition_table/partition-table.bin").read_bytes()
    for pos in range(0, len(table)-31, 32):
        magic, kind, subtype, offset, size = struct.unpack_from("<HBBII", table, pos)
        if (magic, kind, subtype) == (0x50AA, 0, 0):
            break
    else:
        raise ValueError("missing factory partition")
    app = files[project["app_bin"]]
    if offset != int(app["offset"], 0) or size < app["bytes"]:
        raise ValueError("application offset or size mismatch")
    sdk_python = root.parent / "tools/python_env/idf5.5_py3.11_env/Scripts/python.exe"
    map_file = folder / f"wishield_{role}.map"

    # Match idf.py size including the RTC slow section. The legacy archive
    # breakdown is used only to identify contributing archive names.
    sizes = json.loads(subprocess.check_output(
        [sdk_python, "-B", "-m", "esp_idf_size.ng", "--format", "json2", map_file]))
    archives = json.loads(subprocess.check_output(
        [sdk_python, "-B", "-m", "esp_idf_size", "--format", "json", "--archives", map_file]))
    return dict(role=role, sdk=project["git_revision"], version=project["project_version"],
                link={key: int(config["CONFIG_WS_" + key]) for key in ("CHANNEL", "RATE", "LINK")},
                static_sizes=sizes,
                contributing_archives=sorted(k for k, value in archives.items()
                                             if value.get("flash_total") or value.get("ram_st_total")),
                files=files, factory_bytes=size, free_bytes=size-app["bytes"])


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--home", type=Path, default=Path(os.environ["LOCALAPPDATA"]) / "WiShield")
    args = parser.parse_args()
    reports = [check_role(args.home / "phase9", role) for role in ("transmitter", "receiver")]
    if reports[0]["link"] != reports[1]["link"]:
        raise ValueError("inconsistent bench link settings")
    print(json.dumps(reports, indent=2))


if __name__ == "__main__":
    main()
