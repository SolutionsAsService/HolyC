#!/usr/bin/env python3
"""Prove that what the site quotes is what the TempleOS source says.

    python3 scripts/check-source.py           run every check; exit 1 on the first class of drift
    python3 scripts/check-source.py --negative   also run the negative test: alter one excerpt in a scratch copy, in three
                                                 places, and require the checker to fail each time

Checks:
  1  source/tree matches source/MANIFEST.json (SHA-256 of every file, no extra, none missing)
  2  every pinned excerpt in _src/data/excerpts.json equals the lines it names in source/tree (ASCII, in range)
  3  every <figure class="srcx"> in site/*.html names a pinned excerpt with the same file and lines, and its printed
     lines equal the source lines (DolDoc commands removed for .DD files, as _src/doldoc.py defines)
  4  every Run button's code (data-code) is the pinned excerpt of the real file, which is the whole file
  5  every glossary row is the source line it names
  6  the 16 colour names, order and values equal the kernel's and the palette used by the site
  7  every cited excerpt id in the data exists; every fact marked Sourced cites at least one
  8  a saying the site marks "not found" appears nowhere in the source copy
Standard library only.
"""
import hashlib, json, re, shutil, sys, tempfile
from html.parser import HTMLParser
from pathlib import Path

REAL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REAL / "_src"))
import doldoc  # noqa: E402


class Fail(Exception):
    pass


def src_lines(root, rel):
    return (root / "source" / "tree" / rel).read_bytes().decode("latin-1").split("\n")


