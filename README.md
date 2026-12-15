# HolyC

A guide to **HolyC**, the programming language of TempleOS, and a careful look at the operating system and its author, Terry A. Davis, live at <https://holyc.shadw.app>. Release 2.0 is grounded in the real TempleOS source, and a checker proves it.

- **Every quoted line has its file and line numbers.** The public-domain TempleOS V5.03 source (Doc, Demo, Apps, Compiler, Kernel, Adam) is kept under `source/`. Each excerpt on a page is a *pinned excerpt* (file, first line, last line, text); `scripts/check-source.py` re-finds every one word for word at the stated lines and fails on drift.
- **Every fact carries a mark**: *Sourced* (a cited file says so, lines shown), *Reported* (well known, no file settles it) or *Uncertain*. The *Corrections since 1.0* page lists every fact release 1.0 got wrong, refined or could not support.
- **Every example is run** by a small interpreter written for this site (`_src/assets/holyc-core.js`), a subset of HolyC with a strict mode that refuses what HolyC does not allow. It is not TempleOS. Three real programs from `Demo/` run unchanged.
- **Every colour is one of TempleOS's 16** (the VGA palette read from the kernel source). The build refuses to run if the stylesheet uses any other.

## Layout

| Path | What |
| --- | --- |
| `site/` | the generated site (what is deployed) |
| `_src/` | generator (`build.py`), data (`data/*.json`), hand-written assets (`assets/`), tools (`tools/`) |
| `scripts/` | the checkers |
| `source/` | the TempleOS source copy, `MANIFEST.json` (SHA-256 of every file) and `NOTICE` |
| `vercel.json`, `site/vercel.json`, `fluid.json`, `index.html`, `.vercelignore` | Shadw/Vercel static deploy files (served directory: `site/`) |
| `panel/`, `shots/`, `DESIGN-LOG.md` | design records and screenshots, not deployed |

## Commands

```bash
node scripts/check-holyc.js           # the interpreter: programs compared with gcc, refusals, fuzzing, strict-mode behaviours taken from the docs, HolyC-vs-C pairs
node scripts/run_examples.js          # run every example in strict mode, record _src/data/outputs.json (add --check to compare only)
python3 _src/build.py                 # write site/ (checks the palette, the data and the deploy files first)
python3 _src/build.py --check         # exit 1 if site/ is stale or a build check fails
python3 scripts/check-source.py       # every quoted excerpt equals the source at its lines; manifest; palette; citations
python3 scripts/check-source.py --negative   # also alter one excerpt in a scratch copy and require failure
python3 scripts/check-figures.py      # recount every printed figure from source/ and the data
_src/tools/pin.py                     # re-pin excerpt text after editing a range in _src/data/excerpts.json (--show ID prints one)
_src/tools/vendor_source.py DIR       # refresh source/ from a TempleOS checkout and rewrite the manifest
_src/tools/social.sh                  # regenerate the social card from the built landing page
```

The build fails if `vercel.json` (`framework` null, empty install and build commands, `outputDirectory` `site`, `cleanUrls`, `fluid`), `site/vercel.json` (`outputDirectory` `.`), `fluid.json` (`{"project":"holyc","static_dir":"site","routes":[{"pattern":"/","target":"static"}]}`), the root `index.html` redirect or the root-anchored `.vercelignore` are missing or disagree, or if the site address in `_src/data/site.json` is not `https://holyc.shadw.app`. Every `og:image` is absolute on that address.

## Pages

Home (a TempleOS-screen poster with one tile per page, figures computed from the source), HolyC (rules from `Doc/HolyC.DD`), Lessons, Real code (17 programs from `Demo/` and `Apps/`), System, Versions (from `Doc/ChgLog.DD`), HolyC versus C, Glossary (from `Doc/Glossary.DD`), Terry A. Davis, Corrections since 1.0, Try it (playground), About.

## Limits

Outputs come from this site's interpreter, not from TempleOS; nothing here was run on TempleOS. Facts about Davis the person that no file settles stay marked *Reported*. The page about him is short and does not repeat offensive remarks. The mobile floor (`check_floor.py` from the DADA skill) is run on every page; results are in `DESIGN-LOG.md`.

## Contributing

Corrections are welcome: open an issue naming the page. Code and text are MIT-licensed (see `LICENSE`); the TempleOS source copy is public domain (see `source/NOTICE`).
