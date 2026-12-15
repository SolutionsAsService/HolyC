#!/usr/bin/env python3
"""Generate the HolyC site (site/) from _src/data/*.json, the pinned excerpts of the TempleOS source and the recorded outputs.

    node scripts/run_examples.js    (first) run every example in strict mode, record _src/data/outputs.json
    python3 _src/build.py           write site/, after checking the palette, the deploy files and the data
    python3 _src/build.py --check   exit 1 if a generated file is stale, or a check fails

Standard library only. The build refuses to run if: the stylesheet uses a colour outside the 16, an example has no recorded
output, an excerpt is missing, a Sourced fact has no citation, or the Shadw/Vercel files are missing or disagree.
Nothing printed on a page is typed twice: quoted lines come from the pinned excerpts (verified against source/ by
scripts/check-source.py), outputs from the recorded runs, figures from the data and the source copy.
"""
import hashlib, html, json, re, shutil, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "_src"
SITE = ROOT / "site"
TREE = ROOT / "source" / "tree"
sys.path.insert(0, str(SRC))
import doldoc  # noqa: E402

e = lambda s: html.escape(str(s), quote=True)
L = lambda f: json.loads((SRC / "data" / f).read_text(encoding="utf-8"))
LESSONS, TIERS, FACTS, QUOTES, LANG, TOUR, VSC, CORR = (L("lessons.json")["lessons"], {t["id"]: t for t in L("tiers.json")["tiers"]}, L("facts.json")["facts"],
                                                        L("quotes.json"), L("language.json")["groups"], L("tour.json")["programs"], L("vsc.json"), L("corrections.json")["corrections"])
PAL, HERO, OUTS, SITEJ = L("palette.json"), L("hero.json"), L("outputs.json"), L("site.json")
EX = {x["id"]: x for x in L("excerpts.json")["excerpts"]}
SITE_URL = SITEJ["url"].rstrip("/")
REPO = SITEJ["repo"]
NAME = SITEJ["name"]

NAV = [("holyc.html", "HolyC"), ("lessons.html", "Lessons"), ("code.html", "Real code"), ("templeos.html", "System"), ("versions.html", "Versions"), ("vs-c.html", "vs C"),
       ("glossary.html", "Glossary"), ("terry.html", "Terry"), ("corrections.html", "Corrections"), ("playground.html", "Try it"), ("resources.html", "About")]


def key(code):
    return hashlib.sha1(code.encode("utf-8")).hexdigest()[:16]


def output(code):
    r = OUTS["examples"].get(key(code))
    if r is None:
        raise SystemExit(f"no recorded output for this example (run node scripts/run_examples.js first):\n{code}")
    return r["out"]


def need(ids):
    for i in ids:
        if i not in EX:
            raise SystemExit(f"unknown excerpt id: {i}")


# ------------------------------------------------------------------------------------------------ figures from the data
def read(rel):
    return (TREE / rel).read_bytes().decode("latin-1")


def nlines(paths):
    return sum(read(p.relative_to(TREE).as_posix()).count("\n") for p in paths)


def figures():
    F = {}
    F["demo_hc"] = len(list((TREE / "Demo").rglob("*.HC")))
    F["doc_dd"] = len(list((TREE / "Doc").glob("*.DD")))
    comp = [p for p in (TREE / "Compiler").glob("*") if p.suffix in (".HC", ".HH")]
    F["compiler_lines"] = nlines(comp)
    F["kernel_lines"] = nlines([p for p in (TREE / "Kernel").rglob("*") if p.suffix in (".HC", ".HH")])
    F["adam_lines"] = nlines([p for p in (TREE / "Adam").rglob("*") if p.suffix in (".HC", ".HH")])
    F["core_lines"] = F["compiler_lines"] + F["kernel_lines"] + F["adam_lines"]
    F["apps_lines"] = nlines([p for p in (TREE / "Apps").rglob("*") if p.suffix in (".HC", ".HH")])
    F["glossary_terms"] = len(glossary_terms())
    F["releases"] = len(releases())
    F["lesson_examples"] = sum(len(l["blocks"]) for l in LESSONS)
    F["language_rules"] = sum(len(g["rules"]) for g in LANG)
    F["tour_programs"] = len(TOUR)
    F["tour_run"] = sum(1 for p in TOUR if p["run"])
    F["vsc_pairs"] = len(VSC["pairs"])
    F["corrections"] = len(CORR)
    F["excerpts"] = len(EX)
    pf = [f for f in FACTS if f["about"] in ("person", "both")]
    F["person_facts"] = len(pf)
    F["person_sourced"] = sum(1 for f in pf if f["tier"] == "sourced")
    F["starters"] = 8
    return F


def glossary_terms():
    x = EX["gl-terms"]
    rows = []
    for n, line in enumerate(doldoc.plain(x["text"]).split("\n"), x["start"]):
        if not line.strip():
            continue
        m = re.match(r"^(\S+)\s+(.*)$", line)
        rows.append((n, m.group(1), m.group(2).strip()))
    return rows


def releases():
    out = []
    for i in sorted(EX):
        if re.fullmatch(r"log-\d{3}", i) and i not in ("log-ext", "log-kw", "log-top"):
            t = doldoc.plain(EX[i]["text"]).split("\n")
            d = re.match(r"^-+(\d\d)/(\d\d)/(\d\d) ", t[0])
            v = re.search(r"version (\d+\.\d+) Released", t[1])
            out.append({"id": i, "version": v.group(1), "date": f"20{d.group(3)}-{d.group(1)}-{d.group(2)}", "iv": "iv-" + i[4:]})
    return sorted(out, key=lambda r: r["date"])


# ------------------------------------------------------------------------------------------------ components
HEX = {c["name"]: c["hex"] for c in PAL["colors"]}
GLYPHS = {
    "H": ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#", ".....", "....."],
    "o": [".....", ".....", ".###.", "#...#", "#...#", "#...#", ".###.", ".....", "....."],
    "l": [".##..", "..#..", "..#..", "..#..", "..#..", "..#..", ".###.", ".....", "....."],
    "y": [".....", ".....", "#...#", "#...#", "#...#", ".####", "....#", "....#", ".###."],
    "C": [".###.", "#...#", "#....", "#....", "#....", "#...#", ".###.", ".....", "....."],
}
LOGO = [("H", "YELLOW"), ("o", "LTCYAN"), ("l", "LTGREEN"), ("y", "LTPURPLE"), ("C", "LTRED")]


def logo_svg(cls="logo"):
    rects = []
    for i, (ch, color) in enumerate(LOGO):
        for y, row in enumerate(GLYPHS[ch]):
            for x, c in enumerate(row):
                if c == "#":
                    rects.append(f'<rect x="{i * 6 + x}" y="{y}" width="1" height="1" fill="{HEX[color]}"/>')
    return f'<svg class="{cls}" viewBox="0 0 29 9" aria-hidden="true" focusable="false" shape-rendering="crispEdges">{"".join(rects)}</svg>'


def head(title, desc, page, og=False):
    nav = "".join(f'<a href="{h}"' + (' aria-current="page"' if h == page else "") + f">{t}</a>" for h, t in NAV)
    menu = "".join(f'<a href="{h}"' + (' aria-current="page"' if h == page else "") + f">{t}</a>" for h, t in [("index.html", "Home")] + NAV)
    clean = "" if page == "index.html" else page[:-5]
    img = f'<meta property="og:image" content="{SITE_URL}/social.png"><meta name="twitter:card" content="summary_large_image"><meta name="twitter:image" content="{SITE_URL}/social.png">'
    return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="color-scheme" content="dark light">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}"><meta property="og:type" content="website"><meta property="og:site_name" content="HolyC and TempleOS">{img}
<meta property="og:url" content="{SITE_URL}/{clean}"><link rel="canonical" href="{SITE_URL}/{clean}">
<link rel="icon" href="favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="styles.css">
</head>
<body class="{'home' if page == 'index.html' else ''}">
<a class="skip" href="#main">Skip to the content</a>
<header class="mast">
  <a class="brand" href="index.html"><span class="sq" aria-hidden="true"><i></i><i></i><i></i><i></i></span>HolyC</a>
  <nav class="mainnav" aria-label="Pages">{nav}</nav>
  <details class="menu"><summary>Menu</summary><nav aria-label="Pages (menu)">{menu}</nav></details>
