"""Local Windows ESP-IDF build. Only build and size actions are allowed."""

import argparse
from pathlib import Path
import os
import subprocess

ROOT = Path(__file__).resolve().parent


def run() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("role", choices=["receiver", "transmitter"])
    parser.add_argument("--home", type=Path, default=Path(os.environ["LOCALAPPDATA"]) / "WiShield")
    parser.add_argument("--size", action="store_true")
    args = parser.parse_args()
    base = args.home.resolve()
    sdk = base / "esp-idf-v5.5.7"
    tools = base / "tools"
    py = tools / "python_env/idf5.5_py3.11_env/Scripts/python.exe"
    build = base / "phase9" / args.role
    env = os.environ.copy()
    env.update(IDF_PATH=str(sdk), IDF_TOOLS_PATH=str(tools), IDF_TARGET="esp32s3",
               IDF_COMPONENT_MANAGER="0", PYTHONDONTWRITEBYTECODE="1", PYTHONUTF8="1",
               ESP_IDF_VERSION="5.5")
    env.pop("IDF_CCACHE_ENABLE", None)
    exported = subprocess.check_output(
        [py, sdk / "tools/idf_tools.py", "export", "--format", "key-value"],
        env=env, encoding="utf-8")
    for line in exported.splitlines():
        if "=" in line:
            key, value = line.split("=", 1)
            if key.isidentifier():
                env[key.upper()] = value.replace("%PATH%", env["PATH"])
    env["PATH"] = os.pathsep.join((str(py.parent), str(sdk / "tools"), env["PATH"]))
    cmd = [py, sdk / "tools/idf.py", "-B", build, "-D", "PROJECT_VER=phase9",
           "-D", "SDKCONFIG=" + (build / "s3config").as_posix(),
           "size" if args.size else "build"]
    subprocess.run(cmd, cwd=ROOT / args.role, env=env, check=True)


if __name__ == "__main__":
    run()
