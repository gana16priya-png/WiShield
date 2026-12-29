"""Check exact public pins without executing dependency code or printing secrets."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import re
import time
from urllib.request import urlopen


def check(pin):
    name, version = pin
    url = f"https://pypi.org/pypi/{name}/{version}/json"
    for attempt in range(3):
        try:
            with urlopen(url, timeout=12) as response:
                data = json.load(response)
            return [v["id"] for v in data["vulnerabilities"] if not v.get("withdrawn")]
        except (OSError, ValueError, KeyError):
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)


if __name__ == "__main__":
    pins = set()
    for path in ("backend/requirements.txt", "wishield/edge/requirements.txt"):
        lines = Path(path).read_text(encoding="utf8").splitlines()
        if not lines:
            raise ValueError(f"Empty pin list in {path}")
        for line in lines:
            match = re.fullmatch(r"([A-Za-z0-9_.-]+)==([0-9][A-Za-z0-9.+-]*)", line)
            if not match:
                raise ValueError(f"Invalid pin in {path}")
            pins.add(match.groups())
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = dict(zip(sorted(pins), pool.map(check, sorted(pins)), strict=True))
    print(f"Queried {len(results)} exact Python package versions")
    findings = {pin: ids for pin, ids in results.items() if ids}
    if findings:
        raise SystemExit(f"Active PyPI advisories: {findings}")