</header>
<main id="main">
'''


def foot(*scripts):
    s = "".join(f'<script src="{x}"></script>' for x in scripts)
    return f'''</main>
<footer class="foot">
  <nav class="footnav" aria-label="Pages">{"".join(f'<a href="{h}">{t}</a>' for h, t in [("index.html", "Home")] + NAV)}</nav>
  <p><strong>Grounded in the TempleOS source.</strong> Quoted lines are copied from the public-domain TempleOS V5.03 source kept in this repository, with their file and line numbers, and a checker re-finds each one. A fact marked <em>Sourced</em> cites such lines; the rest are marked <em>Reported</em> or <em>Uncertain</em>. Examples run in a small interpreter written for this site, a subset of HolyC; nothing here has been run on TempleOS.</p>
  <p class="small">An independent fan and study site, not affiliated with Terry Davis's estate or any HolyC project. Code and text are MIT-licensed; the TempleOS source copy is public domain. Nothing on this site loads from another domain.</p>
</footer>
{s}
</body>
</html>
'''


def mark(tier):
    return f'<span class="mk mk-{tier}"><i aria-hidden="true"></i>{e(TIERS[tier]["name"])}</span>'


def cite_label(ids):
    """The visible list of file:lines for a group of excerpts."""
    return "; ".join(f'{EX[i]["file"]} {("line " + str(EX[i]["start"])) if EX[i]["start"] == EX[i]["end"] else ("lines " + str(EX[i]["start"]) + "-" + str(EX[i]["end"]))}' for i in ids)


def srcx(i, cls=""):
    """A quoted excerpt: the file, the lines, and the text exactly as the checker re-finds it."""
    x = EX[i]
    shown = doldoc.view(x["text"], x["view"]).split("\n")
    rng = f'line {x["start"]}' if x["start"] == x["end"] else f'lines {x["start"]}-{x["end"]}'
    note = "DolDoc codes removed for reading" if x["view"] == "plain" else "as stored"
    body = "".join(f'<span class="ln">{e(l)}</span>' for l in shown)
    return (f'<figure class="srcx {cls}" id="x-{i}" data-excerpt="{i}" data-file="{e(x["file"])}" data-start="{x["start"]}" data-end="{x["end"]}" data-view="{x["view"]}">'
            f'<figcaption><span class="path">{e(x["file"])}</span><span class="lines">{rng}</span><span class="vw">{note}</span></figcaption>'
            f'<pre class="srctext" style="--n:{x["start"] - 1}" tabindex="0" aria-label="{e(x["file"])} {rng}"><code>{body}</code></pre></figure>')


def cites(ids, label="Source lines", open_=False):
    if not ids:
        return ""
    need(ids)
    return (f'<details class="cite"{" open" if open_ else ""}><summary><span>{label}:</span> <b>{e(cite_label(ids))}</b></summary>' + "".join(srcx(i) for i in ids) + "</details>")


def term(code, note=None, live=True, label="Interpreter output"):
    shown = "".join(f'<span class="ln">{e(l)}</span>' for l in code.split("\n"))
    out = output(code)
    body = e(out.rstrip("\n")) if out else '<span class="muted">(no output)</span>'
    nt = f'<p class="bnote">{e(note)}</p>' if note else ""
    attrs = f' data-live data-code="{e(code)}"' if live else ""
    return (f'<figure class="term"{attrs}><pre class="cmd"><code>{shown}</code></pre>'
            f'<pre class="out" aria-label="Output"><code>{body}</code></pre><p class="src">{label}</p>{nt}</figure>')


def runbar(i, note=""):
    """Run a real file unchanged: the code is the pinned excerpt (the whole file), the recorded output sits under it."""
    x = EX[i]
    out = output(x["text"])
    return (f'<figure class="term runbar" data-live data-excerpt-code="{i}" data-code="{e(x["text"])}">'
            f'<pre class="out" aria-label="Output"><code>{e(out.rstrip(chr(10)))}</code></pre>'
            f'<p class="src">Output of the real file, run unchanged by this site\'s interpreter (strict mode). {e(note)}</p></figure>')


def palette_strip():
    sw = "".join(f'<li><span class="sw" style="background:{c["hex"]}" aria-hidden="true"></span><span class="pn"><b>{c["index"]}</b> {e(c["name"])}</span></li>' for c in PAL["colors"])
    return f'<ol class="palette" aria-label="The 16 colours">{sw}</ol>'


def legline():
    return ('<p class="legline"><span class="lg">The marks:</span>' + "".join(mark(t) for t in TIERS) +
            '<span class="lgn">Sourced means a cited file says so and the checker re-finds the lines. <a href="resources.html#marks">What each mark means</a>.</span></p>')


def fig(fid, value, text=None):
    """A computed figure, printed with the id the figure check looks for."""
    shown = f"{value:,}" if isinstance(value, int) else value
    return f'<span class="fig" data-figure="{fid}" data-value="{value}">{text or shown}</span>'


def stepnav(prev, nxt):
    a = f'<a class="prev" href="{prev[0]}"><span>Previous</span>{e(prev[1])}</a>' if prev else "<span></span>"
    b = f'<a class="next" href="{nxt[0]}"><span>Next</span>{e(nxt[1])}</a>' if nxt else "<span></span>"
    return f'<nav class="stepnav" aria-label="Previous and next">{a}{b}</nav>'


def page_head(bar, kicker, h1, lede, extra=""):
    return f'<section class="page-head" data-bar="{e(bar)}"><p class="kicker">{e(kicker)}</p><h1>{e(h1)}</h1><p class="lede">{lede}</p>{extra}</section>'


def fact_li(f):
    cs = cites(f.get("cite", []), "Source") if f["tier"] == "sourced" else ""
    note = f'<p class="fnote">{e(f["note"])}</p>' if f.get("note") else ""
    return f'<li class="fact" id="f-{f["id"]}">{mark(f["tier"])}<p>{e(f["text"])}</p>{note}{cs}</li>'


def facts_ul(ids):
    by = {f["id"]: f for f in FACTS}
    return '<ul class="facts">' + "".join(fact_li(by[i]) for i in ids) + "</ul>"


# ------------------------------------------------------------------------------------------------ pages
def poster_tiles(F):
    rel = releases()
    demo_files = sorted(p.relative_to(TREE).as_posix() for p in (TREE / "Demo").rglob("*.HC"))
    toured = {p["file"] for p in TOUR}
    ran = {p["file"] for p in TOUR if p["run"]}
    # glyphs: each drawn from the same data as the tile's figure
    def svg(w, h, inner, label):
        return f'<svg class="gl" viewBox="0 0 {w} {h}" role="img" aria-label="{e(label)}" shape-rendering="crispEdges" preserveAspectRatio="xMinYMid meet">{inner}</svg>'
    R = lambda x, y, w, h, c: f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{HEX[c]}"/>'
    # holyc: one cell per rule, coloured by group
    gcols = ["YELLOW", "LTCYAN", "LTGREEN", "LTPURPLE", "LTRED"]
    cells, k = "", 0
    for gi, g in enumerate(LANG):
        for _ in g["rules"]:
            cells += R((k % 10) * 5, (k // 10) * 5, 4, 4, gcols[gi % 5]); k += 1
    g_holyc = svg(50, 15, cells, f"{k} rules, one square each")
    # lessons: a rising bar per lesson, height = its example count
    cells = ""
    for i, l in enumerate(LESSONS):
        n = len(l["blocks"]); cells += R(i * 6, 15 - n * 4, 5, n * 4, "LTGREEN")
    g_less = svg(48, 15, cells, f"{len(LESSONS)} lessons, bar height is the number of examples")
    # code: one cell per file in Demo, toured ones lit, run ones bright
    cells = ""
    for i, f in enumerate(demo_files):
        c = "WHITE" if ("Demo/" + f.split("Demo/", 1)[-1] if False else f) in ran else ("YELLOW" if f in toured else "DKGRAY")
        cells += R((i % 29) * 3, (i // 29) * 3, 2, 2, c)
    g_code = svg(87, 21, cells, f"{len(demo_files)} files in Demo, the toured ones lit")
    # system: line counts as bars
    mx = max(F["kernel_lines"], F["compiler_lines"], F["adam_lines"], F["apps_lines"])
    cells = ""
    for i, (n, c) in enumerate([(F["kernel_lines"], "LTCYAN"), (F["compiler_lines"], "LTGREEN"), (F["adam_lines"], "YELLOW"), (F["apps_lines"], "LTRED")]):
        h = max(2, round(15 * n / mx)); cells += R(i * 8, 15 - h, 7, h, c)
    g_sys = svg(31, 15, cells, "lines of HolyC in Kernel, Compiler, Adam and Apps")
    # versions: ticks at release dates
    from datetime import date
    d0, d1 = date.fromisoformat(rel[0]["date"]), date.fromisoformat(rel[-1]["date"]); span = max(1, (d1 - d0).days)
    cells = R(0, 12, 60, 1, "LTGRAY") + "".join(R(round((date.fromisoformat(r["date"]) - d0).days / span * 58), 3, 2, 9, "LTCYAN") for r in rel)
    g_ver = svg(60, 15, cells, f"{len(rel)} releases on a time line")
    # vs C: a pair of cells per pair, differing pairs red
    cells = ""
    for i, p in enumerate(VSC["pairs"]):
        cells += R(i * 5, 0, 4, 6, "LTGREEN" if p["same"] else "LTRED") + R(i * 5, 8, 4, 6, "LTGREEN" if p["same"] else "LTRED")
    g_vsc = svg(len(VSC["pairs"]) * 5, 15, cells, "HolyC and C outputs, green where equal, red where they differ")
    # glossary: cell per term
    n = F["glossary_terms"]; cells = "".join(R((i % 26) * 3, (i // 26) * 3, 2, 2, "LTCYAN") for i in range(n))
    g_gl = svg(78, 18, cells, f"{n} terms")
    # terry: sourced vs other facts
    pf = [f for f in FACTS if f["about"] in ("person", "both")]
    cells = "".join(R(i * 6, 3, 5, 9, {"sourced": "LTGREEN", "reported": "YELLOW", "uncertain": "LTRED"}[f["tier"]]) for i, f in enumerate(pf))
    g_ter = svg(len(pf) * 6, 15, cells, "facts about the person, by mark")
    # corrections: a cell per correction, by kind
    kc = {"corrected": "LTRED", "refined": "YELLOW", "confirmed": "LTGREEN", "open": "LTGRAY"}
    cells = "".join(R((i % 14) * 4, (i // 14) * 6, 3, 5, kc[c["kind"]]) for i, c in enumerate(CORR))
    g_cor = svg(56, 12, cells, "corrections by kind")
    # playground: prompt and cursor
    g_pl = svg(30, 15, R(0, 3, 2, 2, "LTCYAN") + R(4, 3, 14, 2, "WHITE") + R(0, 8, 2, 2, "LTCYAN") + R(4, 8, 8, 2, "WHITE") + R(14, 7, 4, 5, "WHITE"), "a prompt and a cursor")
    # about: a tick per check
    g_ab = svg(60, 15, "".join(R(i * 6, 6, 5, 3, "LTGREEN") + R(i * 6 + 2, 9, 3, 3, "LTGREEN") for i in range(6)), "six checkers")
    T = [
        ("holyc.html", "The language", g_holyc, fig("language_rules", F["language_rules"]), "rules, each cited"),
        ("lessons.html", "Lessons", g_less, fig("lesson_examples", F["lesson_examples"]), "examples, all run"),
        ("code.html", "Read real code", g_code, fig("tour_programs", F["tour_programs"]), f'programs, {F["tour_run"]} run here'),
        ("templeos.html", "The system", g_sys, fig("core_lines", F["core_lines"]), "lines: kernel, compiler, Adam"),
        ("versions.html", "Versions", g_ver, fig("releases", F["releases"]), "releases, 4.07 to 5.03"),
        ("vs-c.html", "HolyC versus C", g_vsc, fig("vsc_pairs", F["vsc_pairs"]), "pairs, run against gcc"),
        ("glossary.html", "Glossary", g_gl, fig("glossary_terms", F["glossary_terms"]), "terms, from the source"),
        ("terry.html", "Terry A. Davis", g_ter, fig("person_sourced", F["person_sourced"]) + f' of {fig("person_facts", F["person_facts"])}', "facts have a source"),
        ("corrections.html", "Fixes since 1.0", g_cor, fig("corrections", F["corrections"]), "changes since 1.0"),
        ("playground.html", "Try it", g_pl, fig("starters", F["starters"]), "starters to run and edit"),
        ("resources.html", "About and checks", g_ab, fig("excerpts", F["excerpts"]), "quoted passages, re-found"),
    ]
    return T


def index():
    F = figures()
    T = poster_tiles(F)
    tiles = "".join(f'<li class="tile t{i}"><a class="tl" href="{h}">{e(t)}</a>{g}<p class="tf"><b>{f}</b> <span>{e(lab)}</span></p></li>' for i, (h, t, g, f, lab) in enumerate(T))
    return head("HolyC and TempleOS: the language and the operating system of Terry A. Davis, from the source", "A guide to HolyC, TempleOS and Terry A. Davis, grounded in the real TempleOS source: every quoted line has its file and line numbers, and a checker re-finds it.", "index.html", True) + f'''
