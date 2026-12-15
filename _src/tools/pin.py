#!/usr/bin/env python3
"""Fill the pinned text of every excerpt in _src/data/excerpts.json from source/tree, and print them for review.

    python3 _src/tools/pin.py            re-pin from source/ (use after editing a range)
    python3 _src/tools/pin.py --show ID  print one excerpt with its line numbers

An excerpt is {id, file, start, end, view}; start and end are 1-based, inclusive line numbers in the original file.
"""
import json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "_src"))
import doldoc  # noqa: E402

EX = ROOT / "_src" / "data" / "excerpts.json"


def lines_of(file):
    return (ROOT / "source" / "tree" / file).read_bytes().decode("latin-1").split("\n")


def main():
    data = json.loads(EX.read_text(encoding="utf-8"))
    for x in data["excerpts"]:
        ls = lines_of(x["file"])
        if not (1 <= x["start"] <= x["end"] <= len(ls)):
            raise SystemExit(f"{x['id']}: lines {x['start']}-{x['end']} are outside {x['file']} ({len(ls)} lines)")
        text = "\n".join(ls[x["start"] - 1:x["end"]])
        try:
            text.encode("ascii")
        except UnicodeEncodeError:
            raise SystemExit(f"{x['id']}: the excerpt has non-ASCII bytes; choose other lines")
        x["text"] = text
    if "--show" in sys.argv:
        want = sys.argv[sys.argv.index("--show") + 1]
        for x in data["excerpts"]:
            if x["id"] == want:
                for n, l in enumerate(doldoc.view(x["text"], x["view"]).split("\n"), x["start"]):
                    print(f"{n:5}| {l}")
        return
    EX.write_text(json.dumps(data, indent=1, ensure_ascii=True) + "\n", encoding="utf-8")
    print(f"pinned {len(data['excerpts'])} excerpts")


main()