class Pg(HTMLParser):
    """Collects srcx figures, live runs and glossary rows from a generated page."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.figs, self.lives, self.rows = [], [], []
        self.cur = None; self.inln = False; self.row = None; self.tag = None

    def handle_starttag(self, t, a):
        a = dict(a)
        if t == "figure" and "data-excerpt" in a:
            self.cur = {"a": a, "lines": []}; self.figs.append(self.cur)
        if t == "figure" and "data-excerpt-code" in a:
            self.lives.append(a)
        if t == "span" and "ln" in (a.get("class") or "").split() and self.cur is not None:
            self.inln = True; self.cur["lines"].append("")
        if t == "div" and "term-row" in (a.get("class") or "").split():
            self.row = {"line": int(a["data-line"]), "dt": "", "dd": ""}; self.rows.append(self.row)
        if t in ("dt", "dd") and self.row is not None:
            self.tag = t

    def handle_endtag(self, t):
        if t == "span" and self.inln:
            self.inln = False
        if t == "figure":
            self.cur = None
        if t in ("dt", "dd"):
            self.tag = None

    def handle_data(self, d):
        if self.inln:
            self.cur["lines"][-1] += d
        elif self.tag and self.row is not None:
            self.row[self.tag] += d


def check_manifest(root, log):
    man = json.loads((root / "source" / "MANIFEST.json").read_text())["files"]
    tree = root / "source" / "tree"
    have = {p.relative_to(tree).as_posix() for p in tree.rglob("*") if p.is_file()}
    if have - set(man): raise Fail(f"files in source/tree not in the manifest: {sorted(have - set(man))[:3]}")
    if set(man) - have: raise Fail(f"files in the manifest missing from source/tree: {sorted(set(man) - have)[:3]}")
    for rel, sha in man.items():
        if hashlib.sha256((tree / rel).read_bytes()).hexdigest() != sha:
            raise Fail(f"source/tree/{rel} differs from its manifest SHA-256")
    log.append(f"1  manifest: {len(man)} files, every SHA-256 matches")


def check_excerpts(root, log):
    ex = json.loads((root / "_src" / "data" / "excerpts.json").read_text())["excerpts"]
    ids = set()
    for x in ex:
        if x["id"] in ids: raise Fail("duplicate excerpt id " + x["id"])
        ids.add(x["id"])
        ls = src_lines(root, x["file"])
        if not (1 <= x["start"] <= x["end"] <= len(ls)): raise Fail(f"{x['id']}: lines outside {x['file']}")
        want = "\n".join(ls[x["start"] - 1:x["end"]])
        if x.get("text") != want:
            raise Fail(f"excerpt {x['id']} ({x['file']} {x['start']}-{x['end']}) does not match the source")
    log.append(f"2  excerpts: {len(ex)} pinned excerpts equal their source lines")
    return {x["id"]: x for x in ex}


def check_pages(root, EX, log):
    site = root / "site"
    nfig = nlive = nrows = 0; used = set()
    for page in sorted(site.glob("*.html")):
        pg = Pg(); pg.feed(page.read_text(encoding="utf-8"))
        for f in pg.figs:
            a = f["a"]; x = EX.get(a["data-excerpt"])
            if x is None: raise Fail(f"{page.name}: figure names unknown excerpt {a['data-excerpt']}")
            if (a["data-file"], int(a["data-start"]), int(a["data-end"]), a["data-view"]) != (x["file"], x["start"], x["end"], x["view"]):
                raise Fail(f"{page.name}: figure {x['id']} states a file, lines or view different from the pinned excerpt")
            ls = src_lines(root, a["data-file"])
            want = doldoc.view("\n".join(ls[int(a["data-start"]) - 1:int(a["data-end"])]), a["data-view"])
            got = "\n".join(f["lines"])
            if got != want:
                raise Fail(f"{page.name}: the lines printed for {x['id']} differ from {x['file']} {x['start']}-{x['end']}")
            nfig += 1; used.add(x["id"])
        for a in pg.lives:
            x = EX[a["data-excerpt-code"]]; ls = src_lines(root, x["file"])
            whole = "\n".join(ls[:-1] if ls[-1] == "" else ls)
            if a["data-code"] != x["text"] or x["text"].rstrip("\n") != whole.rstrip("\n"):
                raise Fail(f"{page.name}: the code run for {x['id']} is not the whole real file {x['file']}")
            nlive += 1
        if pg.rows:
            gl = EX["gl-terms"]; ls = src_lines(root, gl["file"])
            for r in pg.rows:
                want = doldoc.plain(ls[r["line"] - 1]).strip()
                m = re.match(r"^(\S+)\s+(.*)$", want)
                if not (gl["start"] <= r["line"] <= gl["end"]) or r["dt"] != m.group(1) or r["dd"] != m.group(2).strip():
                    raise Fail(f"{page.name}: glossary row for line {r['line']} differs from {gl['file']}")
                nrows += 1
    if not nfig: raise Fail("no quoted excerpt found on any page")
    log.append(f"3  pages: {nfig} printed excerpts re-found verbatim at their stated lines ({len(used)} distinct)")
    log.append(f"4  run buttons: {nlive} programs run unchanged are the whole real files")
    log.append(f"5  glossary: {nrows} rows equal their lines of Doc/Glossary.DD")
    return used


def check_palette(root, log):
    kh = src_lines(root, "Kernel/KernelA.HH")[2913:2929]
    names = []
    for l in kh:
        m = re.match(r"#define\s+(\w+)\s+(\d+)$", l.strip().replace("\t", " "))
        names.append((int(m.group(2)), m.group(1))) if m and m.group(1) != "TRANSPARENT" else None
    # lines 2914..2929 are TRANSPARENT then the 16 names
    names = [n for n in names if n]
    if [i for i, _ in names] != list(range(16)): raise Fail("palette: kernel colour numbers are not 0..15")
    st = " ".join(src_lines(root, "Kernel/KDefine.HC")[114:117])
    lst = re.findall(r'[A-Z]+(?=\\0)', st.split('"ST_COLORS",')[1])
    if lst != [n for _, n in names]: raise Fail("palette: ST_COLORS order differs from the #define numbers")
    gp = "".join(src_lines(root, "Adam/Gr/GrPalette.HC")[63:68])
    vals = [int(v, 16) for v in re.findall(r"0x([0-9A-F]{12})", gp)[:16]]
    if len(vals) != 16: raise Fail("palette: cannot read 16 values from GrPalette.HC")
    pal = json.loads((root / "_src" / "data" / "palette.json").read_text())["colors"]
    css = (root / "_src" / "assets" / "styles.css").read_text()
    for (i, nm), v, p in zip(names, vals, pal):
        b, g, r = v & 0xFFFF, (v >> 16) & 0xFFFF, (v >> 32) & 0xFFFF
        hx = "#%02X%02X%02X" % (r >> 8, g >> 8, b >> 8)
        if (p["index"], p["name"], p["hex"].upper()) != (i, nm, hx):
            raise Fail(f"palette: site has {p} but the source says {i} {nm} {hx}")
        if f"--{nm}: {hx}" not in css and f"--{nm}: {hx.lower()}" not in css:
            raise Fail(f"palette: styles.css does not define --{nm}: {hx}")
    log.append("6  palette: 16 names, order and values equal Kernel/KernelA.HH, Kernel/KDefine.HC, Adam/Gr/GrPalette.HC, palette.json and styles.css")


def check_cites(root, EX, log):
    d = root / "_src" / "data"
    facts = json.loads((d / "facts.json").read_text())["facts"]
    n = 0
    for f in facts:
        if f["tier"] == "sourced" and not f.get("cite"): raise Fail(f"fact {f['id']} is Sourced without a citation")
        for i in f.get("cite", []):
            if i not in EX: raise Fail(f"fact {f['id']} cites unknown excerpt {i}"); 
            n += 1
    for fn, key, sub in (("language.json", "groups", "rules"), ("corrections.json", "corrections", None), ("tour.json", "programs", None), ("lessons.json", "lessons", None)):
        data = json.loads((d / fn).read_text())[key]
        items = [r for g in data for r in g[sub]] if sub else data
        for it in items:
            for i in it.get("cite", []) + it.get("show", []) + ([it["run"]] if it.get("run") else []):
                if i not in EX: raise Fail(f"{fn}: {it.get('id')} cites unknown excerpt {i}")
                n += 1
    log.append(f"7  citations: {n} citations resolve to pinned excerpts; every Sourced fact has one")


def check_unfound(root, log):
    q = json.loads((root / "_src" / "data" / "quotes.json").read_text())["unfound"]
    tree = root / "source" / "tree"
    for p in tree.rglob("*"):
        if p.is_file():
            t = p.read_bytes().decode("latin-1").lower()
            if all(w.lower() in t for w in q["terms"]) or "admires complexity" in t:
                raise Fail(f"saying marked not found is in {p.relative_to(tree)}: update the page")
    log.append(f"8  not found: the words {q['terms']} are together in no file of source/tree")


def run(root):
    log = []
    check_manifest(root, log)
    EX = check_excerpts(root, log)
    check_pages(root, EX, log)
    check_palette(root, log)
    check_cites(root, EX, log)
    check_unfound(root, log)
    return log


def negative():
    """Alter one excerpt in a scratch copy in three different places; each must fail."""
    tmp = Path(tempfile.mkdtemp(prefix="hc-neg-"))
    try:
        for d in ("_src", "site"):
            shutil.copytree(REAL / d, tmp / d, ignore=shutil.ignore_patterns("__pycache__"))
        (tmp / "source").mkdir()
        shutil.copy(REAL / "source" / "MANIFEST.json", tmp / "source" / "MANIFEST.json")
        shutil.copytree(REAL / "source" / "tree", tmp / "source" / "tree")
        run(tmp)  # the copy passes first
        cases = []
        # a) change one word in a printed line of a page
        pg = tmp / "site" / "holyc.html"; s = pg.read_text(encoding="utf-8")
        i = s.index('<span class="ln">', s.index('class="srcx')); j = s.index("</span>", i)
        orig = s
        line = s[i + 17:j]; k = next(n for n, c in enumerate(line) if c.isalpha())
        pg.write_text(s[:i + 17 + k] + ("Q" if line[k] != "Q" else "Z") + s[i + 17 + k + 1:], encoding="utf-8")
        cases.append(("a word changed in a line printed on a page", None))
        try: run(tmp); cases[-1] = (cases[-1][0], "NOT CAUGHT")
        except Fail as e: cases[-1] = (cases[-1][0], str(e))
        pg.write_text(orig, encoding="utf-8")
        # b) change the pinned text of one excerpt
        ej = tmp / "_src" / "data" / "excerpts.json"; o = ej.read_text()
        d = json.loads(o); d["excerpts"][0]["text"] += " altered"; ej.write_text(json.dumps(d))
        try: run(tmp); cases.append(("a pinned excerpt altered", "NOT CAUGHT"))
        except Fail as e: cases.append(("a pinned excerpt altered", str(e)))
        ej.write_text(o)
        # c) change one byte of a source file
        f = tmp / "source" / "tree" / "Doc" / "HolyC.DD"; b = f.read_bytes(); f.write_bytes(b.replace(b"HolyC", b"HolyD", 1))
        try: run(tmp); cases.append(("one byte of a source file changed", "NOT CAUGHT"))
        except Fail as e: cases.append(("one byte of a source file changed", str(e)))
        f.write_bytes(b)
        run(tmp)  # restored: passes again
        bad = [c for c in cases if c[1] == "NOT CAUGHT"]
        for name, msg in cases:
            print(f"  negative test: {name} -> {'FAILED AS REQUIRED' if msg != 'NOT CAUGHT' else 'NOT CAUGHT'}: {msg[:110]}")
        if bad: raise Fail("negative test: a change was not caught")
        print("  negative test: restored copy passes again")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    try:
        for l in run(REAL): print(l)
        if "--negative" in sys.argv: negative()
        print("check-source: ok")
    except Fail as e:
        print("check-source: FAIL: " + str(e)); sys.exit(1)