<section class="hero hero-poster" aria-labelledby="h1">
  <h1 id="h1" class="sr">HolyC and TempleOS, grounded in the source</h1>
  <div class="screen poster">
    <div class="scrbar" aria-hidden="true"><span>HolyC</span><span>640x480, 16 colours</span></div>
    <ul class="tiles">
      <li class="tile tlogo"><div class="logowrap">{logo_svg()}</div>
        <p class="tagline">The language of TempleOS, read from its own source.</p>
        <p class="lead"><b>{fig("demo_hc", F["demo_hc"])}</b> HolyC demos, <b>{fig("doc_dd", F["doc_dd"])}</b> documents and <b>{fig("compiler_lines", F["compiler_lines"])}</b> compiler lines are in the copy this site quotes.</p></li>
      {tiles}
    </ul>
  </div>
  <p class="whofor">Every quoted line shows its file and line numbers, and a checker re-finds it word for word. <a href="resources.html">How it is checked</a>.</p>
  <div class="palwrap"><p class="palcap"><strong>The whole display is these 16 colours.</strong> So is every colour on this site, and the names and values are read from the kernel source.</p>{palette_strip()}</div>
</section>

<section aria-labelledby="h-first" class="band">
  <h2 id="h-first" class="sech">The first line</h2>
  <p class="lede2">HolyC has no main function. A string on its own is a statement that prints. This is the whole program:</p>
  {term(HERO["code"])}
  <p class="small">The output is from this site's interpreter, a subset of HolyC, not from TempleOS. The documentation's own words for it are on the <a href="holyc.html#print">language page</a>.</p>
</section>

<section aria-labelledby="h-sure">
  <h2 id="h-sure" class="sech">How sure is this site?</h2>
  <p class="lede2">Release 1.0 was written from memory and marked each fact for how sure it was. Release 2.0 checked what the TempleOS files can settle, and marked the result.</p>
  <ul class="legend">{"".join(f'<li>{mark(t)}<span>{e(TIERS[t]["blurb"])}</span></li>' for t in TIERS)}</ul>
  <p><a class="more" href="corrections.html">What changed since 1.0: {fig("corrections", F["corrections"])} corrections</a></p>
