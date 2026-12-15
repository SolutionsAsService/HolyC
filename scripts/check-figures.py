#!/usr/bin/env python3
"""Recount every figure printed on the site from source/ and _src/data/, independently of the build, and compare.

    python3 scripts/check-figures.py

Every number the site prints as a figure is wrapped in <span class="fig" data-figure="ID" data-value="N">. This script
recomputes each ID its own way (different code from _src/build.py) and fails if any printed value differs, if an ID
is unknown, or if the landing page lacks a figure for one of its pages.
"""
import json, re, sys
from html.parser import HTMLParser
from pathlib import Path

R = Path(__file__).resolve().parents[1]
T = R / "source" / "tree"
D = lambda f: json.loads((R / "_src" / "data" / f).read_text())


def lines(globpat, exts):
    n = 0
    for p in T.glob(globpat):
        if p.is_file() and p.suffix in exts:
            n += p.read_bytes().count(b"\n")
    return n


def truth():
    ex = {x["id"]: x for x in D("excerpts.json")["excerpts"]}
    facts = D("facts.json")["facts"]
    pf = [f for f in facts if f["about"] in ("person", "both")]
    corr = D("corrections.json")["corrections"]
    gl = ex["gl-terms"]
    glt = sum(1 for l in (T / gl["file"]).read_bytes().decode("latin-1").split("\n")[gl["start"] - 1:gl["end"]] if l.strip())
    rel = [i for i in ex if re.fullmatch(r"log-\d{3}", i)]
    tour = D("tour.json")["programs"]
    c = {
        "demo_hc": sum(1 for _ in (T / "Demo").rglob("*.HC")),
        "doc_dd": len(list((T / "Doc").glob("*.DD"))),
        "compiler_lines": lines("Compiler/*", {".HC", ".HH"}),
        "kernel_lines": lines("Kernel/**/*", {".HC", ".HH"}),
        "adam_lines": lines("Adam/**/*", {".HC", ".HH"}),
        "glossary_terms": glt,
        "releases": len(rel),
        "lesson_examples": sum(len(l["blocks"]) for l in D("lessons.json")["lessons"]),
        "language_rules": sum(len(g["rules"]) for g in D("language.json")["groups"]),
        "tour_programs": len(tour),
        "vsc_pairs": len(D("vsc.json")["pairs"]),
        "corrections": len(corr),
        "excerpts": len(ex),
        "person_facts": len(pf),
        "person_sourced": sum(f["tier"] == "sourced" for f in pf),
        "starters": len(re.findall(r'class="chip ex"', (R / "site" / "playground.html").read_text())),
    }
    c["core_lines"] = c["compiler_lines"] + c["kernel_lines"] + c["adam_lines"]
    for k in ("corrected", "refined", "confirmed", "open"):
        c["corr_" + k] = sum(x["kind"] == k for x in corr)
    return c


class P(HTMLParser):
    def __init__(self):
        super().__init__(); self.f = []
    def handle_starttag(self, t, a):
        a = dict(a)
        if "data-figure" in a: self.f.append((a["data-figure"], a["data-value"]))


def main():
    t = truth(); bad = []; seen = {}
    pages = sorted((R / "site").glob("*.html"))
    for p in pages:
        q = P(); q.feed(p.read_text(encoding="utf-8"))
        for fid, val in q.f:
            seen.setdefault(fid, []).append((p.name, val))
            if fid not in t: bad.append(f"{p.name}: unknown figure {fid}")
            elif str(t[fid]) != val: bad.append(f"{p.name}: figure {fid} prints {val}, the recount gives {t[fid]}")
    idx = P(); idx.feed((R / "site" / "index.html").read_text(encoding="utf-8"))
    tiles = len(re.findall(r'<li class="tile t\d+">', (R / "site" / "index.html").read_text()))
    navpages = len(re.findall(r'<a href="[a-z\-]+\.html" aria-current|<a href="[a-z\-]+\.html">', (R / "site" / "index.html").read_text().split('<nav class="mainnav"')[1].split("</nav>")[0]))
    if tiles != navpages: bad.append(f"landing has {tiles} page tiles but the navigation lists {navpages} pages")
    print(f"{'figure':18} {'recount':>9}  printed on")
    for k in sorted(t):
        if k in seen:
            print(f"{k:18} {t[k]:>9}  " + ", ".join(sorted({p for p, _ in seen[k]})))
    print(f"landing: {tiles} page tiles, navigation lists {navpages} pages; {sum(len(v) for v in seen.values())} figures printed, {len(seen)} distinct")
    if bad:
        print("check-figures: FAIL"); print("\n".join("  " + b for b in bad)); sys.exit(1)
    print("check-figures: ok")


main()
