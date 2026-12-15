# DESIGN-LOG: HolyC and TempleOS

## Revamp 2.0

**Run.** DADA skill, Full run, makeover type (function, data and hooks that worked stay working), Adaptive mode, cost `lean`. Branch `revamp-2` off `main`, local only, nothing pushed. Tools used: the shell (Python, Node, gcc, headless Chrome), file tools, and the skill's `check_floor.py` and `measure.py`. **No sub-agent tool was available, so no critic panel could be seated. This run is INCOMPLETE under the skill's stop conditions** (see Panel Report). No verdict from any seat is claimed.

### Traversal Plan

Brief: ground the site in the real TempleOS V5.03 source on this machine, prove it with a checker, correct 1.0 where the files contradict it, rebuild as a multi-page Shadw/Vercel static site. Why multi-page: eleven topics, each with its own evidence. Palette: the topic's own colour system, the 16 VGA colours; names, order and values are read from `Kernel/KernelA.HH`, `Kernel/KDefine.HC` and `Adam/Gr/GrPalette.HC` and compared by the checker. Look: the 1.0 `vga-sixteen` identity (bezelled blue screen, hard edges) carried over, because it already was the topic's own look.

Pages (every one in scope of the Mobile Floor): Home, HolyC, Lessons, Real code, System, Versions, HolyC vs C, Glossary, Terry A. Davis, Corrections since 1.0, Try it, About.

First screen: one poster graphic, a TempleOS screen with a logo cell and one tile per page. Each tile holds a small glyph drawn from its own page's data (a square per language rule, a bar per lesson, a cell per `Demo/` file with the toured ones lit, bars for lines of code, a tick per release, a pair of cells per C comparison, a cell per glossary term, a column per fact by mark, a cell per correction by kind) and a figure computed from the source.

**Frontier** (end of run):

| Candidate | State |
|---|---|
| Restructure to `site/`, `_src/`, deploy files and a failing config check | TAKEN |
| Vendor the source, pin excerpts, checker with negative test | TAKEN |
| Strict mode in the interpreter, from the documented rules | TAKEN |
| Rebuild the pages from the sourced data, corrections page | TAKEN |
| Landing poster, measured at both viewports | TAKEN |
| Critic panel on the revamped site (suggested seats: crit_evid_tufte, crit_formal_arnheim, crit_craft_bringhurst, plus one sensitivity seat for the Davis page) | OPEN: needs a runner with sub-agents; resume at Step 2 with cost `lean` |
| Model the 64-bit value extension of `Doc/HolyC.DD` 248-267 in the interpreter | OPEN: documented on the Try it page, not modelled |
| Run the three tour programs in a real browser by clicking Run | OPEN: the run is re-checked in Node (`run_examples.js`), the button script `live.js` was not clicked in a browser |
| Check the external links on About | OPEN: not checked from the build environment |
| Screenshots of the other pages in dark mode and print | OPEN: the colour-scheme and print rules are carried from 1.0, the new components were looked at in the light scheme only (headless Chrome default) |

### Decision Records