</section>
''' + foot("live.js")


def code_block_list(lines):
    return "".join(lines)


def holyc_page():
    F = figures()
    secs = []
    for g in LANG:
        rules = []
        for r in g["rules"]:
            need(r.get("cite", []))
            code = term(r["code"], r.get("note"), label="Run here, strict mode") if r.get("code") else ""
            shown = f'<p class="small">{e(r["shown"])}</p>' if r.get("shown") else ""
            nt = f'<p class="fnote">{e(r["note"])}</p>' if r.get("note") and not r.get("code") else ""
            rules.append(f'<article class="rule" id="{r["id"]}"><h3>{e(r["title"])}</h3>{mark("sourced") if r.get("cite") else ""}<p>{e(r["claim"])}</p>{code}{shown}{nt}{cites(r.get("cite", []))}</article>')
        secs.append(f'<section class="lesson" id="g-{g["id"]}" aria-labelledby="h-{g["id"]}"><h2 id="h-{g["id"]}" class="sech">{e(g["title"])}</h2>{"".join(rules)}</section>')
    toc = "".join(f'<li><a href="#g-{g["id"]}">{e(g["title"])}</a></li>' for g in LANG)
    return head("HolyC, the language, from its own documentation", f"{F['language_rules']} rules of HolyC, each quoted from the TempleOS documentation with its file and line numbers, and run where this site's interpreter can run them.", "holyc.html") + page_head(
        "HolyC", "The language", "HolyC, from its own documentation",
        "What the TempleOS reference says about the language, rule by rule, with the lines quoted and checked. Where this site's interpreter can run the example, it is run.",
        f'<p class="small">Every rule below cites <code>Doc/HolyC.DD</code> or another file of the source copy, by lines. Open "Source lines" to see them. <a href="lessons.html">Start with the lessons</a> if you are new to the language.</p><details class="toc"><summary>On this page ({len(LANG)} groups)</summary><ul>{toc}</ul></details>') + "".join(secs) + stepnav(("lessons.html", "Lessons"), ("code.html", "Read real code")) + foot("live.js")


def lessons_page():
    secs = []
    for l in LESSONS:
        body = "".join(f"<p>{e(t)}</p>" for t in l["body"])
        blocks = "".join(term(b["code"], b.get("note")) for b in l["blocks"])
        secs.append(f'<section class="lesson" id="{l["id"]}" aria-labelledby="h-{l["id"]}"><h2 id="h-{l["id"]}" class="sech">{e(l["title"])}</h2><div class="prose">{body}</div>{blocks}{cites(l.get("cite", []), "The documentation says")}</section>')
    toc = "".join(f'<li><a href="#{l["id"]}">{e(l["title"])}</a></li>' for l in LESSONS)
    n = sum(len(l["blocks"]) for l in LESSONS)
    return head("HolyC lessons: 19 examples, every one run", f"HolyC explained from scratch in {len(LESSONS)} short lessons with {n} examples run in strict mode, each tied to the TempleOS documentation.", "lessons.html") + page_head(
        "Lessons", "Learn it", "HolyC from scratch", "The language of TempleOS in short lessons: C-like, with a built-in compiler, no main function, and a shell that is the language itself.",
        f'<p class="small">{fig("lesson_examples", n)} examples, every one run, in this site\'s interpreter in <em>strict</em> mode, which refuses what real HolyC does not allow (a prefix cast, <code>continue</code>, <code>?:</code>). Edit and run any of them with the Run button, or in the <a href="playground.html">playground</a>.</p><details class="toc"><summary>On this page ({len(LESSONS)} lessons)</summary><ul>{toc}</ul></details>') + "".join(secs) + stepnav(("holyc.html", "The language"), ("code.html", "Read real code")) + foot("live.js")


def code_page():
    F = figures()
    chips = "".join(f'<li><a class="chip" href="#p-{p["id"]}">{e(p["title"])}{" (run)" if p["run"] else ""}</a></li>' for p in TOUR)
    secs = []
    for p in TOUR:
        need(p["show"] + p.get("cite", []))
        exs = "".join(srcx(i, "open") for i in p["show"])
        runb = ""
        if p["run"]:
            runb = runbar(p["run"], "The program is the whole file, byte for byte; the Run button runs it again in your browser.")
            status = '<span class="mk mk-sourced"><i aria-hidden="true"></i>Runs here, unchanged</span>'
        else:
            status = '<span class="mk mk-reported"><i aria-hidden="true"></i>Shown, not run</span>'
            runb = f'<p class="small"><b>Why not run:</b> {e(p["why"])}</p>'
        what = "".join(f"<p>{e(t)}</p>" for t in p["what"])
        secs.append(f'<section class="prog" id="p-{p["id"]}" aria-labelledby="h-{p["id"]}"><p class="kicker">{e(p["area"])}</p><h2 id="h-{p["id"]}" class="sech">{e(p["title"])}</h2>'
                    f'<p class="pmeta"><code>{e(p["file"])}</code> {status}</p>{exs}<div class="prose">{what}</div>{runb}{cites(p.get("cite", []), "Related documentation")}</section>')
    return head("Read real TempleOS code: 17 programs from Demo and Apps", f"A tour of {F['tour_programs']} real programs from the TempleOS Demo and Apps folders, each with its lines quoted and explained; {F['tour_run']} run here unchanged.", "code.html") + page_head(
        "Real code", "Read the source", "Read real TempleOS code",
        f"{F['tour_programs']} programs from Demo/ and Apps/, quoted with their file and line numbers and explained in plain words. Three are run, unchanged, with real output; the rest are shown, and each says why it is not run.",
        f'<p class="small">The programs are copied from the public-domain TempleOS V5.03 source into this repository. The output shown for a run program is this site\'s interpreter\'s, not TempleOS\'s. Of the {fig("demo_hc", F["demo_hc"])} HolyC files in <code>Demo/</code>, these are a hand-picked few.</p><ul class="chips">{chips}</ul>') + "".join(secs) + stepnav(("holyc.html", "The language"), ("templeos.html", "The system")) + foot("live.js")


def templeos_page():
    F = figures()
    by = {f["id"]: f for f in FACTS}
    charter = ["ch-temple", "ch-640", "ch-sound", "ch-c64", "ch-limit", "ch-ring0", "ch-access", "ch-onemap", "ch-nonet", "ch-nopass", "ch-free", "ch-docs", "ch-font", "ch-nomedia"]
    need(charter + ["wl-intro", "wl-kayak", "dm-intro", "dm-redsea", "k-colors", "k-palette", "rm-src", "cr-wrote", "ch-risc", "mo-2003", "mo-2016"])
    arch = "".join(f'<li><span class="bar" style="width:{max(2, round(100 * n / F["core_lines"]))}%"></span><span class="bl">{e(name)}</span><b>{fig(fid, n)}</b></li>' for name, fid, n in
                   [("Kernel/", "kernel_lines", F["kernel_lines"]), ("Compiler/", "compiler_lines", F["compiler_lines"]), ("Adam/", "adam_lines", F["adam_lines"])])
    return head("TempleOS, the operating system, from its own documents", "What TempleOS was, from its own charter and documents: ring 0 only, one address map, 640 by 480 in 16 colours, a compiler in the box, one author. Every point cites the source.", "templeos.html") + page_head(
        "TempleOS", "The operating system", "TempleOS", "A complete operating system, written largely by one man, built around one language and one fixed display mode. This page is the system as its own documents describe it.") + f'''
<section aria-labelledby="h-what"><h2 id="h-what" class="sech">What it is, in its own words</h2>
<p class="lede2">The welcome document opens with one sentence. Everything below is that sentence unpacked.</p>
{srcx("wl-intro", "open")}
{legline()}{facts_ul(["os-what", "os-64", "os-pd", "os-author"])}</section>

<section class="band" aria-labelledby="h-machine"><h2 id="h-machine" class="sech">The machine</h2>
<p class="lede2">The system makes a few choices and holds to them. They are in the charter as rules.</p>
{facts_ul(["os-ring0", "os-onemap", "os-nonet", "os-display", "os-font", "os-sound", "os-nomedia"])}</section>

<section aria-labelledby="h-screen"><h2 id="h-screen" class="sech">The screen</h2>
<p class="lede2">The display is 640 by 480 pixels with 16 colours, and that is all. {e(PAL["note"])}</p>
{palette_strip()}
<p class="small">Mark: {mark("sourced")} The site's checker reads the kernel's definition of the 16 names and the palette table, converts the table to hex, and compares every name, number and value with the palette used on this site's pages.</p>
{cites(["k-colors", "k-stcolors", "k-palette", "k-bgr48"], "Source", True)}</section>

<section class="band" aria-labelledby="h-soft"><h2 id="h-soft" class="sech">The software</h2>
{facts_ul(["os-shell", "os-jit", "os-doldoc", "os-redsea", "os-tasks", "os-multicore", "os-oracle"])}</section>

<section aria-labelledby="h-size"><h2 id="h-size" class="sech">How big it is</h2>
<p class="lede2">The charter limits the core to 100,000 lines for all time. Counting the lines of HolyC in the copy kept here:</p>
<ul class="bars">{arch}</ul>
<p>Kernel, compiler and Adam together: <b>{fig("core_lines", F["core_lines"])}</b> lines of HolyC and headers, counting every line (blank lines and comments too). That is the count of this copy, made by <code>scripts/check-figures.py</code>; the charter's own rule says comments count, and it does not say how the author counted, so the two figures are not directly comparable.</p>
{facts_ul(["os-limit"])}</section>

