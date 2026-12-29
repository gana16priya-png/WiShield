"""Read only the Git index. Report offending paths without disclosing values."""
from hashlib import sha256
import json
from pathlib import PurePosixPath
import posixpath
import re
import subprocess

from wishield.ml.data import fixtures


def require(condition, message):
    if not condition:
        raise SystemExit(message)


def index():
    names = subprocess.check_output(["git", "ls-files", "--stage", "-z"]).decode()
    items = []
    for record in names.split("\0"):
        if not record:
            continue
        meta, path = record.split("\t", 1)
        mode, oid, stage = meta.split()
        require(mode in {"100644", "100755"} and stage == "0", path)
        items.append((oid, path))
    contents = subprocess.check_output(
        ["git", "cat-file", "--batch"],
        input=b"".join(oid.encode()+b"\n" for oid, _ in items))
    result = {}
    offset = 0
    for oid, path in items:
        end = contents.index(b"\n", offset)
        digest, kind, length = contents[offset:end].decode().split()
        require(digest == oid and kind == "blob", path)
        result[path] = contents[end+1:end+1+int(length)]
        offset = end+int(length)+2
    return result


def main():
    files = index()
    excluded = {".venv", "node_modules", "runs", "dist", "build", "reference",
                "__pycache__", "managed_components", "captures", "recordings", "secrets"}
    secrets = re.compile(
        rb"(?i)(gh[pousr]_[a-z0-9]{30}|github_pat_[a-z0-9_]{25}|AKIA[A-Z0-9]{16}"
        rb"|BEGIN [A-Z ]*PRIVATE KEY|://[^/\s]+:[^/\s]+@|Bearer [a-z0-9_.-]{24}"
        rb"|sk-[a-z0-9]{30}|C:[\\/]+Users[\\/]+[a-z0-9_-]+[\\/])")
    for name, data in files.items():
        path = PurePosixPath(name.lower())
        require(not excluded.intersection(path.parts), name)
        require(not re.search(r"\.(zip|o|a|whl|bin|dll|exe|elf|map|db|sqlite3?(-.*)?|csv|key|pem|wasm|node|log|pcap|pfx|tflite)$", path.name), name)
        if path.name.startswith(".env"):
            require(name == ".env.example" and all(
                s.startswith(b"#") or s.endswith(b"=") for s in data.splitlines()), name)
        require(not secrets.search(data), f"Possible sensitive material in {name}")
        if path.suffix == ".jsonl":
            require(name == "datasets/synthetic-v1.jsonl", name)
    dataset = [json.loads(s) for s in files["datasets/synthetic-v1.jsonl"].splitlines()]
    require(dataset == list(fixtures(17)), "Synthetic fixtures changed")
    require(sha256(files["LICENSE"]).hexdigest() ==
            "cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30",
            "Check Apache license text")
    register = files["docs/DEPENDENCY_REGISTER.md"].decode()
    hashes = re.findall(r"^- (\S+) \x60([a-f0-9]{64})\x60", register, re.M)
    require(len(hashes) >= 17, "Incomplete release fingerprints")
    for name, expected in hashes:
        require(sha256(files[name]).hexdigest() == expected, name)
    for name, data in files.items():
        if not name.endswith(".md") or "NOTICES" in name or "DEPENDENCY_LICENSES" in name:
            continue
        for link in re.findall(r"\]\(([^)]+)\)", data.decode()):
            if link.startswith(("http:", "https:", "#", "mailto:")):
                continue
            target = posixpath.normpath(posixpath.join(posixpath.dirname(name), link.split("#")[0]))
            require(target in files or any(p.startswith(target+"/") for p in files),
                    f"Broken local link in {name}: {target}")
    print(f"Checked {len(files)} staged files, {len(dataset)} clips and {len(hashes)} hashes")


if __name__ == "__main__":
    main()
