#!/usr/bin/env python3
"""Copy the TempleOS text sources this site cites into source/, with a manifest of SHA-256 sums.

    python3 _src/tools/vendor_source.py /path/to/TempleOS

TempleOS is public domain. Only text is copied (HolyC, headers and DolDoc documents), byte for byte, so every cited line
number is the line number in the original file. Run this only to refresh the copy; the build and the checks never need
the upstream checkout.
"""
import hashlib, json, shutil, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "source"
RULES = [("Doc", ("*.DD", "*.HC")), ("Demo", ("*.HC",)), ("Apps", ("*.HC", "*.HH")), ("Compiler", ("*.HC", "*.HH")),
         ("Kernel", ("*.HC", "*.HH")), ("Adam", ("*.HC", "*.HH", "*.DD"))]


def main():
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    up = Path(sys.argv[1]).resolve()
    files = []
    for d, pats in RULES:
        for pat in pats:
            files += [p for p in (up / d).rglob(pat) if p.is_file()]
    files += [up / "ReadMe.TXT"]
    shutil.rmtree(OUT / "tree", ignore_errors=True)
    man = {}
    for p in sorted(set(files)):
        rel = p.relative_to(up).as_posix()
        dst = OUT / "tree" / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        data = p.read_bytes()
        dst.write_bytes(data)
        man[rel] = hashlib.sha256(data).hexdigest()
    try:
        commit = subprocess.run(["git", "-C", str(up), "log", "-3", "--format=%h %s"], capture_output=True, text=True).stdout.strip().split("\n")
    except Exception:
        commit = []
    (OUT / "MANIFEST.json").write_text(json.dumps({"upstream": "TempleOS V5.03 nightly (a public checkout)", "upstream_recent_commits": commit, "files": man}, indent=1) + "\n")
    print(f"copied {len(man)} files, {sum(len(p.read_bytes()) for p in (OUT / 'tree').rglob('*') if p.is_file())} bytes")


main()