<section class="band" aria-labelledby="h-charter"><h2 id="h-charter" class="sech">The charter, as written</h2>
<p class="lede2">These are lines of <code>Doc/Charter.DD</code>, quoted whole. They state the system's purpose in the author's own words, including his religious reasons. The site reports them as what he wrote.</p>
{"".join(srcx(i, "open") for i in charter)}
<p class="small">The file <code>Doc/Demands.DD</code> lists requests the author addressed to makers of PCs and virtual machines. Its opening paragraph and one request are quoted below; the rest uses language this site does not repeat, and is in the source copy for anyone to read.</p>
{srcx("dm-intro", "open")}{srcx("dm-redsea", "open")}</section>

<section aria-labelledby="h-hist"><h2 id="h-hist" class="sech">Design history, in his words</h2>
<p class="lede2">The memory overview records how one choice changed.</p>
{srcx("mo-2003", "open")}{srcx("mo-2016", "open")}
<p class="small">So in version 5.03 memory is still one shared map, but it is no longer identity-mapped in every part. See <a href="versions.html">Versions</a> for the releases.</p></section>

<section class="band" aria-labelledby="h-run"><h2 id="h-run" class="sech">Running it today</h2>
<div class="prose"><p>The read-me says to burn the ISO and boot it, or to point a virtual machine at it, and that TempleOS files are compressed and can only be compiled by the TempleOS compiler. The credits file says that, off a few old PCs, you run it in a virtual machine.</p></div>
{srcx("rm-src", "open")}
<p class="small">TempleOS has no network stack and runs everything at the highest privilege, so a sandboxed virtual machine is the sensible place to look at it. Community projects continue the language; the <a href="resources.html">About page</a> lists a few.</p></section>
''' + stepnav(("code.html", "Read real code"), ("versions.html", "Versions")) + foot()


def versions_page():
    from datetime import date
    rel = releases()
    d0, d1 = date.fromisoformat(rel[0]["date"]), date.fromisoformat(rel[-1]["date"]); span = (d1 - d0).days
    W = 1000
    ticks, labels = "", ""
    for i, r in enumerate(rel):
        x = 30 + round((date.fromisoformat(r["date"]) - d0).days / span * (W - 60))
        up = i % 2 == 0
        ticks += f'<line x1="{x}" x2="{x}" y1="{60}" y2="{40 if up else 80}" stroke="{HEX["LTCYAN"]}" stroke-width="3"/><circle cx="{x}" cy="60" r="7" fill="{HEX["YELLOW"]}"/>'
        labels += f'<text x="{x}" y="{32 if up else 100}" text-anchor="middle" font-size="18" font-family="monospace" fill="{HEX["WHITE"]}">{r["version"]}</text>'
    tl = (f'<svg class="timeline" viewBox="0 0 {W} 120" role="img" aria-label="{len(rel)} releases from {rel[0]["version"]} on {rel[0]["date"]} to {rel[-1]["version"]} on {rel[-1]["date"]}">'
          f'<rect width="{W}" height="120" fill="{HEX["BLUE"]}"/><line x1="20" x2="{W - 20}" y1="60" y2="60" stroke="{HEX["LTGRAY"]}" stroke-width="4"/>{ticks}{labels}</svg>')
    items = []
    for r in reversed(rel):
        items.append(f'<li class="rel" id="v{r["version"].replace(".", "-")}"><h3>Version {r["version"]} <span class="date">{r["date"]}</span></h3>{mark("sourced")}'
                     f'{srcx(r["id"], "open")}<details class="cite"><summary><span>All the log entries up to this release:</span> <b>{e(cite_label([r["iv"]]))}</b></summary>{srcx(r["iv"])}</details></li>')
    return head("TempleOS versions: the releases from 4.07 to 5.03, from its change log", f"Eleven TempleOS releases from version 4.07 (June 2016) to 5.03 (March 2017), with dates and entries quoted from the change log with their line numbers.", "versions.html") + page_head(
        "Versions", "Timeline", "Versions, from the change log",
        f"Eleven releases, from {rel[0]['version']} on {rel[0]['date']} to {rel[-1]['version']} on {rel[-1]['date']}, each quoted from <code>Doc/ChgLog.DD</code>.",
        '<p class="small">The log is in reverse order, newest first, and dates are written month/day/year. Dates and version numbers are the log\'s. The file begins at 4.07; nothing earlier is in it.</p>') + f'''
<section aria-labelledby="h-tl"><h2 id="h-tl" class="sech">The releases</h2>
{tl}
<p class="small">Drawn from the dates in the excerpts below: horizontal position is the number of days since {rel[0]["date"]}.</p>
<ol class="rels">{"".join(items)}</ol></section>
<section class="band" aria-labelledby="h-after"><h2 id="h-after" class="sech">After 5.03: this snapshot</h2>
<p class="lede2">The last entries of the log come after the 5.03 release. The source copy kept here is a nightly build from that time, so it is slightly later than 5.03.</p>
{srcx("iv-post", "open")}
<p class="small">The latest timestamp, <b>03/21/17</b>, has no entry under it. {mark("sourced")}</p></section>
<section aria-labelledby="h-names"><h2 id="h-names" class="sech">Earlier history</h2>
<p class="lede2">The change log does not go back before 4.07, so nothing in the source copy dates the system's first release or its earlier names. 1.0 listed them, and they stay marked Reported.</p>
{facts_ul(["os-names"])}
<p>Two pieces of earlier history are in his own words in the memory overview: the 2003 idea of a no-paging, ring-0-only 64-bit system, and the 2016 change that gave up identity-mapping everything.</p>
{srcx("mo-2003")}{srcx("mo-2016")}
<h3>Renames the log records</h3>
<p>Two renames in the log show the language being tidied in 2016: the file extensions (<code>.CPP</code> became <code>.HC</code>, <code>.HPP</code> became <code>.HH</code>, <code>.TXT</code> became <code>.DD</code>) in 4.11, and the sub-switch keywords in June 2016.</p>
{srcx("log-ext")}{srcx("log-kw")}</section>
''' + stepnav(("templeos.html", "The system"), ("vs-c.html", "HolyC versus C")) + foot()


def vsc_page():
    cards = []
    for p in VSC["pairs"]:
        need(p.get("cite", []))
        hc = output(p["hc"]).rstrip("\n")
        c = OUTS["c"][p["id"]]["out"].rstrip("\n")
        cl = "".join(f'<span class="ln">{e(l)}</span>' for l in (p["c"] if p.get("cmain") is None else p["c"] + "\n" + "int main(void) { " + p["cmain"] + " }").split("\n"))
        hl = "".join(f'<span class="ln">{e(l)}</span>' for l in p["hc"].split("\n"))
        verdict = '<span class="mk mk-sourced"><i aria-hidden="true"></i>Same output</span>' if p["same"] else '<span class="mk mk-uncertain diffmk"><i aria-hidden="true"></i>Different output</span>'
        cards.append(f'<article class="vs" id="{p["id"]}"><h3>{e(p["title"])}</h3>{verdict}<div class="side"><figure class="term"><figcaption class="lab">HolyC</figcaption><pre class="cmd"><code>{hl}</code></pre><pre class="out" aria-label="HolyC output"><code>{e(hc)}</code></pre></figure>'
                     f'<figure class="term cside"><figcaption class="lab">C (gcc)</figcaption><pre class="cmd"><code>{cl}</code></pre><pre class="out" aria-label="C output"><code>{e(c)}</code></pre></figure></div><p>{e(p["note"])}</p>{cites(p.get("cite", []))}</article>')
    comp = OUTS["c"][VSC["pairs"][0]["id"]]["compiler"]
    return head("HolyC versus C, side by side, run against gcc", f"{len(VSC['pairs'])} short programs in HolyC and C, side by side, with both outputs. The C is compiled with gcc; the HolyC is run in strict mode; the documentation backs each difference.", "vs-c.html") + page_head(
        "vs C", "Compare", "HolyC versus C",
        "HolyC looks like C and is not C. These pairs put the same small task in each, run both, and show the output, so the differences are things you can see.",
        f'<p class="small">The C side was compiled and run with <code>{e(comp)}</code> (typedefs make <code>I64</code>, <code>U8</code> and <code>F64</code> mean the same sizes in C). The HolyC side is run by this site\'s interpreter in strict mode. <code>scripts/check-holyc.js</code> repeats every pair and fails if outputs that should match do not, or if outputs that should differ do not.</p>') + f'''