- **DR1 Source copy, not a download.** `source/tree/` holds 615 files (Doc, Demo, Apps, Compiler, Kernel, Adam, text and code only), byte for byte, with `MANIFEST.json` (SHA-256 each). Line numbers are the originals. Reason: the checker must be able to re-find a line; a link to a moving upstream cannot be checked.
- **DR2 Pinned excerpts, one quoting path.** A quotation is never typed. `_src/data/excerpts.json` holds `{id, file, start, end, view, text}`; the build prints a `figure.srcx` whose lines the checker re-derives from the file. DolDoc `.DD` files are shown with formatting commands removed (`_src/doldoc.py`), the view is declared on the figure, and the rule is shared by build and checker.
- **DR3 Tiers.** "Firm" is retired: it meant "remembered", and nothing was checked. Now Sourced (a cited file says so), Reported, Uncertain. A Sourced fact with no citation fails the build.
- **DR4 Strict mode.** The real source showed that 1.0 taught C where HolyC differs (prefix casts, `continue`, `?:`, C precedence). The interpreter gained a strict mode (postfix casts, no `continue`, no `?:`, the compiler's own precedence table, chained comparisons, null `case:`, case ranges, `start:`/`end:` sub-switch, sub-integer access, multi-character constants, `"" fmt,args;`). Lenient mode is unchanged, so the 1.0 gcc comparisons still pass. Lessons, tour and playground use strict mode.
- **DR5 Landing.** The first screen is a poster, not a hero with a headline. On a phone the tile descriptions drop to screen readers only and the logo shrinks, so the whole poster fits (measured below). The full descriptions are on desktop. Alternative scrapped: a two-column phone layout (six rows, over the fold).
- **DR6 Davis page.** Kept short and careful. Offensive remarks are not repeated. Address and telephone number in `Doc/AboutTempleOS.DD` are not copied. The saying "an idiot admires complexity ..." is searched for in every source file, not found, and shown as Uncertain with the nearest real text; the checker re-searches for it. Birth and death dates are Reported (no file gives them). Davis's own account of his education is Sourced (his About Me file).
- **DR7 Honesty about 64-bit extension.** `Doc/HolyC.DD` 248-267 says values are extended to 64 bits when accessed. The interpreter narrows on every store. Recorded as an open correction and on the Try it page, not hidden.
- **DR8 Deploy.** Shadw/Vercel files as briefed; `_src/build.py` fails when any is missing or disagrees (verified by altering `fluid.json`: the build refused with a message naming the route shape).

### Panel Report

**No panel was seated.** The environment gave no sub-agent tool, so the skill's seat files were not used and no critic was run. Nothing in this log is a critic's verdict. The decisions above were checked by measurement only (below), which does not substitute for review: the run is incomplete, and the resume point is the Frontier row "Critic panel". The archived 1.0 panel verdicts remain in `panel/R1/` and apply to 1.0, not to this release.

### Anchor Ledger

Self-assessed by the author, with no panel behind it. KEEP rows name an objection that was weighed by the author, not a critic.

| Anchor | Role | Status | Evidence | Note |
|---|---|---|---|---|
| Figures computed from the data (Tufte) | landing tiles, system bars, timeline | KEEP | `check-figures.py` recounts 21 distinct figures | tile glyphs encode the same data, not decoration |
| First screen complete (skill rule) | landing | KEEP | bottom edge measured, below | phone version drops tile descriptions |
| VGA 16 palette | colour | KEEP | build palette check; checker compares source values | |
| Marks never by colour alone | tiers | KEEP | solid / dashed / dotted rule plus word | |
| One identity carried down (blue screen header on inner pages) | pages | KEEP from 1.0 | looked at in screenshots | |
| Plain-language explanation next to each quoted line | Real code | ADAPT | rewritten per program | wants a reader test |
| 1.0 "Firm" mark | tiers | SCRAP | replaced by Sourced | |
| 1.0 C-style lessons | lessons | SCRAP | corrected to HolyC | |

### Measured (final state, after the last edit)

- `node scripts/check-holyc.js`: ok. 36 programs (31 compared with gcc-compiled C), 27 bad programs refused, 400 fuzzed programs never threw, 15 strict-mode documented-behaviour checks, 13 HolyC-vs-C pairs against gcc.
- `node scripts/run_examples.js --check`: ok, 48 examples match a fresh run.
- `python3 _src/build.py` and `--check`: ok; the stylesheet uses 16 colour values, all from the 16; deploy files agree.
- `python3 scripts/check-source.py --negative`: ok. 615 manifest files; 173 excerpts equal their source lines; 298 printed excerpts (158 distinct) re-found verbatim on the pages; 3 run programs are whole real files; 156 glossary rows; palette names, order and values equal the kernel's; 218 citations resolve; "idiot" and "admires" appear in no source file. Negative test: a word changed on a page, a pinned excerpt altered, and one byte of a source file changed each failed as required; the restored copy passed.
- `python3 scripts/check-figures.py`: ok, 30 printed figures, 21 distinct, 11 tiles for 11 pages.
- Mobile Floor, `check_floor.py --web site --page P --json`, at 360, 390 and 430: 0 failed on all 12 pages (index, holyc, lessons, code, templeos, versions, vs-c, glossary, terry, corrections, playground, resources). Before fixes it failed three pages' text size and five pages' touch targets (one-line excerpt boxes of 41-42px, 13px source labels, a 14px lead); fixed in `styles.css`, then re-run.
- Landing first screen, `measure.py` on `site/index.html`: at 1280 x 800 the poster's bottom edge is at 733px (fold 800); at 375 x 812 it is at 692px (fold 812). No sideways scroll (scrollWidth equals clientWidth in both).
- Screenshots looked at (read as images): home at 1280 and 375, Real code at 1280 and 375, HolyC at 1280, System at 1280, Versions at 1280, HolyC vs C at 1280, Terry at 1280, Glossary at 375, and the social card. Seen and fixed: phone tiles had lost their numbers (selector too wide), "Corrections" broke mid-word on a phone tile (tile label now "Fixes since 1.0"), a stray grey frame around tour sections, version marks touching dates. Not looked at: Lessons, Corrections, Try it and About as images (floor-measured only); dark scheme and print for the new components.
- Credit: every commit is authored and committed as SolutionsAsService; no AI trailer.

### Compliance Check

- Mode, run type, cost stated: yes (Adaptive, Full/makeover, `lean`).
- Traversal Plan with Frontier, Decision Records, Anchor Ledger: yes. Panel Report: written, but states that no panel was seated.
- Panel seated: NO (no sub-agent tool). Skipped by necessity: Step 2 panel rounds, S3 convergence, ledger import (`import_log.py`, `rate_seats.py`; the dada repository was not used to record this run).
- First-screen rule: measured at both viewports.
- Mobile Floor: measured on every page, all pass; states reachable on a phone beyond the closed menu (opened menu, opened source details) were not separately measured.
- No AI or tool credit in the repository; the owner-evaluation section of the 1.0 log was removed.
- Stop conditions: NOT MET (no panel). The run is incomplete; resume at the Frontier row "Critic panel".

## Release 1.0 log (archived; superseded by Revamp 2.0 above)

**Run.** DADA, Adaptive mode, Full run type (the repository was empty: no commits, so there was nothing to preserve and no legacy branch to save), **bounded to one panel round**. The landing was designed as a poster from the start. Look: a new design pack, `vga-sixteen` (SolutionsAsService/dada-changes, `skills/dada/designpacks/`).

## R0. Brief and constraints
Brief: a site covering HolyC examples, TempleOS and Terry A. Davis, from scratch. Constraints found while working:
- **No real HolyC compiler could be run.** A community compiler (holyc-lang, BSD-style licence) was cloned to see whether examples could be run on a real implementation; building third-party code was blocked by the environment's safety check, and was not worked around. The site therefore does not claim its outputs come from a real HolyC compiler.
- **The content is from general knowledge.** There is no web access here and nothing was checked against the TempleOS documentation or Davis's own writing. This is a high-risk subject (a real person with serious mental illness, a religious claim, offensive statements), so honesty about confidence is part of the design.

## Decisions
**D1 Every example is run, by an interpreter written for the site.** `holyc-core.js` is a small interpreter for a subset of HolyC (types with wrap-around, string-literal print statements, functions with default and skipped arguments, calls without parentheses, C control flow, arrays of numbers, simple classes, #define). The build refuses to run if an example has no recorded output. Every output on the site is labelled "from this site's interpreter", never "from TempleOS". D2 **The interpreter is checked against C.** `scripts/check-holyc.js` runs 29 programs, 26 of them compared with equivalent C compiled with gcc; the first run caught a real divergence (printf rounds exact ties to even, JavaScript rounds them up: `%.0f` of 2.5 is 2) and three missing refusals, all fixed. It also refuses 16 bad programs with clear messages. This verifies the interpreter against C semantics, not against TempleOS, and says so. D3 **Every fact carries a mark:** Firm, Reported or Uncertain, as a rule style plus a word, never colour alone. D4 **Every colour on the site is one of TempleOS's 16** (the standard VGA palette); the build refuses to run if `styles.css` uses any other colour, a gradient or transparency. D5 **The landing is the screen:** a bezeled 640x480-style blue screen holding a pixel-art `HolyC` logo (drawn from bitmaps, one palette colour per letter), a real program and its real output, and the full 16-colour palette strip with names and numbers. D6 **Dark by default, like the system; a light page when the system asks.** D7 **A careful page about a person:** the Terry A. Davis page states how it is written, mentions his illness and his offensive statements without repeating them or treating them as entertainment, and sticks to the record. D8 **A playground** runs the same interpreter in the browser, with partial output and line-numbered errors, and the page lists what it does not support.

## Measured so far
Mobile Floor 12 of 12 on all six pages at 360, 390 and 430px. A contrast walk of 199 distinct text and background pairs across the six pages, in both colour schemes, found none under threshold, after fixing two real failures (a dark-grey mark on light grey; a muted "(no output)" on black in the light scheme). The palette rule: 16 colour values in `styles.css`, all from the 16. In a real browser the playground runs a valid program, shows partial output and a line-numbered error for a runtime fault, stops an infinite loop, refuses a pointer and an unknown character, runs with Ctrl+Enter, and every lesson page is complete without JavaScript.

## Panel R1 (4 seats, one agent per reference; verdicts in `panel/R1/`)
Arnheim (visual force), Krug (the five-second test and usability), Debord (claims and sensitivity; she also ran probes), Cairo (measurement, 144 programs of her own and 7,185 fuzz inputs). Not seated, for the bound: an inclusion seat.

| Seat(s): finding | Resolution |
|---|---|
| **Cairo BLOCKER F1:** `HolyC.run` threw an uncaught TypeError for a string `#define` (34 of 7,185 fuzz inputs), and the playground then showed the previous result as if it were new | ADAPT: a `#define` takes a single number, string or name (anything else is refused with a clear message); `run()` can no longer throw (it returns an error result); the playground wraps the call as well. The checker now includes 400 fuzzed programs that must never throw |
| Cairo F2: allocation was not metered (20,000 iterations of `I64 a[100000]` froze for 26 s; deep recursion with arrays used 1.9 GB) | ADAPT: a total budget of 1,000,000 array cells, refused with "Too much memory"; verified in the browser |
| Cairo F3: the print stylesheet was unreadable (white on white in dark mode, 1.07:1 tagline in light) | ADAPT: a print block that forces black on white for every panel; contrast walk and the floor re-run |
| Cairo F4 to F6: the playground's list of what it does not do was incomplete; 8 value mismatches against gcc-compiled C (a space flag, `%.2f` of 1e21 printing "1e+21", `-0.0`, a `#define` with an operator, unsigned `%d`, signed against unsigned compare); no fact carries a source | ADAPT: the space flag, huge floats, negative zero and `-0.4` rounding now match C (checked against gcc); multi-token `#define` refused; the playground page now lists arrays of characters, 2D arrays, array members, function-like `#define`, `$`, large unsigned values, and the numeric limits; every list of facts says none has a source and points to Wikipedia. Not fixed: signed-against-unsigned comparison and the `%d` of a U64 above 2^63 (documented, with %u as the workaround) |
| Cairo F7 to F13: silent wrap of a 26-digit literal; silent redeclaration; output overshoot (8,010 against 8,000); misleading error text; a latent 3.21:1 on the light panel; unset `::selection` | ADAPT: all fixed (error for a literal beyond 64 bits, redeclaration refused, output cut at exactly 8,000, panels carry their own light-on-blue colours, selection styled from the palette) |
| **Debord MAJOR:** the "Firm" blurb ("widely documented") promised a check that had not happened; lesson prose carried no mark although the footer said each fact does; the hero showed interpreter output on a faux TempleOS screen with no label; the card said "a real run" | ADAPT: "Firm" now reads "Consistent in every account the author remembers. Not checked against a source here."; the footer says marks apply to the facts about TempleOS and Davis and the lessons are shown by running code in the site's interpreter; the hero says "Output from this site's interpreter (a subset of HolyC), not from TempleOS"; the card says the examples are run in this site's interpreter |
| **Debord MAJOR (sensitivity):** the person facts led with God, the train, the illness and the abuse, with education last and "before his illness" unsupported; "part of the story of the project" asserted a causal link; "a short, careful life" was the wrong word; the offensive-statements sentence should name racist abuse without repeating it | ADAPT: the order is now birth, death, training (Uncertain, "before his illness" removed), then the claim in his own words, the illness (reports, accounts differ, no causal claim), the offensive statements ("including racist abuse ... this site does not repeat them"), and how he died last; the card reads "a short, careful account"; "Reported does not mean doubted" is in the legend |
| Debord MINOR: "written by Davis, almost all in HolyC" and "small enough to read" and "radical simplicity" overreached or contradicted the 100,000-line figure; "a gifted programmer" unargued; "Bool is its own type" low confidence; `$` printed literally against the site's own `$` claim; C-style precedence | ADAPT: the copy now says "wrote most of it, largely on his own"; "small enough to read" and "radical simplicity" removed ("unusual, tightly integrated design"); "gifted" removed ("the programmer who wrote TempleOS and HolyC, and a man living with serious mental illness"); the Bool claim removed; `$` and precedence listed under what the playground does not do |
| **Arnheim MAJOR:** the palette strip was a second poster that outweighed the logo; the logo left the right third dead; the screen was narrower than the nav and card column | ADAPT: the screen is as wide as the column, the logo is much larger, the palette is a thin 16-column bar on desktop (a 4 by 4 block on a phone) |
| **Arnheim MAJOR:** the inner pages collapsed into plain text columns; the light scheme was a grey re-skin below the hero | ADAPT: every inner page opens as a small bezeled blue screen with a title bar carrying its name; blue panels keep their own light-on-blue colours in both colour schemes, so the light page is a white desk with the same windows on it |
| Arnheim MINOR: the social card was a weak thumbnail (small title bar text, a dead margin, an empty right third) | ADAPT: regenerated at full frame with the large logo and the program |
| **Krug MAJOR:** the marks legend was only on the landing; the playground's errors misled on the commonest beginner slips (`print(`, `int x`) | ADAPT: a one-line legend above every list of marked facts and differences; the playground now says "Did you mean Print? (HolyC is case-sensitive.)" and "HolyC has no 'int' type; use I64 ..." with the full list of C-to-HolyC type names; the interpreter's own checker covers these |
| Krug MINOR: the landing never said who the site is for; the result box sat below the example chips; the interpreter label repeated 19 times; "Numbers wrap around" came before Functions and Loops; Resources was a dead end | ADAPT: a line under the screen ("A guide for curious programmers to the language, the operating system and the man who wrote them"); the examples now come before the editor so the result sits directly under Run; the per-example label is a short "Interpreter output"; the wrap-around lesson moved after Classes; Resources links back to the start |

## Measured (after the fixes)
- Interpreter checker: 36 programs (31 compared with gcc-compiled C), 27 bad programs refused with clear messages, 400 fuzzed programs that never threw, partial output and line numbers kept.
- A real-browser run of 10 new programs in the playground: a string `#define` runs; `print(`, `int`, a wrong-case variable, a redeclaration, a multi-token `#define`, a 30-digit literal and a 100,000-iteration array allocation are each refused with a plain message; an output flood stops at the cap; `%.2f` of 1e21 prints in full.
- Mobile Floor 12 of 12 on all six pages; a contrast walk of 214 distinct text and background pairs in both colour schemes found none under threshold; the build confirms the stylesheet still uses only the 16 colours.

## Stop test
S1 not met (no R2). S2 not met (round 1's changes were judged by measurement and a browser check, not re-judged by the panel). **Reported as incomplete under the one-round bound.**

## Open
- All facts are from general knowledge and none has been checked against a source; the Wikipedia articles on the resources page are the place to check. "Firm" means consistent in the author's memory, not verified.
- Outputs come from this site's interpreter, which is checked against C (arithmetic, wrap-around, division, shifts, formatting) but not against TempleOS. A real HolyC compiler could not be built here (the environment blocked building third-party code).
- The interpreter uses C operator precedence, prints `$` literally, and does not handle signed against unsigned comparison or `%d` of a U64 above 2^63; these are documented on the playground page.
- Not shown on a real phone (the Run button with the keyboard open, iOS zoom on the textarea).
- No inclusion seat.