<section aria-labelledby="h-doc"><h2 id="h-doc" class="sech">The documentation's own comparison</h2>
<p class="lede2">The language reference puts one function in C and in HolyC next to each other. The first is C, the second HolyC.</p>
{srcx("hc-strings", "open")}
<p class="small">It is not run: it needs a screen and a drive letter. The things it shows (a string statement, <code>"" fmt</code> for a variable format, a lone character constant) are run in the rules on the <a href="holyc.html#print">language page</a>. {mark("sourced")}</p></section>
<section class="band" aria-labelledby="h-pairs"><h2 id="h-pairs" class="sech">Side by side</h2>
{"".join(cards)}</section>
''' + stepnav(("versions.html", "Versions"), ("glossary.html", "Glossary")) + foot()


def glossary_page():
    rows = glossary_terms()
    dl = "".join(f'<div class="term-row" data-line="{n}"><dt>{e(a)}</dt><dd>{e(m)}</dd><span class="gline">line {n}</span></div>' for n, a, m in rows)
    concept = ["gl-task", "gl-adam", "gl-seth", "gl-callrange", "gl-holyc", "gl-nomain", "gl-jit", "gl-passes", "gl-drives", "gl-ext", "gl-naming"]
    need(concept)
    lead = {"gl-task": "Tasks, not processes", "gl-adam": "Adam", "gl-seth": "Seth", "gl-callrange": "Code in the low 2 Gig", "gl-holyc": "HolyC, as the glossary puts it", "gl-nomain": "No main()", "gl-jit": "Just in time", "gl-passes": "How the compiler works",
            "gl-drives": "Drive letters", "gl-ext": "File extensions", "gl-naming": "Naming conventions"}
    cc = "".join(f'<section class="concept" id="c-{i}"><h3>{e(lead[i])}</h3>{srcx(i, "open")}</section>' for i in concept)
    return head(f"TempleOS glossary: {len(rows)} terms from Doc/Glossary.DD", f"The abbreviation table and the key concepts of TempleOS (Adam, Seth, tasks, JIT, drives, naming), copied from Doc/Glossary.DD with line numbers.", "glossary.html") + page_head(
        "Glossary", "Terms", "Glossary",
        f"The {fig('glossary_terms', len(rows))} abbreviations TempleOS uses, and its main concepts, exactly as <code>Doc/Glossary.DD</code> writes them.",
        '<p class="small">Each row is one line of the file, with its line number. Spellings are the author\'s, copied as they are, including slips such as "Backround". '
        f'{mark("sourced")}</p>') + f'''
<section aria-labelledby="h-concepts"><h2 id="h-concepts" class="sech">Concepts</h2>
{cc}</section>
<section class="band" aria-labelledby="h-terms"><h2 id="h-terms" class="sech">The abbreviations</h2>
<p class="lede2">Names in TempleOS are abbreviated the same way throughout, so learning the table lets you read most function names.</p>
<dl class="terms" data-excerpt-table="gl-terms">{dl}</dl></section>
''' + stepnav(("vs-c.html", "HolyC versus C"), ("terry.html", "Terry A. Davis")) + foot()


def terry_page():
    by = {f["id"]: f for f in FACTS}
    pf = [f["id"] for f in FACTS if f["about"] in ("person", "both") and f["id"] not in ("os-author",)]
    qs = "".join(f'<figure class="quote">{srcx(q["cite"], "open")}<figcaption><span class="qa">{e(q["about"])}</span>{mark(q["tier"])}</figcaption></figure>' for q in QUOTES["quotes"])
    u = QUOTES["unfound"]
    need([u["nearest"]])
    return head("Terry A. Davis, the author of TempleOS", "A short, careful account of Terry A. Davis, the programmer who wrote TempleOS and HolyC: what his own files say, and what is only reported.", "terry.html") + page_head(
        "Terry A. Davis", "The author", "Terry A. Davis", "The programmer who wrote TempleOS and HolyC.") + f'''
<section aria-labelledby="h-care"><h2 id="h-care" class="sech">A note on how this page is written</h2>
<div class="prose"><p>Davis's life was a hard one, and he died young. He lived with serious mental illness. This site is about the software, which is why people remember him, so this page is short: it sticks to the record, lets his own words about the work speak for themselves, and does not make his illness into entertainment. It also does not repeat remarks that hurt other people; they are documented elsewhere.</p>
<p>What a file in the source copy says about him is marked <em>Sourced</em>, and the lines are shown. Whatever those files do not settle is marked Reported or Uncertain, as in 1.0.</p></div></section>
<section aria-labelledby="h-facts"><h2 id="h-facts" class="sech">What is known</h2>
{legline()}{facts_ul(pf)}
<p class="small">The About Me file also gives a postal address and a telephone number. They are not copied here.</p></section>
<section class="band" aria-labelledby="h-words"><h2 id="h-words" class="sech">In his own words</h2>
<p class="lede2">{e(QUOTES["intro"])}</p>{qs}
<h3>A saying not found in the source</h3>
<figure class="quote"><blockquote><p>&ldquo;{e(u["text"])}&rdquo;</p></blockquote><figcaption>{mark(u["tier"])}<span class="qn">{e(u["note"])}</span></figcaption></figure>
{srcx(u["nearest"], "open")}</section>
<section aria-labelledby="h-legacy"><h2 id="h-legacy" class="sech">The work</h2>
<div class="prose"><p>Whatever one makes of the circumstances, TempleOS is a notable piece of work: an operating system, a compiler, an editor and a set of programs, designed around one person's ideas, largely by that one person. HolyC lives on in community compilers, and the system is still studied as an unusual, tightly integrated design.</p></div>
<p><a class="more" href="holyc.html">Learn the language he wrote</a></p></section>
''' + stepnav(("glossary.html", "Glossary"), ("corrections.html", "Corrections since 1.0")) + foot()


def corrections_page():
    kinds = {"corrected": ("Corrected", "1.0 was wrong"), "refined": ("Refined", "1.0 was partly right"), "confirmed": ("Confirmed", "1.0 was right, now it is sourced"), "open": ("Still open", "no file settles it")}
    cnt = {k: sum(1 for c in CORR if c["kind"] == k) for k in kinds}
    areas = [("language", "The language"), ("system", "The system"), ("person", "The person"), ("method", "The method")]
    secs = []
    for a, t in areas:
        cs = []
        for c in [c for c in CORR if c["area"] == a]:
            need(c["cite"])
            tb = f'<span class="tiers">{mark(c["tier_before"]) if c["tier_before"] in TIERS else (e(c["tier_before"].title()) + " (a 1.0 mark)" if c["tier_before"] else "")}</span>' if c["tier_before"] else ""
            ta = mark(c["tier_after"]) if c["tier_after"] else ""
            kn = kinds[c["kind"]][0]
            cs.append(f'<article class="corr corr-{c["kind"]}" id="{c["id"]}"><p class="ck">{e(kn)}</p><dl><dt>1.0 said</dt><dd>{e(c["was"])}</dd><dt>2.0 says</dt><dd>{e(c["now"])}</dd></dl>'
                      f'<p class="cm">{("Mark: " + tb + " now " + ta) if c["tier_after"] and c["tier_before"] else ""}</p>{cites(c["cite"], "Evidence")}</article>')
        secs.append(f'<section aria-labelledby="h-{a}"><h2 id="h-{a}" class="sech">{t}</h2>{"".join(cs)}</section>')
    summ = "".join(f'<li><b>{fig("corr_" + k, cnt[k])}</b> <span>{e(kinds[k][0])}: {e(kinds[k][1])}</span></li>' for k in kinds)
    return head("Corrections since 1.0: what the real source changed", f"{len(CORR)} facts from release 1.0 that the TempleOS source corrected, refined or confirmed, each with the lines that show it.", "corrections.html") + page_head(
        "Corrections", "Since 1.0", "Corrections since 1.0",
        "Release 1.0 was written from general knowledge and marked its facts Firm, Reported or Uncertain without checking them. Release 2.0 checked them against the TempleOS source. This is every change, with the evidence.",
        f'<ul class="summ">{summ}</ul>') + "".join(secs) + stepnav(("terry.html", "Terry A. Davis"), ("playground.html", "Try it")) + foot()


def playground_page():
    first = LESSONS[0]["blocks"][0]["code"]
    by_id = {l["id"]: l["blocks"] for l in LESSONS}
    starters = [("Hello", by_id["hello"][0]["code"]), ("Types", by_id["types"][0]["code"]), ("Cast", by_id["wrap"][2]["code"]), ("Functions", by_id["functions"][1]["code"]),
                ("Loops", by_id["flow"][0]["code"]), ("Arrays", by_id["arrays"][1]["code"]), ("Classes", by_id["classes"][0]["code"]), ("Primes", by_id["more"][0]["code"])]
    assert len(starters) == 8
    chips = "".join(f'<button type="button" class="chip ex" data-code="{e(c)}">{e(n)}</button>' for n, c in starters)
    for _, c in starters:
        output(c)
    return head("Try HolyC in your browser", "Run short HolyC programs in your browser with a small strict-mode interpreter for a subset of the language. Nothing is sent anywhere.", "playground.html") + page_head(
        "Try it", "Try it", "Run HolyC",
        "Type a program and run it. This is a small interpreter written for this site, covering a subset of HolyC. It is not TempleOS, and nothing you type leaves your browser.") + f'''
<section aria-labelledby="h-play">
  <h2 id="h-play" class="sr">Playground</h2>
  <div class="js-only" id="examples" hidden><p class="small">Start from an example:</p><div class="chips">{chips}</div></div>
  <form id="play-form" class="pform js-only" hidden>
    <label class="f" for="src"><span class="label">HolyC program</span></label>
    <textarea id="src" name="src" rows="12" spellcheck="false" autocapitalize="off" autocomplete="off" autocorrect="off" maxlength="6000">{e(first)}</textarea>
    <div class="row"><button class="btn" type="submit">Run</button><span class="hint">Ctrl or Cmd + Enter also runs it</span></div>
  </form>
  <div id="result" class="result" role="status" aria-live="polite"></div>
  <noscript><p class="note">The playground needs JavaScript, which runs it entirely in your browser. The <a href="lessons.html">lessons</a> show every example with its output.</p></noscript>
</section>
<section class="two" aria-labelledby="h-sup">
  <div><h2 id="h-sup" class="sech">What it supports</h2>
  <ul class="plain"><li>Types U0, Bool, I8 to I64, U8 to U64 and F64, with wrap-around at each size.</li><li>String statements, <code>"" fmt, ...;</code> and Print with %d %u %x %X %c %s %f (use %.2f and the like for floats) and %%.</li><li>Character constants of up to eight characters, alone as a statement, which print.</li><li>Functions with default and skipped arguments, calls without parentheses, recursion.</li><li>if, else, for, while, do while, switch (also a case with no number, a range <code>4...7</code>, and <code>start:</code>/<code>end:</code> sub-switch), break, return.</li><li>HolyC's own operator precedence, the power operator <code>`</code>, <code>^^</code>, chained comparisons like <code>13&lt;=age&lt;20</code>, and postfix casts <code>x(U8)</code>.</li><li>Sub-integer access such as <code>i.u16[1]</code>; arrays of numbers, U8 * strings, simple classes, #define of one value.</li></ul></div>
  <div><h2 class="sech">What it does not</h2>
  <ul class="plain"><li>It refuses what HolyC does not allow: a prefix cast <code>(U8)x</code>, <code>continue</code>, and <code>?:</code>, each with a message that names the documentation line.</li><li>Pointers other than U8 * strings, memory allocation, asm, try and catch, goto, the file system, graphics, sound and the rest of TempleOS.</li><li>The $ document-format escape: a dollar sign prints as it is.</li><li>Variable-width semantics: it narrows a value to its declared size on every store, while TempleOS extends values to 64 bits when accessed (Doc/HolyC.DD lines 248-267).</li><li>Anything that depends on TempleOS itself. For that you need the real system.</li></ul>
  <p class="small">Limits: programs of up to 6,000 characters, about 3 million steps, 8,000 characters of output, 1,000,000 array cells in total, and recursion 400 deep.</p>
  <p class="small">The interpreter is checked against real C programs compiled with gcc, and against lines of the TempleOS documentation (<code>scripts/check-holyc.js</code>). It is not checked against TempleOS.</p></div>
</section>
''' + stepnav(("corrections.html", "Corrections"), ("resources.html", "About and checks")) + foot("holyc-core.js", "playground.js")


def resources_page():
    F = figures()
    items = [
        ("TempleOS on Wikipedia", "https://en.wikipedia.org/wiki/TempleOS", "A sourced overview of the system, its history and its reception. Start here to check what this site marks Reported."),
        ("Terry A. Davis on Wikipedia", "https://en.wikipedia.org/wiki/Terry_A._Davis", "A sourced biography, written with more care than a page like ours can offer."),
        ("holyc-lang: a HolyC compiler", "https://github.com/Jamesbarford/holyc-lang", "A community compiler for HolyC, written in C, with a JIT, a REPL and an assembler. BSD-style licence."),
        ("holyc-lang documentation", "https://holyc-lang.com/", "The documentation for that compiler."),
        ("templeos.org", "https://templeos.org/", "Davis's original site for the system. Not checked from here; it may be an archive or unavailable."),
    ]
    li = "".join(f'<li class="res"><h3><a href="{u}" rel="noopener">{e(t)}</a></h3><p>{e(d)}</p></li>' for t, u, d in items)
    checks = [("node scripts/check-holyc.js", "The interpreter: 36 programs (31 compared with gcc-compiled C), 27 refusals, 400 fuzzed inputs, 15 documented strict-mode behaviours (each taken from a line of the source copy, the sub_switch one compared with the line the documentation prints), and the 13 HolyC-versus-C pairs run against gcc."),
              ("node scripts/run_examples.js --check", "That every example on the site has a recorded output and that a fresh run reproduces it, and that the C outputs on the comparison page are what gcc prints now."),
              ("python3 scripts/check-source.py", "That every quoted excerpt in the data and on every page is found word for word, at the stated lines, in the source copy; that the source copy matches its manifest of SHA-256 sums; that the 16 colour names, order and values equal the kernel's; that facts marked Sourced cite real excerpts; and that the saying marked not found is still not found. Includes a negative test."),
              ("python3 scripts/check-figures.py", "That every figure on the landing and elsewhere (counts of files, documents, lines, releases, terms, corrections ...) is what an independent recount from source/ and the data gives."),
              ("python3 _src/build.py --check", "That site/ is what the build writes now; that the stylesheet uses only the 16 palette colours; and that the Shadw and Vercel deploy files exist and agree."),
              ("python3 /path/to/dada/skills/dada/scripts/check_floor.py --web site --page index.html", "The Mobile Floor on each page (see the design log for the results).")]
    ck = "".join(f'<li class="res"><h3><code>{e(c)}</code></h3><p>{e(d)}</p></li>' for c, d in checks)
    return head("About: how this site is checked, and what is not", "How the HolyC and TempleOS site is built from the TempleOS source, what each checker proves, what is not verified, and where to look further.", "resources.html") + page_head(
        "About", "Method", "About, and how to check it", "What this site claims, how each claim is checked, and what it does not claim.") + f'''
<section aria-labelledby="h-method"><h2 id="h-method" class="sech">Method</h2>
<div class="prose"><p>Release 1.0 was written from general knowledge, and said so. Release 2.0 uses the TempleOS source itself: version 5.03 nightly, public domain, kept in this repository under <code>source/tree/</code> with a manifest of SHA-256 sums, as plain text, byte for byte, so every line number is the original's.</p>
<p>A quoted line is never typed on a page. Each is a <em>pinned excerpt</em> (file, first line, last line, text) kept in <code>_src/data/excerpts.json</code>. The checker re-reads the file and fails if the text at those lines differs. It also re-reads every page and fails if what the page shows is not what the file holds. A number printed on a page is recounted from the files by a second script.</p></div></section>
<section class="band" aria-labelledby="marks"><h2 id="marks" class="sech">The marks</h2>
<ul class="legend">{"".join(f'<li>{mark(t)}<span>{e(TIERS[t]["blurb"])}</span></li>' for t in TIERS)}</ul>
<p class="small">Sourced means the file says it. It does not mean the file is right about the world: where the charter reports what God said, the site reports that Davis wrote it.</p></section>
<section aria-labelledby="h-cmd"><h2 id="h-cmd" class="sech">Commands that check it</h2>
<ul class="reslist">{ck}</ul></section>
<section class="band" aria-labelledby="h-not"><h2 id="h-not" class="sech">What is not verified</h2>
<ul class="plain"><li>Nothing was run on TempleOS. Outputs come from this site's interpreter, a subset of HolyC. Where the interpreter and the documentation differ, the Corrections page and the playground page say so.</li><li>Facts about Davis the person that no file settles (dates of birth and death, illness, the manner of his death, the earlier names of the system) are marked Reported and not checked here.</li><li>The documentation can be out of date against the code, and the code against the documentation. A claim marked Sourced says what the documentation says. The code is also quoted where it is cited (the colour names, the precedence table, the casts in real programs).</li><li>The line counts are counts of this copy: every line of the HolyC and header files in Kernel, Compiler and Adam (<b>{fig("kernel_lines", F["kernel_lines"])}</b>, <b>{fig("compiler_lines", F["compiler_lines"])}</b> and <b>{fig("adam_lines", F["adam_lines"])}</b>), blank lines and comments included.</li><li>External links below were not checked from the build environment.</li></ul></section>
<section aria-labelledby="h-r"><h2 id="h-r" class="sech">Where to read more, and run the real thing</h2><ul class="reslist">{li}</ul>
<p class="small">To run real HolyC, use a community compiler such as holyc-lang or run TempleOS itself in a virtual machine. This site's playground is a teaching tool, not a substitute. {e(F["excerpts"].__str__())} quoted passages are pinned for the checker.</p></section>
<section class="band" aria-labelledby="h-lic"><h2 id="h-lic" class="sech">Licence and credit</h2>
<p>Code and text of this site are MIT-licensed (see <code>LICENSE</code>). The TempleOS source copy in <code>source/</code> is public domain, as the author's charter and credits file state. Corrections are welcome: <a href="{REPO}/issues/new">open an issue</a> naming the page.</p></section>
''' + stepnav(("playground.html", "Try it"), ("index.html", "Back to the start")) + foot()


PAGES = {"index.html": index, "holyc.html": holyc_page, "lessons.html": lessons_page, "code.html": code_page, "templeos.html": templeos_page, "versions.html": versions_page,
         "vs-c.html": vsc_page, "glossary.html": glossary_page, "terry.html": terry_page, "corrections.html": corrections_page, "playground.html": playground_page, "resources.html": resources_page}


def favicon():
    sq = "".join(f'<rect x="{x}" y="{y}" width="14" height="14" fill="{HEX[c]}"/>' for (x, y, c) in [(2, 2, "YELLOW"), (16, 2, "LTCYAN"), (2, 16, "LTGREEN"), (16, 16, "LTRED")])
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><rect width="32" height="32" fill="{HEX["BLUE"]}"/>{sq}</svg>'


# ------------------------------------------------------------------------------------------------ checks that fail the build
def palette_check():
    css = (SRC / "assets" / "styles.css").read_text(encoding="utf-8")
    allowed = {h.lower() for h in HEX.values()}
    used = set(re.findall(r"#[0-9a-fA-F]{3,8}\b", css))
    bad = sorted(u for u in used if u.lower() not in allowed)
    if bad or re.search(r"rgba?\(|hsla?\(|gradient\(", css):
        raise SystemExit("styles.css uses colours that are not one of the 16 VGA colours: " + ", ".join(bad or ["rgb()/hsl()/gradient"]))
    for p in (SRC / "assets").glob("*.svg"):
        bad = [u for u in re.findall(r"#[0-9a-fA-F]{6}\b", p.read_text()) if u.lower() not in allowed]
        if bad:
            raise SystemExit(f"{p.name} uses colours outside the 16: {bad}")
    return len(used)


def deploy_check():
    """The Shadw/Vercel files must exist and agree with each other, the address and the pages."""
    errs = []
    def J(p):
        try:
            return json.loads((ROOT / p).read_text(encoding="utf-8"))
        except Exception as ex:  # missing or invalid
            errs.append(f"{p}: {ex}")
            return {}
    v = J("vercel.json"); iv = J("site/vercel.json") if (ROOT / "site").exists() else J("site/vercel.json"); fl = J("fluid.json")
    want_v = {"framework": None, "installCommand": "", "buildCommand": "", "outputDirectory": "site", "cleanUrls": True, "fluid": True}
    for k, val in want_v.items():
        if v.get(k, "<missing>") != val:
            errs.append(f"vercel.json: {k} must be {val!r}, is {v.get(k, '<missing>')!r}")
    if iv.get("outputDirectory") != ".":
        errs.append("site/vercel.json: outputDirectory must be \".\"")
    for k in ("framework", "installCommand", "buildCommand", "cleanUrls", "fluid"):
        if iv.get(k, "<missing>") != want_v[k]:
            errs.append(f"site/vercel.json: {k} must match the root file ({want_v[k]!r})")
    if fl.get("project") != NAME:
        errs.append(f"fluid.json: project must be {NAME!r}")
    if fl.get("static_dir") != v.get("outputDirectory"):
        errs.append("fluid.json: static_dir must equal vercel.json outputDirectory")
    if fl.get("routes") != [{"pattern": "/", "target": "static"}]:
        errs.append('fluid.json: routes must be exactly [{"pattern": "/", "target": "static"}]')
    if set(fl) - {"project", "static_dir", "routes"}:
        errs.append("fluid.json: only project, static_dir and routes are allowed")
    idx = (ROOT / "index.html")
    if not idx.exists() or "site/" not in idx.read_text(encoding="utf-8") or "refresh" not in idx.read_text(encoding="utf-8").lower():
        errs.append("index.html (root): must redirect to site/")
    vi = ROOT / ".vercelignore"
    if not vi.exists():
        errs.append(".vercelignore is missing")
    else:
        lines = {l.strip() for l in vi.read_text().splitlines() if l.strip() and not l.startswith("#")}
        for need_ in ("/_src/", "/scripts/", "/source/", "/panel/", "/shots/", "/DESIGN-LOG.md"):
            if need_ not in lines:
                errs.append(f".vercelignore: missing root-anchored entry {need_}")
        for l in lines:
            if not l.startswith("/") and not l.startswith("!"):
                errs.append(f".vercelignore: entry {l!r} is not anchored at the root")
    if SITE_URL != f"https://{NAME}.shadw.app":
        errs.append(f"_src/data/site.json: url must be https://{NAME}.shadw.app (the repository name in lower case)")
    if errs:
        raise SystemExit("deploy files are missing or disagree:\n  " + "\n  ".join(errs))


def data_check():
    errs = []
    for f in FACTS:
        if f["tier"] == "sourced":
            if not f.get("cite"):
                errs.append(f"fact {f['id']} is Sourced but cites nothing")
            for i in f.get("cite", []):
                if i not in EX:
                    errs.append(f"fact {f['id']} cites unknown excerpt {i}")
    for g in LANG:
        for r in g["rules"]:
            for i in r.get("cite", []):
                if i not in EX:
                    errs.append(f"rule {r['id']} cites unknown excerpt {i}")
    for c in CORR:
        for i in c["cite"]:
            if i not in EX:
                errs.append(f"correction {c['id']} cites unknown excerpt {i}")
    for x in EX.values():
        if "text" not in x:
            errs.append(f"excerpt {x['id']} has no pinned text (run _src/tools/pin.py)")
    if errs:
        raise SystemExit("data check failed:\n  " + "\n  ".join(errs))


def main():
    check = "--check" in sys.argv
    n = palette_check()
    data_check()
    deploy_check()
    out = {name: fn() for name, fn in PAGES.items()}
    out["favicon.svg"] = favicon()
    stale = []
    SITE.mkdir(exist_ok=True)
    for name, text in out.items():
        p = SITE / name
        if not p.exists() or p.read_text(encoding="utf-8") != text:
            stale.append(name)
            if not check:
                p.write_text(text, encoding="utf-8")
    # copied assets
    for name in ("styles.css", "holyc-core.js", "playground.js", "live.js", "social.png"):
        s, d = SRC / "assets" / name, SITE / name
        if not d.exists() or d.read_bytes() != s.read_bytes():
            stale.append(name)
            if not check:
                shutil.copyfile(s, d)
    if check:
        if stale:
            print("stale:", ", ".join(stale)); sys.exit(1)
        print("ok")
    else:
        print(f"written {len(out)} files; {len(EX)} pinned excerpts; stylesheet uses {n} colour values, all from the 16; deploy files agree")


main()
